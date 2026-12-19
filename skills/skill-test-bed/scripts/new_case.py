#!/usr/bin/env python3
"""Create a new test case folder for a skill, in the evals/ layout.

    python new_case.py PATH/TO/SKILL CASE-NAME \
        --prompt "the task as a user would type it" \
        --expected "what a good result looks like" \
        --grader "First checkable statement." \
        --grader "Second checkable statement."

Creates PATH/TO/SKILL/evals/CASE-NAME/ with prompt.md, case.yaml and one
grader file per --grader. With no --grader it writes a placeholder so the
case loads; replace it before relying on the case.

Refuses to overwrite an existing case. Standard library only.
"""
from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

NAME = re.compile(r"^[a-z][a-z0-9-]*$")
RESERVED = {"results", "mocks", "node_modules", "files", "true", "false", "null"}


def slug(text: str, words: int = 5) -> str:
    return "-".join(re.findall(r"[a-z0-9]+", text.lower())[:words]) or "check"


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("skill", type=Path)
    parser.add_argument("case")
    parser.add_argument("--prompt", required=True)
    parser.add_argument("--expected", required=True)
    parser.add_argument("--grader", action="append", default=[])
    parser.add_argument("--max-turns", type=int, default=20)
    args = parser.parse_args()

    if not NAME.match(args.case) or args.case in RESERVED:
        print("Case name must be lowercase-with-hyphens, start with a letter, and not be a reserved word.")
        return 1
    if not (args.skill / "SKILL.md").is_file():
        print(f"No SKILL.md in {args.skill}; point this at a skill folder.")
        return 1
    if args.prompt.lstrip().startswith("---"):
        print("The prompt must not start with ---.")
        return 1

    case = args.skill / "evals" / args.case
    if case.exists():
        print(f"{case} already exists; not overwriting.")
        return 1
    (case / "graders").mkdir(parents=True)

    (case / "prompt.md").write_text(
        "---\n"
        f"tags: [{args.skill.name}]\n"
        f"max_turns: {args.max_turns}\n"
        "timeout_seconds: 600\n"
        "allowed_tools: [Read, Glob, Grep, Skill, Write, Edit, Bash]\n"
        "---\n\n"
        f"{args.prompt.strip()}\n",
        encoding="utf-8",
    )
    expected = "\n".join("  " + line for line in args.expected.strip().splitlines())
    (case / "case.yaml").write_text(
        f'schema_version: "1.1"\nname: {args.case}\nexpected_outcome: |\n{expected}\n',
        encoding="utf-8",
    )
    if args.grader:
        for i, statement in enumerate(args.grader, start=1):
            (case / "graders" / f"{i:02d}-{slug(statement)}.md").write_text(
                f"---\ntype: llm\nfocus: trace\nweight: 1\n---\n\n{statement.strip()}\n", encoding="utf-8"
            )
    else:
        (case / "graders" / "00-placeholder.md").write_text(
            "---\ntype: llm\nfocus: trace\nweight: 1\n---\n\n"
            "Placeholder: this case is reviewed by a person and has no assertions yet.\n",
            encoding="utf-8",
        )
    print(f"Created {case}")
    if not args.grader:
        print("No graders given: wrote a placeholder. Add checkable statements before relying on this case.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
