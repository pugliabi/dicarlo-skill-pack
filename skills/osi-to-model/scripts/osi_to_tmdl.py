#!/usr/bin/env python3
"""Convert an Open Semantic Interchange (Apache Ossie) file into a Power BI semantic model in TMDL.

    python osi_to_tmdl.py inspect FILE.yaml
    python osi_to_tmdl.py convert FILE.yaml --out OUTDIR [--name "Sales Analytics"] [--model NAME]
                          [--storage none|directlake] [--sql-endpoint HOST --database-id ID]

inspect  states the spec version, which document shape the file uses, and the counts.
convert  writes OUTDIR/<Name>.SemanticModel/definition and OUTDIR/mapping-report.md.

What it does mechanically, and reports line by line:
  - datasets become tables; plain fields become columns; a single-column primary key becomes the key
  - relationships become single-direction relationships, the "many" side taken from the stated
    cardinality (ManyToOne when none is stated)
  - a metric that carries a DAX expression is used as written
  - a metric that carries only SQL is translated when it is a plain aggregate or a ratio of plain
    aggregates, and marked "needs review"; anything else (FILTER, CASE, windows, COUNT(*) with no
    dataset) is NOT translated and is listed with its SQL for a person to write
  - nothing is invented, and everything that could not be mapped is listed

The spec is young and has changed shape between versions. This script reads the released 0.1.x
layout (a semantic_model list) and the later root-level layout. It checks structure only: validate
the file against the published schema for its version before trusting the result.
Needs PyYAML for .yaml input (JSON input needs nothing). It reads the input and writes new files.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

DAX_DIALECTS = {"DAX", "POWERBI_DAX", "POWER_BI_DAX", "MICROSOFT_DAX", "POWERBI", "POWER_BI"}
SQL_PREFERENCE = ["OSSIE_SQL_2026", "SQL", "ANSI_SQL"]
TYPES = {"string": "string", "integer": "int64", "decimal": "decimal", "float": "double", "boolean": "boolean",
         "date": "dateTime", "datetime": "dateTime", "datetimetz": "dateTime", "time": "dateTime", "opaque": "string"}
IDENT = re.compile(r"^[A-Za-z_][\w]*$")
REF = r"(?:([A-Za-z_]\w*)\.)?([A-Za-z_]\w*)"
AGG = re.compile(rf"^\s*(SUM|AVG|MIN|MAX|COUNT)\s*\(\s*(DISTINCT\s+)?{REF}\s*\)\s*$", re.I)
COUNT_STAR = re.compile(r"^\s*COUNT\s*\(\s*\*\s*\)\s*$", re.I)
HARD = re.compile(r"\bFILTER\s*\(|\bCASE\b|\bOVER\s*\(|\bSELECT\b|\bWHERE\b|\bJOIN\b|\bHAVING\b", re.I)


def load(path: Path) -> dict:
    text = path.read_text(encoding="utf-8-sig")
    if path.suffix.lower() == ".json":
        return json.loads(text)
    try:
        import yaml
    except ImportError:
        raise SystemExit("Reading YAML needs PyYAML (pip install pyyaml). Or convert the file to JSON and pass that.")
    return yaml.safe_load(text)


def title(name: str) -> str:
    return " ".join(w if w.isupper() else w.capitalize() for w in re.split(r"[_\s]+", name.strip()) if w)


def q(name: str) -> str:
    return name if re.fullmatch(r"[A-Za-z_]\w*", name) else "'" + name.replace("'", "''") + "'"


def expressions(node) -> dict[str, str]:
    out: dict[str, str] = {}
    if isinstance(node, str):
        return {"SQL": node}
    if not isinstance(node, dict):
        return out
    if isinstance(node.get("sql"), str):
        out["SQL"] = node["sql"]
    for key in ("dialects", "nonportable_dialects"):
        for d in node.get(key) or []:
            if isinstance(d, dict) and d.get("expression") is not None:
                out[str(d.get("dialect", "UNKNOWN")).upper()] = str(d["expression"])
    return out


def context(node) -> tuple[str, list[str]]:
    ai = node.get("ai_context")
    if isinstance(ai, str):
        return ai, []
    if isinstance(ai, dict):
        return str(ai.get("instructions") or ""), [str(s) for s in ai.get("synonyms") or []]
    return "", []


def normalise(doc: dict, pick: str | None) -> dict:
    version = str(doc.get("version", "not stated"))
    if isinstance(doc.get("semantic_model"), list):
        models = doc["semantic_model"]
        shape = "0.1.x layout (semantic_model list)"
        if pick:
            models = [m for m in models if m.get("name") == pick]
        if len(models) != 1:
            raise SystemExit(f"The file holds {len(doc['semantic_model'])} models ({', '.join(str(m.get('name')) for m in doc['semantic_model'])}). Choose one with --model.")
        model = models[0]
    elif "datasets" in doc:
        model, shape = doc, "root-level layout (0.2 and later drafts)"
    else:
        raise SystemExit("Not an OSI / Ossie document: no semantic_model list and no datasets at the root.")
    problems = []
    if not model.get("name"):
        problems.append("the model has no name")
    for ds in model.get("datasets") or []:
        if not ds.get("name") or not ds.get("source"):
            problems.append(f"dataset {ds.get('name', '?')!r} is missing a name or a source")
        for f in ds.get("fields") or []:
            if not f.get("name") or not expressions(f.get("expression")):
                problems.append(f"field {ds.get('name')}.{f.get('name', '?')} is missing a name or an expression")
    for r in model.get("relationships") or []:
        if not all(r.get(k) for k in ("name", "from", "to", "from_columns", "to_columns")):
            problems.append(f"relationship {r.get('name', '?')!r} is missing a required key")
    if not model.get("datasets"):
        problems.append("the model has no datasets")
    extensions = (model.get("custom_extensions") or []) + (model.get("nonportable_extensions") or [])
    return {"version": version, "shape": shape, "model": model, "problems": problems, "extensions": extensions}


def guess_type(field: dict) -> tuple[str, bool]:
    dt = str(field.get("datatype") or "").lower()
    if dt in TYPES:
        return TYPES[dt], False
    name = field["name"].lower()
    if (field.get("dimension") or {}).get("is_time") or name.endswith(("_date", "_at", "_month", "_day")) or name == "date":
        return "dateTime", True
    if name.endswith(("_id", "_key")) or name in ("quantity", "qty", "count", "units"):
        return "int64", True
    if any(k in name for k in ("amount", "price", "cost", "revenue", "value", "total", "rate")):
        return "decimal", True
    return "string", True


def translate_sql(sql: str, tables: dict, columns: dict, scope: str | None) -> tuple[str | None, str]:
    """Return (dax, note). dax is None when the expression is not a plain aggregate or a ratio of two."""
    if HARD.search(sql):
        return None, "uses FILTER, CASE, a window or a subquery: DAX expresses these through filter context, so a person must write it"

    def one(part: str) -> tuple[str | None, str]:
        part = part.strip()
        while part.startswith("(") and part.endswith(")"):
            part = part[1:-1].strip()
        if COUNT_STAR.match(part):
            if not scope:
                return None, "COUNT(*) does not say which dataset to count"
            return f"COUNTROWS({q(tables[scope])})", ""
        m = AGG.match(part)
        if not m:
            return None, "not a plain aggregate"
        func, distinct, ds, col = m.group(1).upper(), bool(m.group(2)), m.group(3) or scope, m.group(4)
        if not ds or ds not in tables:
            return None, f"cannot tell which dataset {col} belongs to"
        if (ds, col) not in columns:
            return None, f"{ds}.{col} is not a plain column in the model"
        ref = f"{q(tables[ds])}[{columns[(ds, col)]}]"
        if func == "COUNT":
            return (f"DISTINCTCOUNT({ref})" if distinct else f"COUNT({ref})"), ""
        if distinct:
            return None, f"{func}(DISTINCT ...) has no direct equivalent"
        return {"SUM": "SUM", "AVG": "AVERAGE", "MIN": "MIN", "MAX": "MAX"}[func] + f"({ref})", ""

    depth, split = 0, None
    for i, ch in enumerate(sql):
        depth += ch == "("; depth -= ch == ")"
        if ch == "/" and depth == 0:
            if split is not None:
                return None, "more than one division: translate by hand"
            split = i
    if split is None:
        return one(sql)
    a, note_a = one(sql[:split]); b, note_b = one(sql[split + 1:])
    if a and b:
        return f"DIVIDE({a}, {b})", ""
    return None, note_a or note_b


def convert(info: dict, args) -> int:
    model = info["model"]
    name = args.name or title(model["name"])
    out = Path(args.out)
    dst = out / f"{name}.SemanticModel" / "definition"
    if dst.exists() and any(dst.rglob("*.tmdl")):
        raise SystemExit(f"{dst} already holds a model. Choose another --out; this script does not overwrite.")
    clean, review, unmapped, added, renamed, measures_log = [], [], [], [], [], []
    tables = {ds["name"]: title(ds["name"]) for ds in model.get("datasets") or []}
    columns: dict[tuple[str, str], str] = {}
    files: dict[str, str] = {}
    table_measures: dict[str, list[str]] = {t: [] for t in tables}

    table_cols: dict[str, list[str]] = {}
    guessed_types: list[str] = []
    for ds in model.get("datasets") or []:
        pk = ds.get("primary_key") or []
        if len(pk) > 1:
            review.append(f"Dataset {ds['name']}: composite primary key ({', '.join(pk)}). Power BI relationships use one column; no key was marked.")
        lines = []
        for f in ds.get("fields") or []:
            ex = expressions(f.get("expression"))
            plain = next((e.strip() for e in ex.values() if IDENT.match(e.strip())), None)
            if not plain:
                unmapped.append(f"Field {ds['name']}.{f['name']}: computed in the source ({next(iter(ex.values()), '')}). Add it to the source table or as a calculated column, then re-run.")
                continue
            display = f.get("label") or title(f["name"])
            columns[(ds["name"], f["name"])] = display
            ctype, guessed = guess_type(f)
            if guessed:
                guessed_types.append(f"{tables[ds['name']]}[{display}] {ctype}")
            if str(f.get("datatype", "")).lower() == "opaque":
                review.append(f"Column {tables[ds['name']]}[{display}]: Opaque type, written as text.")
            instructions, synonyms = context(f)
            desc = " ".join(x for x in (f.get("description"), instructions) if x)
            if desc:
                lines.append(f"\t/// {desc}")
            lines += [f"\tcolumn {q(display)}", f"\t\tdataType: {ctype}"]
            is_key = pk == [f["name"]]
            if is_key:
                lines.append("\t\tisKey")
            if is_key or f["name"].lower().endswith(("_id", "_key")):
                lines += ["\t\tisHidden", "\t\tsummarizeBy: none"]
            lines += [f"\t\tsourceColumn: {plain}", f"\t\tannotation OssieName = {ds['name']}.{f['name']}"]
            if synonyms:
                lines.append(f"\t\tannotation OssieSynonyms = {', '.join(synonyms)}")
            lines.append("")
            if display != f["name"]:
                renamed.append(f"{ds['name']}.{f['name']} -> {tables[ds['name']]}[{display}]")
        table_cols[ds["name"]] = lines
        clean.append(f"Dataset {ds['name']} -> table {tables[ds['name']]} ({sum(1 for l in lines if l.startswith(chr(9) + 'column '))} columns)")

    if guessed_types:
        review.append(f"{len(guessed_types)} columns have no data type in the file, so each type was guessed from the column's name: " + "; ".join(guessed_types) + ". Check them against the source.")

    rel_blocks = []
    for i, r in enumerate(model.get("relationships") or [], start=1):
        fc, tc = r["from_columns"], r["to_columns"]
        if len(fc) != 1 or len(tc) != 1:
            unmapped.append(f"Relationship {r['name']}: joins on {len(fc)} columns. Power BI relationships use one; add a combined key and relate on that.")
            continue
        a, b = (r["from"], fc[0]), (r["to"], tc[0])
        card = str(r.get("cardinality") or "ManyToOne")
        if card == "OneToMany":
            a, b = b, a
        if a not in columns or b not in columns:
            unmapped.append(f"Relationship {r['name']}: {a[0]}.{a[1]} or {b[0]}.{b[1]} is not a plain column in the model.")
            continue
        block = [f"relationship 0551e000-0000-4000-8000-{i:012d}"]
        if card == "OneToOne":
            block += ["\tfromCardinality: one"]
            review.append(f"Relationship {r['name']}: one-to-one. Written single direction; decide which side should filter.")
        elif card not in ("ManyToOne", "OneToMany"):
            review.append(f"Relationship {r['name']}: cardinality {card!r} is not one this converter knows; written as many-to-one.")
        block += [f"\tfromColumn: {q(tables[a[0]])}.{q(columns[a])}", f"\ttoColumn: {q(tables[b[0]])}.{q(columns[b])}", f"\tannotation OssieName = {r['name']}", ""]
        rel_blocks.append("\n".join(block))
        clean.append(f"Relationship {r['name']} -> {tables[a[0]]}[{columns[a]}] many to one {tables[b[0]]}[{columns[b]}], single direction")

    all_metrics = [(None, m) for m in model.get("metrics") or []] + [(ds["name"], m) for ds in model.get("datasets") or [] for m in ds.get("metrics") or []]
    for scope, m in all_metrics:
        ex = expressions(m.get("expression"))
        display = title(m["name"])
        dax_key = next((k for k in ex if k in DAX_DIALECTS), None)
        instructions, synonyms = context(m)
        desc = " ".join(x for x in (m.get("description"), instructions) if x)
        if dax_key:
            dax, status, src = ex[dax_key], "translated cleanly (DAX supplied in the file)", None
        else:
            key = next((k for k in SQL_PREFERENCE if k in ex), next(iter(ex), None))
            sql = ex.get(key, "") if key else ""
            dax, note = translate_sql(sql, tables, columns, scope) if sql else (None, "no expression")
            src = f"{key}: {sql}"
            if dax is None:
                unmapped.append(f"Metric {m['name']}: not translated ({note}). Source {src}")
                measures_log.append((display, "not created", "not tested"))
                continue
            status = f"NEEDS REVIEW: translated from SQL ({key})"
            review.append(f"Measure {display}: translated from SQL. DAX evaluates in filter context, so check it against the reference SQL with slicers applied. Source {src}")
        used = re.findall(r"(?:'((?:[^']|'')+)'|\b([A-Za-z_]\w*))\[", dax)
        home_display = next((a or b for a, b in used if (a or b) in tables.values()), None) or (tables[scope] if scope else next(iter(tables.values())))
        home = next(k for k, v in tables.items() if v == home_display)
        block = [f"\t/// {desc}"] if desc else []
        if src:
            block.append(f"\t/// {status}.")
        block += [f"\tmeasure {q(display)} = {dax}", f"\t\tannotation OssieName = {m['name']}"]
        if src:
            block += ["\t\tannotation OssieNeedsReview = translated from SQL", f"\t\tannotation OssieSourceExpression = {src}"]
        if synonyms:
            block.append(f"\t\tannotation OssieSynonyms = {', '.join(synonyms)}")
        table_measures[home].append("\n".join(block) + "\n")
        measures_log.append((display, status, "not tested"))
        if not src:
            clean.append(f"Metric {m['name']} -> measure {display} (DAX from the file)")

    storage_note = "Storage: not written. The file says what the data means, not where it can be reached from Power BI. Say where each source lives, then add partitions."
    for ds in model.get("datasets") or []:
        t = tables[ds["name"]]
        head = [f"/// {ds['description']}"] if ds.get("description") else []
        head += [f"table {q(t)}", f"\tannotation OssieName = {ds['name']}", f"\tannotation OssieSource = {ds['source']}", ""]
        body = table_measures[ds["name"]] + table_cols[ds["name"]]
        if args.storage == "directlake":
            parts = str(ds["source"]).split(".")
            body += [f"\tpartition {q(t)} = entity", "\t\tmode: directLake", "\t\tsource", f"\t\t\tentityName: {parts[-1]}"]
            body += ([f"\t\t\tschemaName: {parts[-2]}"] if len(parts) > 1 else []) + ["\t\t\texpressionSource: DatabaseQuery", ""]
        files[f"tables/{t}.tmdl"] = "\n".join(head + body).rstrip("\n") + "\n"
    if args.storage == "directlake":
        files["expressions.tmdl"] = (f'expression DatabaseQuery =\n\t\tlet\n\t\t\tdatabase = Sql.Database("{args.sql_endpoint}", "{args.database_id}")\n\t\tin\n\t\t\tdatabase\n')
        storage_note = f"Storage: Direct Lake partitions written against {args.sql_endpoint} / {args.database_id}, one per dataset, named from the last part of each source. Confirm each table exists there under that name."
    files["relationships.tmdl"] = "\n".join(rel_blocks) if rel_blocks else ""
    ext = [f"\tannotation OssieExtension_{re.sub(r'[^A-Za-z0-9]', '', str(e.get('vendor_name', 'vendor')))} = {json.dumps(e.get('data'))}" for e in info["extensions"]]
    files["model.tmdl"] = "\n".join(["model Model", "\tculture: en-US", f"\tannotation OssieSpecVersion = {info['version']}", f"\tannotation OssieModelName = {model['name']}"] + ext + [""] + [f"ref table {q(t)}" for t in tables.values()]) + "\n"
    files["database.tmdl"] = f"database {q(name)}\n\tcompatibilityLevel: 1604\n"
    for e in info["extensions"]:
        clean.append(f"Extension from {e.get('vendor_name')}: kept as a model annotation, not interpreted")
    for rel, text in files.items():
        if text:
            p = dst / rel
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_text(text, encoding="utf-8", newline="\n")

    n_fields = sum(len(ds.get("fields") or []) for ds in model.get("datasets") or [])
    report = [f"# Mapping report: {model['name']} -> {name}", "",
              f"Spec version in the file: {info['version']}      Layout: {info['shape']}",
              f"Datasets: {len(tables)}      Fields: {n_fields}      Relationships: {len(model.get('relationships') or [])}      Metrics: {len(all_metrics)}", "",
              "Structure was checked by this converter only. Validate the file against the published schema for its version.", ""]
    for heading, items in (("Translated cleanly", clean), ("Needs review", review), ("Could not map (nothing was written for these)", unmapped), ("Added by converter", added), ("Renamed for readability", renamed)):
        report += [f"## {heading}", ""] + ([f"- {x}" for x in items] or ["- None"]) + [""]
    report += ["## Verification", "", "| Measure | Status | Compared with reference SQL |", "|---|---|---|"] + [f"| {a} | {b} | {c} |" for a, b, c in measures_log] + ["", storage_note, ""]
    out.mkdir(parents=True, exist_ok=True)
    (out / "mapping-report.md").write_text("\n".join(report), encoding="utf-8")
    print("\n".join(report))
    print(f"Wrote {sum(1 for t in files.values() if t)} model files under {dst} and mapping-report.md in {out}")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = parser.add_subparsers(dest="cmd", required=True)
    for cmd in ("inspect", "convert"):
        p = sub.add_parser(cmd); p.add_argument("file", type=Path); p.add_argument("--model")
        if cmd == "convert":
            p.add_argument("--out", required=True); p.add_argument("--name"); p.add_argument("--storage", choices=["none", "directlake"], default="none")
            p.add_argument("--sql-endpoint", default=""); p.add_argument("--database-id", default="")
    args = parser.parse_args()
    info = normalise(load(args.file), args.model)
    m = info["model"]
    if info["problems"]:
        print("The file has structural problems; fix these before converting:")
        for x in info["problems"]:
            print("  -", x)
        return 1
    if args.cmd == "inspect":
        metrics = len(m.get("metrics") or []) + sum(len(ds.get("metrics") or []) for ds in m["datasets"])
        print(f"Spec version in the file: {info['version']}")
        print(f"Layout: {info['shape']}")
        print(f"Model: {m['name']}   datasets: {len(m['datasets'])}   fields: {sum(len(ds.get('fields') or []) for ds in m['datasets'])}   relationships: {len(m.get('relationships') or [])}   metrics: {metrics}")
        dialects = sorted({k for ds in m["datasets"] for f in ds.get("fields") or [] for k in expressions(f.get("expression"))} | {k for x in m.get("metrics") or [] for k in expressions(x.get("expression"))})
        print(f"Expression dialects present: {', '.join(dialects)}" + ("" if set(dialects) & DAX_DIALECTS else "   (no DAX: every metric will need translating)"))
        print("Check this version against the current specification before converting; the layout has changed between versions.")
        return 0
    if args.storage == "directlake" and not (args.sql_endpoint and args.database_id):
        raise SystemExit("--storage directlake needs --sql-endpoint and --database-id. Do not guess them; ask where the data lives.")
    return convert(info, args)


if __name__ == "__main__":
    sys.exit(main())
