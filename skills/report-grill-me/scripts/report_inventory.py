#!/usr/bin/env python3
"""List what a Power BI project contains, so questions about a report start from what is there.

    python report_inventory.py PATH/TO/FOLDER [--json]

Walks the folder for reports saved as project files (a *.Report folder with
page.json and visual.json files) and semantic models saved as TMDL, and prints:
  - each report, its pages in order, and each visual's type, title and fields
  - each model's measures with their expressions and descriptions
  - measures no visual uses, and fields visuals use that are not measures

It reads files only. Standard library only.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

MEASURE = re.compile(r"^\s*measure\s+('(?:[^']|'')+'|[^\s=]+)\s*=\s*(.*)$")
TABLE = re.compile(r"^table\s+('(?:[^']|'')+'|\S+)")
DESCRIPTION = re.compile(r"^\s*///\s?(.*)$")


def unquote(name: str) -> str:
    return name[1:-1].replace("''", "'") if name.startswith("'") else name


def load(path: Path):
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return None


def fields_of(node, out: list[dict]) -> None:
    if isinstance(node, dict):
        for kind in ("Measure", "Column", "Aggregation"):
            inner = node.get(kind)
            if isinstance(inner, dict) and inner.get("Property"):
                entity = (inner.get("Expression") or {}).get("SourceRef", {}).get("Entity", "")
                out.append({"kind": kind.lower(), "name": f"{entity}.{inner['Property']}" if entity else inner["Property"]})
        for value in node.values():
            fields_of(value, out)
    elif isinstance(node, list):
        for item in node:
            fields_of(item, out)


def literal(node):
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


def read_report(report: Path) -> dict:
    pages_dir = report / "definition" / "pages"
    order = (load(pages_dir / "pages.json") or {}).get("pageOrder", [])
    page_dirs = [p for p in pages_dir.iterdir() if p.is_dir()] if pages_dir.is_dir() else []
    page_dirs.sort(key=lambda p: order.index(p.name) if p.name in order else len(order))
    pages = []
    for page_dir in page_dirs:
        page = load(page_dir / "page.json") or {}
        visuals = []
        for vfile in sorted(page_dir.glob("visuals/*/visual.json")):
            data = load(vfile) or {}
            visual = data.get("visual", {})
            found: list[dict] = []
            fields_of(visual.get("query", {}), found)
            seen, unique = set(), []
            for f in found:
                if f["name"] not in seen:
                    seen.add(f["name"])
                    unique.append(f)
            title = literal((visual.get("visualContainerObjects") or {}).get("title"))
            visuals.append({"name": data.get("name", vfile.parent.name), "type": visual.get("visualType", ""),
                            "title": title or "", "fields": unique})
        pages.append({"name": page.get("displayName", page_dir.name), "visuals": visuals})
    return {"report": report.name, "pages": pages}


def read_measures(model: Path) -> list[dict]:
    measures = []
    for tmdl in sorted(model.rglob("*.tmdl")):
        table, description = tmdl.stem, []
        for line in tmdl.read_text(encoding="utf-8", errors="replace").splitlines():
            t = TABLE.match(line)
            if t:
                table = unquote(t.group(1))
            d = DESCRIPTION.match(line)
            if d:
                description.append(d.group(1))
                continue
            m = MEASURE.match(line)
            if m:
                measures.append({"name": unquote(m.group(1)), "table": table,
                                 "expression": m.group(2).strip() or "(multi-line, see file)",
                                 "description": " ".join(description).strip()})
            description = []
    return measures


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("folder", type=Path)
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args()

    reports = [read_report(p) for p in sorted(args.folder.rglob("*.Report")) if p.is_dir()]
    models = [{"model": p.name, "measures": read_measures(p)} for p in sorted(args.folder.rglob("*.SemanticModel")) if p.is_dir()]

    used = {f["name"].split(".", 1)[-1] for r in reports for pg in r["pages"] for v in pg["visuals"] for f in v["fields"] if f["kind"] == "measure"}
    unused = [f"{m['table']}.{m['name']}" for model in models for m in model["measures"] if m["name"] not in used]
    result = {"reports": reports, "models": models, "measures_no_visual_uses": unused}

    if args.json:
        print(json.dumps(result, indent=2))
        return 0
    if not reports and not models:
        print("No *.Report or *.SemanticModel folders found here.")
        return 0
    for r in reports:
        print(f"REPORT  {r['report']}")
        for i, page in enumerate(r["pages"], start=1):
            print(f"  Page {i}: {page['name']}  ({len(page['visuals'])} visuals)")
            for v in page["visuals"]:
                names = ", ".join(f["name"] for f in v["fields"]) or "(no fields found)"
                print(f"    - {v['type'] or 'visual'}: {v['title'] or '(no title)'}  [{names}]")
    for model in models:
        print(f"MODEL   {model['model']}")
        for m in model["measures"]:
            print(f"    measure {m['table']}[{m['name']}] = {m['expression']}")
            if m["description"]:
                print(f"            {m['description']}")
    if unused:
        print("Measures no visual uses: " + ", ".join(unused))
    return 0


if __name__ == "__main__":
    sys.exit(main())
