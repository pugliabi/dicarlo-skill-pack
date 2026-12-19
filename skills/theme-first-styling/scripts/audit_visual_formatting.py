#!/usr/bin/env python3
"""List every formatting value typed onto a visual in a Power BI report saved as project files.

    python audit_visual_formatting.py PATH/TO/Name.Report [--json]

Walks definition/pages/<page>/visuals/<visual>/visual.json and reports each
literal colour, font family, font size, bold/italic flag, border, shadow,
radius and background setting found on a visual, then groups them so the
spread is visible: how many distinct title sizes, how many card styles.

Not counted as overrides: a theme colour reference, and any value driven by a
measure or a rule (conditional formatting). Position, size, titles' text and
alt text are content, not style, and are ignored.

Run it before moving style into the theme (the audit) and again afterwards
(it should report nothing). It reads files only. Exit code 0 when no visual
carries literal formatting, 1 otherwise. Standard library only.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

HEX = re.compile(r"^'?#(?:[0-9A-Fa-f]{6}|[0-9A-Fa-f]{8}|[0-9A-Fa-f]{3})'?$")
DYNAMIC = ("Measure", "FillRule", "Conditional", "Aggregation", "Column", "ThemeDataColor")
STYLE_KEYS = ("font", "color", "colour", "bold", "italic", "underline", "border", "radius", "shadow", "background",
              "transparency", "padding", "outline", "strokewidth", "weight")
CONTENT_PROPS = {"text", "alttext", "show", "titlewrap"}


def load(path: Path):
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return None


def literals(node, path=()):
    if isinstance(node, dict):
        lit = node.get("Literal")
        if isinstance(lit, dict) and "Value" in lit:
            yield path, str(lit["Value"])
        for k, v in node.items():
            if k in DYNAMIC:
                continue
            yield from literals(v, path + (k,))
    elif isinstance(node, list):
        for item in node:
            yield from literals(item, path)


def audit(report: Path) -> list[dict]:
    found = []
    pages_dir = report / "definition" / "pages"
    for vf in sorted(pages_dir.glob("*/visuals/*/visual.json")):
        data = load(vf) or {}
        visual = data.get("visual", {})
        page = (load(vf.parent.parent.parent / "page.json") or {}).get("displayName", vf.parent.parent.parent.name)
        container = data.get("visualContainerObjects") or visual.get("visualContainerObjects") or {}
        for scope, objects in (("visual", visual.get("objects") or {}), ("container", container)):
            for obj, entries in objects.items():
                for entry in entries or []:
                    for prop, value in (entry.get("properties") or {}).items():
                        if prop.lower() in CONTENT_PROPS:
                            continue
                        for _, lit in literals(value):
                            is_style = HEX.match(lit) or any(k in prop.lower() for k in STYLE_KEYS) or any(k in obj.lower() for k in ("border", "shadow", "background"))
                            if is_style:
                                found.append({"page": page, "visual": data.get("name", vf.parent.name), "type": visual.get("visualType", ""),
                                              "object": obj, "property": prop, "value": lit.strip("'"), "file": str(vf.relative_to(report))})
    return found


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("report", type=Path)
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args()

    found = audit(args.report)
    by_setting: dict[str, Counter] = defaultdict(Counter)
    for f in found:
        by_setting[f"{f['type']} {f['object']}.{f['property']}"][f["value"]] += 1
    if args.json:
        print(json.dumps({"overrides": found, "distinct_values": {k: dict(v) for k, v in by_setting.items()}}, indent=2))
        return 1 if found else 0
    if not found:
        print("No literal formatting on any visual. Style comes from the theme.")
        return 0
    visuals = {(f["page"], f["visual"]) for f in found}
    print(f"{len(found)} literal formatting values on {len(visuals)} visual(s).\n")
    print("Spread (a setting with more than one value is an inconsistency):")
    for setting, values in sorted(by_setting.items()):
        flag = "  <-- differs" if len(values) > 1 else ""
        print(f"  {setting}: " + ", ".join(f"{v} x{n}" for v, n in values.most_common()) + flag)
    print("\nBy visual:")
    current = None
    for f in found:
        key = (f["page"], f["visual"])
        if key != current:
            print(f"  {f['page']} / {f['visual']} ({f['type']})")
            current = key
        print(f"      {f['object']}.{f['property']} = {f['value']}")
    return 1


if __name__ == "__main__":
    sys.exit(main())
