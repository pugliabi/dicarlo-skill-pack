#!/usr/bin/env python3
"""Check a folder of knowledge cards for completeness.

    python check_cards.py PATH/TO/knowledge [--json]

For every card (*.md except index.md) it checks:
  - frontmatter has table, kind, owner, steward, updated and status
  - status is one of: trusted, use with care, do not use
  - the required sections are present: What it is, Grain, Which copy to use,
    Freshness, Known quirks
  - Grain and "Which copy to use" are not empty (the word Unknown counts,
    as long as it says who to ask)
It also checks that index.md exists and mentions every card (a single card
without an index is a warning, not an error).

Warnings (do not fail): a card older than 180 days; an owner of Unknown.

Exits 0 when there are no errors, 1 otherwise. Standard library only.
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import re
import sys
from pathlib import Path

FRONT = ("table", "kind", "owner", "steward", "updated", "status")
STATUSES = {"trusted", "use with care", "do not use"}
SECTIONS = ("What it is", "Grain", "Which copy to use", "Freshness", "Known quirks")
MUST_FILL = ("Grain", "Which copy to use")


def parse(text: str) -> tuple[dict[str, str], dict[str, str]]:
    meta: dict[str, str] = {}
    body = text
    if text.startswith("---"):
        parts = text.split("\n---", 1)
        if len(parts) == 2:
            for line in parts[0].splitlines()[1:]:
                if ":" in line:
                    k, v = line.split(":", 1)
                    meta[k.strip()] = v.split("#", 1)[0].strip().strip('"')
            body = parts[1]
    sections: dict[str, str] = {}
    current = None
    for line in body.splitlines():
        m = re.match(r"^##\s+(.*\S)\s*$", line)
        if m:
            current = m.group(1)
            sections[current] = ""
        elif current is not None:
            sections[current] += line + "\n"
    return meta, sections


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("folder", type=Path)
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args()

    report: dict = {"cards": {}, "errors": [], "warnings": []}
    cards = sorted(p for p in args.folder.glob("*.md") if p.name.lower() != "index.md")
    if not cards:
        report["errors"].append("no cards found")

    index = args.folder / "index.md"
    index_text = index.read_text(encoding="utf-8") if index.is_file() else None
    if index_text is None:
        # One card on its own does not need an index; two or more do.
        if len(cards) > 1:
            report["errors"].append("index.md is missing")
        else:
            report["warnings"].append("no index.md (fine for a single card; add one when there are more)")

    for card in cards:
        errors: list[str] = []
        warnings: list[str] = []
        meta, sections = parse(card.read_text(encoding="utf-8"))
        for key in FRONT:
            if not meta.get(key):
                errors.append(f"frontmatter missing {key}")
        if meta.get("status") and meta["status"].lower() not in STATUSES:
            errors.append(f"status {meta['status']!r} is not one of {sorted(STATUSES)}")
        for name in SECTIONS:
            match = next((s for s in sections if s.lower().startswith(name.lower())), None)
            if match is None:
                errors.append(f"missing section: {name}")
            elif name in MUST_FILL:
                content = sections[match].strip()
                if not content:
                    errors.append(f"section {name} is empty")
                elif re.search(r"\bunknown\b", content, re.I) and not re.search(r"\bask\b", content, re.I):
                    errors.append(f"section {name} says Unknown without saying who to ask")
        if meta.get("owner", "").lower().startswith("unknown"):
            warnings.append("owner is Unknown")
        try:
            age = (dt.date.today() - dt.date.fromisoformat(meta.get("updated", ""))).days
            if age > 180:
                warnings.append(f"card is {age} days old")
        except ValueError:
            if meta.get("updated"):
                errors.append("updated is not a YYYY-MM-DD date")
        if index_text is not None and card.stem not in index_text and meta.get("table", "\0") not in index_text:
            errors.append("not listed in index.md")
        report["cards"][card.name] = {"errors": errors, "warnings": warnings, "status": meta.get("status")}

    failed = bool(report["errors"]) or any(c["errors"] for c in report["cards"].values())
    report["passed"] = not failed
    if args.json:
        print(json.dumps(report, indent=2))
    else:
        for e in report["errors"]:
            print("ERROR", e)
        for name, c in report["cards"].items():
            print(("FAIL " if c["errors"] else "ok   ") + name + (f"  [{c['status']}]" if c["status"] else ""))
            for e in c["errors"]:
                print("       error:", e)
            for w in c["warnings"]:
                print("       warning:", w)
        for w in report["warnings"]:
            print("warning:", w)
        print("Cards are complete." if not failed else "Cards have errors.")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
