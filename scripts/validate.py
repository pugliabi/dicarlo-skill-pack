#!/usr/bin/env python3
"""Check that the skill pack is internally consistent.

Run from the repository root:

    python scripts/validate.py

Checks, for every folder under skills/:
  - SKILL.md exists and starts with YAML frontmatter
  - frontmatter `name` equals the folder name and is lowercase-with-hyphens
  - `description` is present, at most 1024 characters, with no angle brackets
  - the body is under 500 lines
  - the skill has at least two test cases in scripts/eval_cases.json
And across the pack:
  - every skill is listed in README.md
  - every skill appears in exactly one group plugin and in the "all" plugin
    of .claude-plugin/marketplace.json, and every listed path exists
  - the generated evals/ folders are up to date (if they have been generated)
  - each skill's copy of a shared helper matches scripts/shared/

Exits non-zero if anything fails. Standard library only.
"""
from __future__ import annotations

import json
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SKILLS_DIR = ROOT / "skills"
NAME = re.compile(r"^[a-z0-9]+(-[a-z0-9]+)*$")
ALL_PLUGIN = "dicarlo-all"


def frontmatter(text: str) -> tuple[dict[str, str], str]:
    """Parse the simple key: value frontmatter these skills use."""
    if not text.startswith("---\n"):
        return {}, text
    end = text.find("\n---\n", 4)
    if end == -1:
        return {}, text
    meta: dict[str, str] = {}
    for line in text[4:end].splitlines():
        if ":" in line and not line.startswith((" ", "\t")):
            key, value = line.split(":", 1)
            meta[key.strip()] = value.strip().strip('"')
    return meta, text[end + 5 :]


def main() -> int:
    errors: list[str] = []
    skills = sorted(p.name for p in SKILLS_DIR.iterdir() if p.is_dir())
    cases = json.loads((ROOT / "scripts" / "eval_cases.json").read_text(encoding="utf-8"))

    for skill in skills:
        path = SKILLS_DIR / skill / "SKILL.md"
        if not path.is_file():
            errors.append(f"{skill}: missing SKILL.md")
            continue
        meta, body = frontmatter(path.read_text(encoding="utf-8"))
        if not meta:
            errors.append(f"{skill}: SKILL.md has no frontmatter")
            continue
        if meta.get("name") != skill:
            errors.append(f"{skill}: frontmatter name is {meta.get('name')!r}")
        if not NAME.match(skill) or len(skill) > 64:
            errors.append(f"{skill}: name must be lowercase-with-hyphens, 64 characters or fewer")
        description = meta.get("description", "")
        if not description:
            errors.append(f"{skill}: missing description")
        if len(description) > 1024:
            errors.append(f"{skill}: description is {len(description)} characters (limit 1024)")
        if "<" in description or ">" in description:
            errors.append(f"{skill}: description contains angle brackets")
        lines = body.count("\n")
        if lines >= 500:
            errors.append(f"{skill}: body is {lines} lines (keep under 500)")
        if len(cases.get(skill, [])) < 2:
            errors.append(f"{skill}: fewer than two test cases in scripts/eval_cases.json")

    for skill in cases:
        if skill not in skills:
            errors.append(f"eval_cases.json: {skill} has no skill folder")

    readme = (ROOT / "README.md").read_text(encoding="utf-8")
    for skill in skills:
        if f"`{skill}`" not in readme:
            errors.append(f"README.md: {skill} is not listed")

    market = json.loads((ROOT / ".claude-plugin" / "marketplace.json").read_text(encoding="utf-8"))
    for key in ("name", "owner", "plugins"):
        if key not in market:
            errors.append(f"marketplace.json: missing {key}")
    grouped: dict[str, list[str]] = {}
    in_all: set[str] = set()
    for plugin in market.get("plugins", []):
        for rel in plugin.get("skills", []):
            skill = Path(rel).name
            if not (ROOT / rel / "SKILL.md").is_file():
                errors.append(f"marketplace.json: {plugin['name']} lists missing path {rel}")
            if plugin["name"] == ALL_PLUGIN:
                in_all.add(skill)
            else:
                grouped.setdefault(skill, []).append(plugin["name"])
    for skill in skills:
        if skill not in in_all:
            errors.append(f"marketplace.json: {skill} is not in {ALL_PLUGIN}")
        groups = grouped.get(skill, [])
        if len(groups) != 1:
            errors.append(f"marketplace.json: {skill} is in {len(groups)} group plugins (expected 1)")

    if any((SKILLS_DIR / s / "evals").is_dir() for s in skills):
        result = subprocess.run(
            [sys.executable, str(ROOT / "scripts" / "build_evals.py"), "--check"],
            capture_output=True,
            text=True,
        )
        if result.returncode != 0:
            errors.append("evals/ folders are out of date: run python scripts/build_evals.py")

    shared = ROOT / "scripts" / "sync_shared.py"
    if shared.is_file():
        result = subprocess.run([sys.executable, str(shared), "--check"], capture_output=True, text=True)
        if result.returncode != 0:
            errors.append("shared helper copies are out of date: run python scripts/sync_shared.py")

    total_cases = sum(len(v) for v in cases.values())
    if errors:
        print(f"{len(errors)} problem(s):")
        for e in errors:
            print("  -", e)
        return 1
    print(f"OK: {len(skills)} skills, {total_cases} test cases, README and marketplace consistent")
    return 0


if __name__ == "__main__":
    sys.exit(main())
