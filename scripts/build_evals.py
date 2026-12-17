#!/usr/bin/env python3
"""Generate each skill's evals/ folder from scripts/eval_cases.json.

The test cases for every skill are authored in one file, scripts/eval_cases.json,
so they are easy to read and edit together. This script expands them into the
folder layout that Claude Code's plugin evaluation command reads:

    skills/<skill>/evals/<case>/prompt.md
    skills/<skill>/evals/<case>/case.yaml
    skills/<skill>/evals/<case>/graders/NN-short-name.md

Run from the repository root:

    python scripts/build_evals.py            # write the folders
    python scripts/build_evals.py --check    # report what is out of date, write nothing

It only writes files that are missing or different, and never deletes anything.
Standard library only.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CASES_FILE = ROOT / "scripts" / "eval_cases.json"
SKILLS_DIR = ROOT / "skills"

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


def case_files(skill: str, case: dict) -> dict[Path, str]:
    """Return {relative path: content} for one case."""
    base = Path("skills") / skill / "evals" / case["name"]
    files: dict[Path, str] = {}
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
    return problems


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--check", action="store_true", help="report differences, write nothing")
    args = parser.parse_args()

    cases = json.loads(CASES_FILE.read_text(encoding="utf-8"))
    problems = validate(cases)
    if problems:
        print("eval_cases.json has problems:")
        for p in problems:
            print("  -", p)
        return 1

    written = unchanged = stale = 0
    for skill, skill_cases in cases.items():
        for case in skill_cases:
            for rel, content in case_files(skill, case).items():
                path = ROOT / rel
                current = path.read_text(encoding="utf-8") if path.is_file() else None
                if current == content:
                    unchanged += 1
                    continue
                if args.check:
                    stale += 1
                    print("out of date:", rel.as_posix())
                    continue
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_text(content, encoding="utf-8", newline="\n")
                written += 1

    total_cases = sum(len(v) for v in cases.values())
    if args.check:
        print(f"{len(cases)} skills, {total_cases} cases: {unchanged} files current, {stale} out of date")
        return 1 if stale else 0
    print(f"{len(cases)} skills, {total_cases} cases: wrote {written} files, {unchanged} already current")
    return 0


if __name__ == "__main__":
    sys.exit(main())
