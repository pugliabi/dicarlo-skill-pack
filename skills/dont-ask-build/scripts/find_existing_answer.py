#!/usr/bin/env python3
"""Search Power BI project files for a measure or visual that already answers a question.

    python find_existing_answer.py PATH/TO/WORKSPACE "sales" "month" [--json]

Walks the folder for semantic model definitions (*.tmdl) and report
definitions (visual.json under a *.Report folder) and lists:
  - measures: name, table, expression, description, model
  - visuals: report, page, visual type, title, and the fields it shows

Then ranks them by how many of the search terms appear in the name, title,
description or fields. With no terms it lists everything.

Use it for the "look for an existing answer first" step, so the search is the
same every time and covers every project in the folder. It reads files only.
Standard library only.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

MEASURE = re.compile(r"^\s*measure\s+('(?:[^']|'')+'|[^\s=]+)\s*=\s*(.*)$")
TABLE = re.compile(r"^\s*table\s+('(?:[^']|'')+'|\S+)")
DESCRIPTION = re.compile(r"^\s*///\s?(.*)$")


def unquote(name: str) -> str:
    return name[1:-1].replace("''", "'") if name.startswith("'") else name


def measures_in(tmdl: Path, root: Path) -> list[dict]:
    found: list[dict] = []
    table = tmdl.stem
    pending_description: list[str] = []
    lines = tmdl.read_text(encoding="utf-8", errors="replace").splitlines()
    i = 0
    while i < len(lines):
        line = lines[i]
        t = TABLE.match(line)
        if t and not line.startswith(("\t", " ")):
            table = unquote(t.group(1))
        d = DESCRIPTION.match(line)
        if d:
            pending_description.append(d.group(1))
            i += 1
            continue
        m = MEASURE.match(line)
        if m:
            indent = len(line) - len(line.lstrip())
            expression = [m.group(2).strip()]
            j = i + 1
            # Continuation lines of a multi-line expression are indented deeper than the measure line
            # and are not property assignments such as formatString: or lineageTag:.
            while j < len(lines):
                nxt = lines[j]
                if not nxt.strip():
                    j += 1
                    continue
                nxt_indent = len(nxt) - len(nxt.lstrip())
                if nxt_indent <= indent or re.match(r"^\s*[A-Za-z]+\s*:", nxt):
                    break
                expression.append(nxt.strip())
                j += 1
            model = next((p.name for p in tmdl.parents if p.name.endswith(".SemanticModel")), "")
            found.append(
                {
                    "kind": "measure",
                    "name": unquote(m.group(1)),
                    "table": table,
                    "expression": " ".join(e for e in expression if e).strip("` "),
                    "description": " ".join(pending_description).strip(),
                    "model": model,
                    "path": str(tmdl.relative_to(root)),
                }
            )
        pending_description = []
        i += 1
    return found


def collect_fields(node, out: set[str]) -> None:
    """Collect Entity.Property names from a visual's query, wherever they sit."""
    if isinstance(node, dict):
        for key in ("Measure", "Column", "Aggregation"):
            inner = node.get(key)
            if isinstance(inner, dict):
                prop = inner.get("Property")
                entity = (inner.get("Expression") or {}).get("SourceRef", {}).get("Entity")
                if prop:
                    out.add(f"{entity}.{prop}" if entity else prop)
        for value in node.values():
            collect_fields(value, out)
    elif isinstance(node, list):
        for item in node:
            collect_fields(item, out)


def literal(node) -> str | None:
    """Find the first literal string value under a node (used for titles)."""
    if isinstance(node, dict):
        lit = node.get("Literal")
        if isinstance(lit, dict) and isinstance(lit.get("Value"), str):
            return lit["Value"].strip("'")
        for value in node.values():
            found = literal(value)
            if found:
                return found
    elif isinstance(node, list):
        for item in node:
            found = literal(item)
            if found:
                return found
    return None


def visuals_in(visual_json: Path, root: Path) -> list[dict]:
    try:
        data = json.loads(visual_json.read_text(encoding="utf-8"))
    except (json.JSONDecodeError, OSError):
        return []
    visual = data.get("visual", {})
    fields: set[str] = set()
    collect_fields(visual.get("query", {}), fields)
    title = literal((visual.get("visualContainerObjects") or {}).get("title")) or literal(
        (data.get("visualContainerObjects") or {}).get("title")
    )
    page_dir = visual_json.parent.parent.parent
    page_name = page_dir.name
    page_json = page_dir / "page.json"
    if page_json.is_file():
        try:
            page_name = json.loads(page_json.read_text(encoding="utf-8")).get("displayName", page_name)
        except json.JSONDecodeError:
            pass
    report = next((p.name for p in visual_json.parents if p.name.endswith(".Report")), "")
    return [
        {
            "kind": "visual",
            "report": report,
            "page": page_name,
            "visual_type": visual.get("visualType", ""),
            "title": title or "",
            "fields": sorted(fields),
            "path": str(visual_json.relative_to(root)),
        }
    ]


def score(item: dict, terms: list[str]) -> int:
    haystack = " ".join(
        str(item.get(k, "")) for k in ("name", "description", "title", "page", "report", "table", "expression")
    ) + " " + " ".join(item.get("fields", []))
    haystack = haystack.lower()
    return sum(1 for t in terms if t.lower() in haystack)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("workspace", type=Path)
    parser.add_argument("terms", nargs="*")
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args()

    root = args.workspace
    items: list[dict] = []
    for tmdl in sorted(root.rglob("*.tmdl")):
        items.extend(measures_in(tmdl, root))
    for visual in sorted(root.rglob("visual.json")):
        items.extend(visuals_in(visual, root))

    for item in items:
        item["score"] = score(item, args.terms) if args.terms else 0
    if args.terms:
        items = [i for i in items if i["score"] > 0]
    items.sort(key=lambda i: (-i["score"], i["kind"], i.get("name") or i.get("title") or ""))

    if args.json:
        print(json.dumps(items, indent=2))
        return 0

    if not items:
        print("Nothing found." if args.terms else "No measures or visuals found in this folder.")
        return 0
    for item in items:
        if item["kind"] == "measure":
            print(f"MEASURE  {item['name']}  (table {item['table']}, model {item['model']})")
            print(f"         = {item['expression']}")
            if item["description"]:
                print(f"         {item['description']}")
        else:
            print(f"VISUAL   {item['title'] or '(no title)'}  [{item['visual_type']}]")
            print(f"         report {item['report']}, page {item['page']}")
            print(f"         fields: {', '.join(item['fields']) or '(none found)'}")
        print(f"         {item['path']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
