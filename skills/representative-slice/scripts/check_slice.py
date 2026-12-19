#!/usr/bin/env python3
"""Check a test data slice: are references closed, and did any real sensitive value leave production?

    python check_slice.py SLICE_DIR \
        --fk fact_orders.customer_id=dim_customer.customer_id \
        --fk fact_returns.order_id=fact_orders.order_id \
        [--prod PROD_DIR --masked dim_customer.email --masked dim_customer.name] \
        [--proportion fact_orders.status] [--json]

Tables are CSV or Parquet files named <table>.csv / <table>.parquet in each folder.

Checks:
  orphans      for each --fk child.col=parent.col, child values with no parent row (must be zero)
  masking      for each --masked table.col, how many slice values also appear in the same
               column of production (must be zero), and whether masked emails still look like emails
  consistency  a masked value that appears in a child table still joins (covered by the orphan check)
  proportion   for each --proportion table.col, the share of each category in the slice against
               production, so skew is visible (information, not pass or fail)
  size         row counts, slice against production

It reads both folders and writes nothing. Exit code 0 when there are no orphans
and no leaked values, 1 otherwise. Needs pandas.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

try:
    import pandas as pd
except ImportError:  # pragma: no cover
    print("This script needs pandas: pip install pandas")
    sys.exit(2)

EMAIL = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


def table(folder: Path, name: str):
    for ext in (".csv", ".parquet", ".pq"):
        p = folder / f"{name}{ext}"
        if p.is_file():
            return pd.read_csv(p, dtype=str, keep_default_na=False) if ext == ".csv" else pd.read_parquet(p).astype(str)
    return None


def split(ref: str) -> tuple[str, str]:
    t, c = ref.rsplit(".", 1)
    return t, c


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("slice", type=Path)
    parser.add_argument("--fk", action="append", default=[], help="child.col=parent.col")
    parser.add_argument("--prod", type=Path)
    parser.add_argument("--masked", action="append", default=[], help="table.col that must hold no real value")
    parser.add_argument("--proportion", action="append", default=[], help="table.col to compare category shares")
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args()

    report = {"orphans": [], "masking": [], "proportion": [], "size": [], "problems": []}
    bad = False

    for fk in args.fk:
        child_ref, parent_ref = fk.split("=")
        (ct, cc), (pt, pc) = split(child_ref), split(parent_ref)
        child, parent = table(args.slice, ct), table(args.slice, pt)
        if child is None or parent is None or cc not in child or pc not in parent:
            report["problems"].append(f"{fk}: table or column not found in the slice"); bad = True
            continue
        values = child[cc][child[cc] != ""]
        orphans = values[~values.isin(set(parent[pc]))]
        report["orphans"].append({"fk": fk, "orphan_rows": int(len(orphans)), "sample": sorted(set(orphans))[:5]})
        bad = bad or len(orphans) > 0

    for ref in args.masked:
        t, c = split(ref)
        s = table(args.slice, t)
        if s is None or c not in s:
            report["problems"].append(f"{ref}: not found in the slice"); bad = True
            continue
        entry = {"column": ref, "slice_values": int(s[c].nunique())}
        if args.prod:
            p = table(args.prod, t)
            if p is not None and c in p:
                leaked = set(s[c]) & set(p[c]) - {""}
                entry["real_values_present"] = len(leaked)
                bad = bad or bool(leaked)
        if "email" in c.lower():
            entry["not_shaped_like_an_email"] = int((~s[c].map(lambda v: bool(EMAIL.match(v)) or v == "")).sum())
        report["masking"].append(entry)

    if args.prod:
        for f in sorted(args.slice.glob("*.csv")) + sorted(args.slice.glob("*.parquet")):
            s, p = table(args.slice, f.stem), table(args.prod, f.stem)
            if p is not None:
                report["size"].append({"table": f.stem, "slice_rows": int(len(s)), "prod_rows": int(len(p)), "share": round(len(s) / len(p), 3) if len(p) else None})
        for ref in args.proportion:
            t, c = split(ref)
            s, p = table(args.slice, t), table(args.prod, t)
            if s is None or p is None or c not in s or c not in p:
                report["problems"].append(f"{ref}: not found for the proportion check"); continue
            sp, pp = s[c].value_counts(normalize=True), p[c].value_counts(normalize=True)
            report["proportion"].append({"column": ref, "shares": {str(k): {"prod": round(float(pp.get(k, 0)), 3), "slice": round(float(sp.get(k, 0)), 3)} for k in pp.index}})

    report["passed"] = not bad
    if args.json:
        print(json.dumps(report, indent=2)); return 0 if not bad else 1
    for o in report["orphans"]:
        print(("PASS " if o["orphan_rows"] == 0 else "FAIL ") + f"orphans {o['fk']}: {o['orphan_rows']}" + (f"  e.g. {o['sample']}" if o["orphan_rows"] else ""))
    for m in report["masking"]:
        leaked = m.get("real_values_present")
        status = "FAIL " if leaked else ("PASS " if leaked == 0 else "INFO ")
        extra = f", {m['not_shaped_like_an_email']} not shaped like an email" if "not_shaped_like_an_email" in m else ""
        print(status + f"masking {m['column']}: " + (f"{leaked} real value(s) present" if leaked is not None else "no production folder given, cannot compare") + extra)
    for s in report["size"]:
        print(f"INFO size {s['table']}: {s['slice_rows']} of {s['prod_rows']} rows ({s['share']})")
    for pr in report["proportion"]:
        print(f"INFO proportion {pr['column']}: " + ", ".join(f"{k} prod {v['prod']} / slice {v['slice']}" for k, v in pr["shares"].items()))
    for p in report["problems"]:
        print("PROBLEM " + p)
    print("Slice checks passed." if not bad else "Slice checks failed.")
    return 0 if not bad else 1


if __name__ == "__main__":
    sys.exit(main())
