#!/usr/bin/env python3
"""Recommend liquid clustering columns for a Delta table from how the table is really queried.

    python cluster_advice.py --stats table_stats.json --queries query_log.json
                             [--min-gb 1] [--min-share 0.35] [--max-columns 4] [--json]

table_stats.json   {"table", "size_gb", "rows", "spark_runtime", "partitioned_by": [], "clustered_by": [],
                    "columns": {"<name>": {"type", "distinct", "avg_length"}}}
query_log.json     {"queries": [{"id", "runs_per_day", "filters": [columns], "joins": [columns]}]}

Build both files from evidence: table details and column statistics for the first, query history
(notebooks, pipelines, the SQL endpoint, the semantic model) for the second. Do not fill them in
from column names.

It ranks columns by the share of runs that filter or join on them, sets aside columns that would not
help (rarely filtered, very few distinct values, long text), recommends up to four, and names the
queries to time before and after, including one that should not change. It refuses to recommend
clustering for a table too small to benefit.

It reads the two files and prints a recommendation. It runs nothing against the table.
The thresholds are starting points you can change with the options. Standard library only.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path


def analyse(stats: dict, log: dict, min_gb: float, min_share: float, max_cols: int) -> dict:
    queries = log.get("queries", [])
    total = sum(q.get("runs_per_day", 1) for q in queries) or 1
    cols = stats.get("columns", {})
    use: dict[str, float] = {}
    for q in queries:
        for c in set(q.get("filters", [])) | set(q.get("joins", [])):
            use[c] = use.get(c, 0) + q.get("runs_per_day", 1)
    ranked = sorted(use.items(), key=lambda kv: (-kv[1], -(cols.get(kv[0], {}).get("distinct") or 0)))
    chosen, set_aside = [], []
    for c, runs in ranked:
        share, meta = runs / total, cols.get(c, {})
        distinct, length = meta.get("distinct"), meta.get("avg_length") or 0
        if length > 100:
            set_aside.append((c, share, f"long text (about {length} characters on average); statistics on it are costly and rarely selective"))
        elif distinct is not None and distinct < 20:
            set_aside.append((c, share, f"only {distinct} distinct values, so there is little to skip"))
        elif share < min_share:
            set_aside.append((c, share, f"below the {min_share:.0%} line; adding it would weaken the columns that matter"))
        elif len(chosen) >= max_cols:
            set_aside.append((c, share, f"would be column {len(chosen) + 1}; {max_cols} is the most this script will recommend"))
        else:
            chosen.append((c, share, distinct))
        if c not in cols:
            set_aside.append((c, share, "queried but missing from the column statistics; get its distinct count before deciding"))
    unfiltered = sum(q.get("runs_per_day", 1) for q in queries if not q.get("filters") and not q.get("joins")) / total
    size = stats.get("size_gb")
    reasons_not = []
    if size is not None and size < min_gb:
        reasons_not.append(f"the table is {size:g} GB ({stats.get('rows', '?')} rows, {stats.get('files', '?')} files); below about {min_gb:g} GB a query reads the whole table quickly whatever the layout")
    if not queries:
        reasons_not.append("there is no query history to base a choice on")
    elif not chosen:
        reasons_not.append("no column is filtered or joined on consistently")
    if unfiltered > 0.6:
        reasons_not.append(f"{unfiltered:.0%} of runs read the table with no filter at all")
    names = [c for c, _, _ in chosen]
    hits = sorted((q for q in queries if set(names) & (set(q.get("filters", [])) | set(q.get("joins", [])))), key=lambda q: -q.get("runs_per_day", 1))[:3]
    control = next((q for q in sorted(queries, key=lambda q: -q.get("runs_per_day", 1)) if not set(names) & (set(q.get("filters", [])) | set(q.get("joins", [])))), None)
    runtime = str(stats.get("spark_runtime") or "")
    notes = []
    if stats.get("partitioned_by"):
        notes.append(f"The table is partitioned by {', '.join(stats['partitioned_by'])}. Clustering replaces partitioning; do not combine them. Moving to clustering means rewriting the table. Check the documentation for the supported route.")
    if stats.get("clustered_by") and stats["clustered_by"] != names:
        notes.append(f"The table is already clustered by {', '.join(stats['clustered_by'])}. Changing the columns leaves existing files in the old layout until they are reclustered.")
    try:
        old_runtime = float(runtime) < 2.0
    except ValueError:
        old_runtime = None
    if old_runtime is None:
        notes.append("The Spark runtime is not stated. Find it before applying anything: what OPTIMIZE costs on a clustered table differs sharply between runtime versions.")
    elif old_runtime:
        notes.append(f"Runtime {runtime}: confirm in the liquid clustering documentation how OPTIMIZE behaves on this runtime before scheduling it. Earlier runtimes are documented as rewriting far more data on every run than later ones, and may lack the full-recluster option.")
    return {"table": stats.get("table", "?"), "size_gb": size, "rows": stats.get("rows"), "runs_per_day": total, "recommend": not reasons_not and bool(chosen),
            "reasons_not": reasons_not, "columns": [{"name": c, "share": round(s, 3), "distinct": d} for c, s, d in chosen],
            "set_aside": [{"name": c, "share": round(s, 3), "why": w} for c, s, w in set_aside], "unfiltered_share": round(unfiltered, 3),
            "measure": [q["id"] for q in hits], "control": control["id"] if control else None, "notes": notes}


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--stats", type=Path, required=True)
    parser.add_argument("--queries", type=Path, required=True)
    parser.add_argument("--min-gb", type=float, default=1.0)
    parser.add_argument("--min-share", type=float, default=0.35)
    parser.add_argument("--max-columns", type=int, default=4)
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args()
    if args.max_columns > 4:
        raise SystemExit("More than four clustering columns is not recommended: each added column weakens the others. Check the documented limit, and prefer one or two.")
    r = analyse(json.loads(args.stats.read_text(encoding="utf-8")), json.loads(args.queries.read_text(encoding="utf-8")), args.min_gb, args.min_share, args.max_columns)
    if args.json:
        print(json.dumps(r, indent=2)); return 0
    print(f"Table: {r['table']} ({r['size_gb']} GB, {r['rows']} rows)      Query history: {r['runs_per_day']} runs a day")
    if r["columns"]:
        print("Query pattern: " + "; ".join(f"{c['share']:.0%} of runs filter or join on {c['name']} ({c['distinct']} distinct values)" for c in r["columns"]))
    if r["unfiltered_share"]:
        print(f"               {r['unfiltered_share']:.0%} of runs read the table with no filter")
    if r["recommend"]:
        cols = ", ".join(c["name"] for c in r["columns"])
        print(f"Recommendation: cluster by ({cols})")
    else:
        print("Recommendation: do not cluster this table")
        for why in r["reasons_not"]:
            print(f"  because {why}")
    for s in r["set_aside"]:
        print(f"Why not {s['name']}: {s['why']} (in {s['share']:.0%} of runs)")
    for n in r["notes"]:
        print(f"Note: {n}")
    if r["recommend"]:
        print("Apply (confirm the syntax for your runtime in the current documentation first):")
        print(f"  ALTER TABLE {r['table']} CLUSTER BY ({cols});     -- metadata only; existing data is not rearranged yet")
        print(f"  OPTIMIZE {r['table']};                            -- this is what clusters the data; a full recluster is needed after changing keys on existing data")
        print("  Then run OPTIMIZE on a schedule that suits the runtime, or new data arrives unclustered and the benefit decays.")
        print("Measure before and after (duration and files or bytes scanned), same queries, same filters:")
        for q in r["measure"]:
            print(f"  {q}   (filters on a clustering column: expect far less data scanned)")
        if r["control"]:
            print(f"  {r['control']}   (does not filter on them: expect no change; if it gets slower, say so)")
        print("Not measured yet: this is a recommendation from the query pattern, not a result.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
