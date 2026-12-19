#!/usr/bin/env python3
"""Count what a semantic model saved as TMDL says about itself, as evidence for a readiness review.

    python model_inventory.py PATH/TO/Name.SemanticModel [--json]

Reads the model's .tmdl files and reports, by name:
  - tables, with whether each has a description and whether it is hidden
  - measures with and without a description, and their expressions
  - visible columns with and without a description; key-looking columns left visible
  - relationships: bidirectional, many-to-many, inactive
  - whether a date table is marked
  - names that look alike, and names with prefixes, underscores or abbreviations

It does not score anything. The numbers and names are the evidence; the
scoring and the stranger test are judgement. It reads files only.
Standard library only.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

NAME = r"('(?:[^']|'')+'|[^\s=:]+)"
TABLE = re.compile(rf"^table\s+{NAME}")
MEASURE = re.compile(rf"^\tmeasure\s+{NAME}\s*=\s*(.*)$")
COLUMN = re.compile(rf"^\tcolumn\s+{NAME}")
REL = re.compile(r"^relationship\s+(\S+)")
PROP = re.compile(r"^\t+(\w+)\s*:\s*(.*)$")
FLAG = re.compile(r"^\t+(isHidden|isKey|isActive)\s*$")
DESC = re.compile(r"^\t*///\s?(.*)$")
KEYISH = re.compile(r"(key|_id|id|sk|code)$", re.I)
TECH_NAME = re.compile(r"^(tbl|dim|fact|vw|stg|f_|d_)|_|\b[A-Z]{2,}\b.*\b(Adj|Amt|Qty|Cust|Prod|Dt|Nbr|No)\b|\b(Adj|Amt|Qty|Cust|Dt|Nbr)\b")


def unq(name: str) -> str:
    return name[1:-1].replace("''", "'") if name.startswith("'") else name


def parse(model: Path) -> dict:
    tables, measures, columns, relationships = [], [], [], []
    for tmdl in sorted(model.rglob("*.tmdl")):
        table = None
        current = None
        pending: list[str] = []
        for raw in tmdl.read_text(encoding="utf-8", errors="replace").splitlines():
            line = raw.replace("    ", "\t")
            d = DESC.match(line)
            if d:
                pending.append(d.group(1))
                continue
            t, m, c, r = TABLE.match(line), MEASURE.match(line), COLUMN.match(line), REL.match(line)
            if t:
                table = {"name": unq(t.group(1)), "description": " ".join(pending), "hidden": False, "date_table": False}
                tables.append(table); current = table
            elif m and table:
                current = {"table": table["name"], "name": unq(m.group(1)), "expression": m.group(2).strip(), "description": " ".join(pending), "hidden": False}
                measures.append(current)
            elif c and table:
                current = {"table": table["name"], "name": unq(c.group(1)), "description": " ".join(pending), "hidden": False, "key": False}
                columns.append(current)
            elif r:
                current = {"id": r.group(1), "from": "", "to": "", "bidirectional": False, "many_to_many": False, "active": True}
                relationships.append(current)
            elif current is not None:
                f, pr = FLAG.match(line), PROP.match(line)
                if f:
                    if f.group(1) == "isHidden": current["hidden"] = True
                    if f.group(1) == "isKey" and "key" in current: current["key"] = True
                elif pr:
                    k, v = pr.group(1), pr.group(2).strip()
                    if k == "dataCategory" and v == "Time" and "date_table" in current: current["date_table"] = True
                    if k == "fromColumn": current["from"] = v
                    if k == "toColumn": current["to"] = v
                    if k == "crossFilteringBehavior" and v == "bothDirections": current["bidirectional"] = True
                    if k in ("fromCardinality", "toCardinality") and "many_to_many" in current:
                        current.setdefault("_card", {})[k] = v
                    if k == "isActive" and v == "false": current["active"] = False
                    if k == "isHidden" and v.lower() == "true": current["hidden"] = True
                elif line.strip() and "expression" in current and line.startswith("\t\t") and not PROP.match(line):
                    current["expression"] = (current["expression"] + " " + line.strip()).strip()
            if not d:
                pending = []
    for r in relationships:
        card = r.pop("_card", {})
        r["many_to_many"] = card.get("fromCardinality") == "many" and card.get("toCardinality") == "many"
    return {"tables": tables, "measures": measures, "columns": columns, "relationships": relationships}


def alike(names: list[str]) -> list[list[str]]:
    def norm(n): return re.sub(r"[^a-z]", "", re.sub(r"\b(total|amount|amt|value|sum)\b", "", n.lower()))
    groups: dict[str, list[str]] = {}
    for n in names:
        groups.setdefault(norm(n), []).append(n)
    return [sorted(g) for k, g in groups.items() if len(g) > 1 and k]


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("model", type=Path)
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args()
    m = parse(args.model)
    visible_cols = [c for c in m["columns"] if not c["hidden"]]
    out = {
        "tables": len(m["tables"]),
        "tables_without_description": [t["name"] for t in m["tables"] if not t["description"] and not t["hidden"]],
        "measures": len(m["measures"]),
        "measures_described": [x["name"] for x in m["measures"] if x["description"]],
        "measures_without_description": [x["name"] for x in m["measures"] if not x["description"]],
        "visible_columns": len(visible_cols),
        "visible_columns_described": sum(1 for c in visible_cols if c["description"]),
        "key_like_columns_left_visible": [f"{c['table']}[{c['name']}]" for c in visible_cols if c["key"] or KEYISH.search(c["name"])],
        "bidirectional_relationships": [f"{r['from']} <-> {r['to']}" for r in m["relationships"] if r["bidirectional"]],
        "many_to_many_relationships": [f"{r['from']} - {r['to']}" for r in m["relationships"] if r["many_to_many"]],
        "inactive_relationships": [f"{r['from']} -> {r['to']}" for r in m["relationships"] if not r["active"]],
        "date_tables_marked": [t["name"] for t in m["tables"] if t["date_table"]],
        "look_alike_measure_names": alike([x["name"] for x in m["measures"]]),
        "technical_looking_names": sorted({t["name"] for t in m["tables"] if TECH_NAME.search(t["name"])} | {x["name"] for x in m["measures"] if TECH_NAME.search(x["name"])}),
        "measure_expressions": {x["name"]: x["expression"] for x in m["measures"]},
    }
    if args.json:
        print(json.dumps(out, indent=2)); return 0
    print(f"Tables: {out['tables']}  (no description: {', '.join(out['tables_without_description']) or 'none'})")
    print(f"Measures: {out['measures']}, described: {len(out['measures_described'])}")
    print(f"  without a description: {', '.join(out['measures_without_description']) or 'none'}")
    print(f"Visible columns: {out['visible_columns']}, described: {out['visible_columns_described']}")
    print(f"Key-like columns left visible: {', '.join(out['key_like_columns_left_visible']) or 'none'}")
    print(f"Bidirectional relationships: {', '.join(out['bidirectional_relationships']) or 'none'}")
    print(f"Many-to-many relationships: {', '.join(out['many_to_many_relationships']) or 'none'}")
    print(f"Inactive relationships: {', '.join(out['inactive_relationships']) or 'none'}")
    print(f"Date table marked: {', '.join(out['date_tables_marked']) or 'NONE'}")
    print(f"Look-alike measure names: {out['look_alike_measure_names'] or 'none'}")
    print(f"Technical-looking names: {', '.join(out['technical_looking_names']) or 'none'}")
    print("Measure expressions:")
    for name, expr in out["measure_expressions"].items():
        print(f"  {name} = {expr}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
