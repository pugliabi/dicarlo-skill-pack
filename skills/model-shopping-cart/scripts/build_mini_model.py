#!/usr/bin/env python3
"""Carve a small model out of a big one saved as TMDL, keeping definitions and security intact.

    python build_mini_model.py catalog MASTER.SemanticModel [--search text]
    python build_mini_model.py receipt MASTER.SemanticModel --measures "Revenue" "Revenue YTD" --tables Product Region
    python build_mini_model.py build   MASTER.SemanticModel --measures ... --tables ... --out OUTDIR [--name "Sales Mini"]
    python build_mini_model.py build   MASTER.SemanticModel --basket basket.json --out OUTDIR      # rebuild later

catalog  lists measures by display folder and tables by role, with descriptions.
receipt  works out everything the chosen items need (the closure) and says why each thing was added.
build    writes the mini model, basket.json, receipt.md and verify.dax into OUTDIR.

What build guarantees:
  - measure text is copied exactly from the master, never retyped
  - table partitions are copied exactly, so the mini reads the same physical source
  - a security role that filters an included table, or a table that filters one, comes along
  - the master is only read

It cannot run queries. verify.dax holds the queries to run against master and mini.
Standard library only (uses tmdl_reader.py from this folder).
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from collections import deque
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from tmdl_reader import classify_tables, load_model, quote  # noqa: E402

TABLE_REF = re.compile(r"(?:'((?:[^']|'')+)'|\b([A-Za-z_]\w*))\s*\[")
MEASURE_REF = re.compile(r"(?<![\w'\]])\[([^\]]+)\]")
TIME_INTEL = re.compile(r"\b(TOTALYTD|TOTALQTD|TOTALMTD|DATESYTD|DATESQTD|DATESMTD|SAMEPERIODLASTYEAR|DATEADD|PARALLELPERIOD|DATESINPERIOD|PREVIOUSMONTH|PREVIOUSYEAR|PREVIOUSQUARTER|LASTDATE|FIRSTDATE)\s*\(", re.I)


def closure(model: dict, want_measures: list[str], want_tables: list[str]) -> dict:
    tables = {t["name"]: t for t in model["tables"]}
    measures = {m["name"]: m for t in model["tables"] for m in t["measures"]}
    lower_m = {k.lower(): k for k in measures}
    lower_t = {k.lower(): k for k in tables}
    unknown = [m for m in want_measures if m.lower() not in lower_m] + [t for t in want_tables if t.lower() not in lower_t]
    if unknown:
        raise SystemExit("Not in the master model: " + ", ".join(unknown) + ". Run the catalog command to see exact names.")
    chosen_m = [lower_m[m.lower()] for m in want_measures]
    chosen_t = [lower_t[t.lower()] for t in want_tables]
    keep_m: dict[str, str] = {m: "chosen" for m in chosen_m}
    keep_t: dict[str, str] = {t: "chosen" for t in chosen_t}

    queue = deque(chosen_m)
    while queue:
        name = queue.popleft()
        m = measures[name]
        keep_t.setdefault(m["table"], f"holds the measure {name}")
        for ref in MEASURE_REF.findall(m["expression"]):
            if ref in measures and ref not in keep_m:
                keep_m[ref] = f"used by {name}"
                queue.append(ref)
        for a, b in TABLE_REF.findall(m["expression"]):
            t = (a or b).replace("''", "'")
            if t in tables:
                keep_t.setdefault(t, f"read by {name}")
        if TIME_INTEL.search(m["expression"]):
            for t in model["tables"]:
                if t["data_category"] == "Time":
                    keep_t.setdefault(t["name"], f"date table: {name} uses time intelligence")

    # Who filters whom: the "to" (one) side filters the "from" (many) side; both ways when marked.
    filters: dict[str, set[str]] = {n: set() for n in tables}
    neighbours: dict[str, set[str]] = {n: set() for n in tables}
    for r in model["relationships"]:
        if r["from_table"] in tables and r["to_table"] in tables:
            filters[r["to_table"]].add(r["from_table"])
            if r["both_directions"]:
                filters[r["from_table"]].add(r["to_table"])
            neighbours[r["from_table"]].add(r["to_table"]); neighbours[r["to_table"]].add(r["from_table"])

    def path(start: str, goals: set[str], graph: dict[str, set[str]]) -> list[str] | None:
        prev, queue2 = {start: None}, deque([start])
        while queue2:
            cur = queue2.popleft()
            if cur in goals and cur != start:
                out = []
                while cur is not None:
                    out.append(cur); cur = prev[cur]
                return out[::-1]
            for nxt in sorted(graph[cur]):
                if nxt not in prev:
                    prev[nxt] = cur; queue2.append(nxt)
        return None

    # Security: whatever a role's filter reaches in the master, it must still reach in the mini.
    def reach(start: str, allowed: set[str] | None) -> set[str]:
        seen, queue3 = {start}, deque([start])
        while queue3:
            for nxt in filters[queue3.popleft()]:
                if nxt not in seen and (allowed is None or nxt in allowed):
                    seen.add(nxt); queue3.append(nxt)
        return seen

    security, dropped_roles = [], []
    for role in model["roles"]:
        carried = False
        for t in role["table_filters"]:
            if t not in tables:
                continue
            master_reach = reach(t, None)
            while True:
                exposed = sorted(x for x in keep_t if x in master_reach and (t not in keep_t or x not in reach(t, set(keep_t))))
                if not exposed:
                    break
                p = path(t, {exposed[0]}, filters)
                for step in p[:-1]:
                    keep_t.setdefault(step, f"security: keeps the {role['name']} filter on {t} reaching {exposed[0]}")
            carried = carried or t in keep_t
        if carried or not role["table_filters"]:
            security.append(role["name"])
        else:
            dropped_roles.append(role["name"])

    # Connect the pieces: add a table that sits between two included tables.
    warnings = []
    for t in list(keep_t):
        others = set(keep_t) - {t}
        if others and not (neighbours[t] & others):
            p = path(t, others, neighbours)
            if p and len(p) > 2:
                for step in p[1:-1]:
                    keep_t.setdefault(step, f"connects {t} to {p[-1]}")
            elif not p:
                warnings.append(f"{t} has no relationship to anything else in the basket; it will sit disconnected.")

    kinds = classify_tables(model)
    left_out = sorted(n for n in tables if n not in keep_t and neighbours[n] & {k for k in keep_t if kinds.get(k) == "fact"})
    if left_out:
        warnings.append("Related to an included fact but left out: " + ", ".join(left_out) + ". Measures cannot be sliced by these in the mini model.")
    if len(keep_t) > 0.6 * len(tables) and len(tables) > 4:
        warnings.append(f"The basket pulls in {len(keep_t)} of {len(tables)} tables. That is most of the master; this may not be a mini model.")
    order = [t["name"] for t in model["tables"]]
    return {"master": model["name"], "chosen_measures": chosen_m, "chosen_tables": chosen_t,
            "measures": {k: keep_m[k] for k in measures if k in keep_m}, "tables": {k: keep_t[k] for k in order if k in keep_t},
            "relationships": [r for r in model["relationships"] if r["from_table"] in keep_t and r["to_table"] in keep_t],
            "roles": security, "roles_not_needed": dropped_roles, "warnings": warnings}


def receipt_text(c: dict, model: dict) -> str:
    out = [f"# Receipt: mini model from {c['master']}", "",
           f"Master: {len(model['tables'])} tables, {sum(len(t['measures']) for t in model['tables'])} measures. "
           f"Mini: {len(c['tables'])} tables, {len(c['measures'])} measures, {len(c['relationships'])} relationships.", "", "## Measures", ""]
    out += [f"- {m}: {why}" for m, why in c["measures"].items()]
    out += ["", "## Tables", ""] + [f"- {t}: {why}" for t, why in c["tables"].items()]
    out += ["", "## Security carried", ""]
    for role in model["roles"]:
        if role["name"] in c["roles"]:
            flt = ", ".join(f"{t}: {e}" for t, e in role["table_filters"].items() if t in c["tables"]) or "no row filter"
            out.append(f"- {role['name']} ({flt})")
    if not c["roles"]:
        out.append("- The master has no security roles.")
    for r in c["roles_not_needed"]:
        out.append(f"- Not carried: {r} (it filters only tables that do not reach anything in the mini model)")
    out += ["", "## Warnings", ""] + ([f"- {w}" for w in c["warnings"]] or ["- None"])
    out += ["", "## Verification", "", "Not run by this script. Run each query in verify.dax against the master and the mini model and record: match, differs by, or not tested.", ""]
    return "\n".join(out)


def strip_children(table: dict, drop_measures: set[str], note: str) -> str:
    lines = list(table["lines"])
    cut: set[int] = set()
    inserts: dict[int, str] = {table["decl"]: f"\tannotation MiniModelSource = {note}"}
    for m in table["measures"]:
        if m["name"] in drop_measures:
            cut.update(range(m["start"], m["end"]))
        else:
            last = max(i for i in range(m["start"], m["end"]) if lines[i].strip())
            inserts[last] = f"\t\tannotation MiniModelSource = {note}[{m['name']}]"
    out = []
    for i in range(table["start"], table["end"]):
        if i in cut:
            continue
        out.append(lines[i])
        if i in inserts:
            out.append(inserts[i])
    return "\n".join(out).rstrip("\n") + "\n"


def build(model: dict, c: dict, out_dir: Path, name: str) -> list[str]:
    src = Path(model["folder"])
    dst = out_dir / f"{name}.SemanticModel" / "definition"
    if dst.exists() and any(dst.rglob("*.tmdl")):
        raise SystemExit(f"{dst} already holds a model. Choose another --out or --name; this script does not overwrite.")
    written = []

    def put(rel: str, text: str) -> None:
        p = dst / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(text, encoding="utf-8", newline="\n")
        written.append(rel)

    keep_t, keep_m, keep_roles = set(c["tables"]), set(c["measures"]), set(c["roles"])
    for f in sorted(src.glob("*.tmdl")):
        text = f.read_text(encoding="utf-8-sig")
        if f.name == "relationships.tmdl":
            continue
        if f.name == "database.tmdl":
            text = re.sub(r"^database\s+.*$", f"database {quote(name)}", text, count=1, flags=re.M)
        if f.name == "model.tmdl":
            kept = []
            for line in text.splitlines():
                if re.match(r"^model\b", line):
                    kept += [line, f"\tannotation MiniModelSource = {c['master']}"]
                    continue
                m = re.match(r"^ref\s+(table|role)\s+(.+)$", line.strip())
                if m:
                    ref = m.group(2).strip()
                    ref = ref[1:-1].replace("''", "'") if ref.startswith("'") else ref
                    if (m.group(1) == "table" and ref not in keep_t) or (m.group(1) == "role" and ref not in keep_roles):
                        continue
                kept.append(line)
            text = "\n".join(kept).rstrip("\n") + "\n"
        put(f.name, text)
    for t in model["tables"]:
        if t["name"] in keep_t:
            drop = {m["name"] for m in t["measures"]} - keep_m
            put(str(Path(t["file"]).relative_to(src)), strip_children(t, drop, c["master"]))
    if c["relationships"]:
        blocks = ["\n".join(r["lines"][r["start"]:r["end"]]).rstrip("\n") for r in c["relationships"]]
        put("relationships.tmdl", "\n\n".join(blocks) + "\n")
    for role in model["roles"]:
        if role["name"] not in keep_roles:
            continue
        lines, cut = role["lines"], set()
        for child in role["children"]:
            if child["kind"] == "tablePermission" and child["name"] not in keep_t:
                cut.update(range(child["start"], child["end"]))
        put(str(Path(role["file"]).relative_to(src)), "\n".join(l for i, l in enumerate(lines) if i not in cut).rstrip("\n") + "\n")

    basket = {"master": c["master"], "master_path": str(src), "mini_name": name, "measures": c["chosen_measures"], "tables": c["chosen_tables"]}
    (out_dir / "basket.json").write_text(json.dumps(basket, indent=2) + "\n", encoding="utf-8")
    (out_dir / "receipt.md").write_text(receipt_text(c, model), encoding="utf-8")
    kinds = classify_tables(model)
    slicer = next(((t["name"], col["name"]) for t in model["tables"] if t["name"] in keep_t and kinds[t["name"]] == "dimension"
                   for col in t["columns"] if not col["hidden"] and not col["key"]), None)
    row = ", ".join(f'"{m}", [{m}]' for m in c["chosen_measures"])
    dax = ["// Run each query against the master and against the mini model. The results must match.", "", "// 1. Totals", f"EVALUATE ROW({row})", ""]
    if slicer:
        dax += [f"// 2. Sliced by {slicer[0]}[{slicer[1]}]", f"EVALUATE SUMMARIZECOLUMNS({quote(slicer[0])}[{slicer[1]}], {row})", ""]
    (out_dir / "verify.dax").write_text("\n".join(dax), encoding="utf-8")
    return written


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = parser.add_subparsers(dest="cmd", required=True)
    cat = sub.add_parser("catalog"); cat.add_argument("model", type=Path); cat.add_argument("--search", default="")
    for cmd in ("receipt", "build"):
        p = sub.add_parser(cmd); p.add_argument("model", type=Path)
        p.add_argument("--measures", nargs="*", default=[]); p.add_argument("--tables", nargs="*", default=[]); p.add_argument("--basket", type=Path)
        if cmd == "build":
            p.add_argument("--out", type=Path, required=True); p.add_argument("--name")
    args = parser.parse_args()
    model = load_model(args.model)

    if args.cmd == "catalog":
        kinds, s = classify_tables(model), args.search.lower()
        by: dict[str, list] = {}
        for t in model["tables"]:
            for m in t["measures"]:
                if not s or s in m["name"].lower() or s in m["description"].lower():
                    by.setdefault(m["folder"] or "(no folder)", []).append(m)
        print(f"{model['name']}: measures")
        for folder in sorted(by):
            print(f"  {folder}")
            for m in by[folder]:
                print(f"    {m['name']}" + (f" - {m['description']}" if m["description"] else " - (no description)"))
        print("Tables")
        for t in model["tables"]:
            if not s or s in t["name"].lower():
                print(f"  {t['name']} ({kinds[t['name']]})" + (f" - {t['description']}" if t["description"] else ""))
        if model["roles"]:
            print("Security roles: " + "; ".join(f"{r['name']} filters {', '.join(r['table_filters']) or 'nothing'}" for r in model["roles"]))
        return 0

    measures, tables, name = args.measures, args.tables, getattr(args, "name", None)
    if args.basket:
        b = json.loads(args.basket.read_text(encoding="utf-8"))
        measures, tables, name = measures or b["measures"], tables or b["tables"], name or b.get("mini_name")
    if not measures and not tables:
        raise SystemExit("The basket is empty: give --measures and/or --tables, or --basket.")
    c = closure(model, measures, tables)
    if args.cmd == "receipt":
        print(receipt_text(c, model))
        return 0
    name = name or f"{model['name']} Mini"
    written = build(model, c, args.out, name)
    mini = load_model(args.out / f"{name}.SemanticModel")
    got_m = {m["name"] for t in mini["tables"] for m in t["measures"]}
    problems = []
    if got_m != set(c["measures"]):
        problems.append(f"measures differ: expected {sorted(c['measures'])}, wrote {sorted(got_m)}")
    if {t["name"] for t in mini["tables"]} != set(c["tables"]):
        problems.append("tables differ from the receipt")
    if {r["name"] for r in mini["roles"]} != set(c["roles"]):
        problems.append("security roles differ from the receipt")
    master_expr = {m["name"]: m["expression"] for t in model["tables"] for m in t["measures"]}
    changed = [m["name"] for t in mini["tables"] for m in t["measures"] if m["expression"] != master_expr[m["name"]]]
    if changed:
        problems.append("measure text changed in the copy: " + ", ".join(changed))
    print(receipt_text(c, model))
    print(f"Wrote {len(written)} model files under {args.out / (name + '.SemanticModel')}, plus basket.json, receipt.md and verify.dax in {args.out}")
    if problems:
        print("PROBLEMS: " + "; ".join(problems))
        return 1
    print("Self-check passed: the mini model reads back with the same measures (text identical to the master), tables and security roles as the receipt.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
