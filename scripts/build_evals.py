#!/usr/bin/env python3
"""Generate each skill's evals/ folder from scripts/eval_cases.json.

The test cases for every skill are authored in one file, scripts/eval_cases.json,
so they are easy to read and edit together. This script expands them into the
folder layout that Claude Code's plugin evaluation command reads:

    skills/<skill>/evals/<case>/prompt.md
    skills/<skill>/evals/<case>/case.yaml
    skills/<skill>/evals/<case>/graders/NN-short-name.md
    skills/<skill>/evals/<case>/files/...        (only when the case has input files)

A case gets input files by naming a fixture: "files": "<folder under scripts/fixtures>".
The fixture's contents are copied into the case's files/ folder. Fixtures are
written by scripts/make_fixtures.py, which this script runs first if the
fixtures folder is missing.

Run from the repository root:

    python scripts/build_evals.py            # write the folders
    python scripts/build_evals.py --check    # report what is out of date, write nothing
    python scripts/build_evals.py --prune    # also remove grader and input files a case no longer has

It only writes files that are missing or different. Without --prune it never
removes anything. With --prune, a file that cannot be deleted (some synced
folders forbid it) is moved to _to_delete/ at the repository root instead.
Standard library only.
"""
from __future__ import annotations

import argparse
import json
import re
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CASES_FILE = ROOT / "scripts" / "eval_cases.json"
SKILLS_DIR = ROOT / "skills"
FIXTURES_DIR = ROOT / "scripts" / "fixtures"

CASE_NAME = re.compile(r"^[a-z][a-z0-9-]*$")
RESERVED = {"results", "mocks", "node_modules", "files", "true", "false", "null"}

PROMPT_SETTINGS = """---
tags: [dicarlo-skill-pack, {skill}]
max_turns: 20
timeout_seconds: 600
allowed_tools: [Read, Glob, Grep, Skill, Write, Edit, Bash]
---

"""

GRADER_HEADER = """---
type: llm
focus: trace
weight: 1
---

"""


def slug(text: str, words: int = 5) -> str:
    parts = re.findall(r"[a-z0-9]+", text.lower())[:words]
    return "-".join(parts) or "check"


def case_files(skill: str, case: dict) -> dict[Path, str | bytes]:
    """Return {relative path: content} for one case. Input files are bytes."""
    base = Path("skills") / skill / "evals" / case["name"]
    files: dict[Path, str | bytes] = {}
    fixture = case.get("files")
    if fixture:
        source = FIXTURES_DIR / fixture
        for item in sorted(source.rglob("*")):
            if item.is_file():
                files[base / "files" / item.relative_to(source)] = item.read_bytes()
    files[base / "prompt.md"] = PROMPT_SETTINGS.format(skill=skill) + case["prompt"].strip() + "\n"
    expected = "\n".join("  " + line for line in case["expected"].strip().splitlines())
    files[base / "case.yaml"] = (
        'schema_version: "1.1"\n'
        f"name: {case['name']}\n"
        "expected_outcome: |\n"
        f"{expected}\n"
    )
    for i, statement in enumerate(case["graders"], start=1):
        name = f"{i:02d}-{slug(statement)}.md"
        files[base / "graders" / name] = GRADER_HEADER + statement.strip() + "\n"
    return files


def validate(cases: dict) -> list[str]:
    problems: list[str] = []
    for skill, skill_cases in cases.items():
        if not (SKILLS_DIR / skill / "SKILL.md").is_file():
            problems.append(f"{skill}: no skills/{skill}/SKILL.md")
        seen: set[str] = set()
        for case in skill_cases:
            name = case.get("name", "")
            where = f"{skill}/{name or '?'}"
            if not CASE_NAME.match(name) or name in RESERVED:
                problems.append(f"{where}: invalid case name")
            if name in seen:
                problems.append(f"{where}: duplicate case name")
            seen.add(name)
            for field in ("prompt", "expected"):
                if not str(case.get(field, "")).strip():
                    problems.append(f"{where}: missing {field}")
            if "---" in case.get("prompt", "").splitlines()[:1]:
                problems.append(f"{where}: prompt must not start with ---")
            graders = case.get("graders") or []
            if not graders:
                problems.append(f"{where}: needs at least one grader")
            fixture = case.get("files")
            if fixture and not (FIXTURES_DIR / fixture).is_dir():
                problems.append(f"{where}: fixture scripts/fixtures/{fixture} does not exist")
    return problems


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--check", action="store_true", help="report differences, write nothing")
    parser.add_argument("--prune", action="store_true", help="remove grader and input files a case no longer has")
    args = parser.parse_args()

    cases = json.loads(CASES_FILE.read_text(encoding="utf-8"))
    if not FIXTURES_DIR.is_dir() and any(c.get("files") for v in cases.values() for c in v):
        subprocess.run([sys.executable, str(ROOT / "scripts" / "make_fixtures.py")], check=True)
    problems = validate(cases)
    if problems:
        print("eval_cases.json has problems:")
        for p in problems:
            print("  -", p)
        return 1

    written = unchanged = stale = pruned = 0
    for skill, skill_cases in cases.items():
        for case in skill_cases:
            wanted = case_files(skill, case)
            for rel, content in wanted.items():
                path = ROOT / rel
                data = content if isinstance(content, bytes) else content.encode("utf-8")
                current = path.read_bytes() if path.is_file() else None
                if current == data:
                    unchanged += 1
                    continue
                if args.check:
                    stale += 1
                    print("out of date:", rel.as_posix())
                    continue
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_bytes(data)
                written += 1

            # Files this case used to have and no longer does (a reworded grader, a changed fixture).
            base = ROOT / "skills" / skill / "evals" / case["name"]
            for folder in ("graders", "files"):
                for path in sorted((base / folder).rglob("*")) if (base / folder).is_dir() else []:
                    rel = path.relative_to(ROOT)
                    if not path.is_file() or rel in wanted:
                        continue
                    if args.check:
                        stale += 1
                        print("no longer part of the case:", rel.as_posix())
                    elif args.prune:
                        try:
                            path.unlink()
                        except OSError:
                            target = ROOT / "_to_delete" / rel
                            target.parent.mkdir(parents=True, exist_ok=True)
                            shutil.move(str(path), str(target))
                        pruned += 1
                    else:
                        print("left in place (run with --prune to remove):", rel.as_posix())

    total_cases = sum(len(v) for v in cases.values())
    if args.check:
        print(f"{len(cases)} skills, {total_cases} cases: {unchanged} files current, {stale} out of date")
        return 1 if stale else 0
    print(f"{len(cases)} skills, {total_cases} cases: wrote {written} files, {unchanged} already current"
          + (f", removed {pruned}" if pruned else ""))
    return 0


if __name__ == "__main__":
    sys.exit(main())
