#!/usr/bin/env python3
"""Check that a skill's test cases follow the evals/ layout.

    python check_cases.py PATH/TO/SKILL [--json]

For every folder under PATH/TO/SKILL/evals it checks:
  - the folder name is lowercase-with-hyphens and not a reserved word
  - prompt.md starts with a settings block (tags, max_turns, timeout_seconds,
    allowed_tools) followed by a non-empty task
  - case.yaml has schema_version "1.1", a name equal to the folder name,
    and a non-empty expected_outcome
  - graders/ holds at least one grader with type, focus and weight, and a
    non-empty statement (a file named 00-placeholder.md is reported, not counted)

It also warns when a skill has fewer than three cases, because one main case,
one edge and one trap is the practical minimum.

Exits 0 when there are no errors (warnings do not fail), 1 otherwise.
Standard library only.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

NAME = re.compile(r"^[a-z][a-z0-9-]*$")
RESERVED = {"results", "mocks", "node_modules", "files", "true", "false", "null"}
PROMPT_KEYS = ("tags", "max_turns", "timeout_seconds", "allowed_tools")
GRADER_KEYS = ("type", "focus", "weight")


def split_frontmatter(text: str) -> tuple[dict[str, str], str]:
    if not text.startswith("---"):
        return {}, text
    parts = text.split("\n---", 1)
    if len(parts) != 2:
        return {}, text
    meta = {}
    for line in parts[0].splitlines()[1:]:
        if ":" in line and not line.startswith((" ", "\t")):
            key, value = line.split(":", 1)
            meta[key.strip()] = value.strip()
    return meta, parts[1].lstrip("\n")


def check_case(case: Path) -> tuple[list[str], list[str]]:
    errors: list[str] = []
    warnings: list[str] = []
    name = case.name

    if not NAME.match(name) or name in RESERVED:
        errors.append("folder name must be lowercase-with-hyphens and not a reserved word")

    prompt = case / "prompt.md"
    if not prompt.is_file():
        errors.append("missing prompt.md")
    else:
        meta, body = split_frontmatter(prompt.read_text(encoding="utf-8"))
        missing = [k for k in PROMPT_KEYS if k not in meta]
        if missing:
            errors.append(f"prompt.md settings block is missing: {', '.join(missing)}")
        if not body.strip():
            errors.append("prompt.md has no task after the settings block")
        elif body.lstrip().startswith("---"):
            errors.append("the task in prompt.md must not start with ---")

    case_yaml = case / "case.yaml"
    if not case_yaml.is_file():
        errors.append("missing case.yaml")
    else:
        text = case_yaml.read_text(encoding="utf-8")
        if not re.search(r'^schema_version:\s*"1\.1"\s*$', text, re.M):
            errors.append('case.yaml needs schema_version: "1.1"')
        m = re.search(r"^name:\s*(\S+)\s*$", text, re.M)
        if not m or m.group(1) != name:
            errors.append("case.yaml name must equal the folder name")
        outcome = re.search(r"^expected_outcome:\s*(\|?\s*\n(?:[ \t]+.*\n?)+|\S.*)$", text, re.M)
        if not outcome or not outcome.group(1).strip(" |\n"):
            errors.append("case.yaml needs a non-empty expected_outcome")

    graders_dir = case / "graders"
    graders = sorted(graders_dir.glob("*.md")) if graders_dir.is_dir() else []
    real = [g for g in graders if g.name != "00-placeholder.md"]
    if not graders:
        errors.append("graders/ needs at least one .md file")
    elif not real:
        warnings.append("only the placeholder grader is present; this case is not graded")
    for grader in real:
        meta, body = split_frontmatter(grader.read_text(encoding="utf-8"))
        missing = [k for k in GRADER_KEYS if k not in meta]
        if missing:
            errors.append(f"{grader.name}: settings block is missing {', '.join(missing)}")
        if not body.strip():
            errors.append(f"{grader.name}: no statement to check")
        elif re.search(r"\b(high quality|good quality|uses the skill|is correct)\b", body, re.I):
            warnings.append(f"{grader.name}: statement looks subjective; state something plainly true or false")
    return errors, warnings


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("skill", type=Path)
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args()

    evals = args.skill / "evals"
    report: dict = {"skill": args.skill.name, "cases": {}, "warnings": []}
    if not evals.is_dir():
        report["errors"] = ["no evals/ folder"]
    else:
        cases = sorted(p for p in evals.iterdir() if p.is_dir())
        for case in cases:
            errors, warnings = check_case(case)
            report["cases"][case.name] = {"errors": errors, "warnings": warnings}
        if len(cases) < 3:
            report["warnings"].append(f"{len(cases)} case(s): aim for at least three (main job, an edge, a trap)")
        report["errors"] = [] if cases else ["evals/ contains no case folders"]

    failed = bool(report.get("errors")) or any(c["errors"] for c in report["cases"].values())
    report["passed"] = not failed

    if args.json:
        print(json.dumps(report, indent=2))
    else:
        for e in report.get("errors", []):
            print("ERROR", e)
        for name, result in report["cases"].items():
            status = "FAIL" if result["errors"] else "ok  "
            print(f"{status} {name}")
            for e in result["errors"]:
                print("       error:", e)
            for w in result["warnings"]:
                print("       warning:", w)
        for w in report["warnings"]:
            print("warning:", w)
        print("Layout is valid." if not failed else "Layout has errors.")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
