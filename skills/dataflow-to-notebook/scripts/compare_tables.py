#!/usr/bin/env python3
"""Compare two tables and say exactly how they differ.

    python compare_tables.py LEFT RIGHT [--key COL[,COL...]] [--tolerance 1e-9] [--json]

LEFT and RIGHT are CSV or Parquet files (LEFT is the reference, for example
the dataflow's output; RIGHT is the candidate, for example the notebook's).

Reports:
  - row counts
  - columns only on one side, and columns whose values look like a different type
  - per column: null count, distinct count, and min / max / sum where numeric or date
  - with --key: keys only on the left, only on the right, duplicated keys,
    and for keys on both sides which columns differ, with sample rows

Row order and column order are ignored. Values are compared after trimming
nothing and converting nothing except: numbers within --tolerance are equal,
and an empty CSV field equals null.

Exits 0 when the tables are identical, 1 when they differ, 2 on a usage error.
Requires pandas.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

try:
    import pandas as pd
except ImportError:  # pragma: no cover
    print("This script needs pandas: pip install pandas")
    sys.exit(2)


def load(path: Path) -> "pd.DataFrame":
    if path.suffix.lower() in (".parquet", ".pq"):
        return pd.read_parquet(path)
    # Read everything as text so nothing is silently reinterpreted.
    return pd.read_csv(path, dtype=str, keep_default_na=False, na_values=[""])


def as_number(series: "pd.Series") -> "pd.Series | None":
    converted = pd.to_numeric(series, errors="coerce")
    return converted if converted.notna().sum() == series.notna().sum() and series.notna().any() else None


def profile(series: "pd.Series") -> dict:
    out = {"nulls": int(series.isna().sum()), "distinct": int(series.nunique(dropna=True))}
    numeric = as_number(series)
    if numeric is not None:
        out.update(kind="number", min=float(numeric.min()), max=float(numeric.max()), sum=round(float(numeric.sum()), 6))
    else:
        values = series.dropna().astype(str)
        out.update(kind="text", min=values.min() if len(values) else None, max=values.max() if len(values) else None)
    return out


def values_equal(a, b, tolerance: float) -> bool:
    if pd.isna(a) and pd.isna(b):
        return True
    if pd.isna(a) or pd.isna(b):
        return False
    try:
        return abs(float(a) - float(b)) <= tolerance
    except (TypeError, ValueError):
        return str(a) == str(b)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("left", type=Path)
    parser.add_argument("right", type=Path)
    parser.add_argument("--key", help="comma-separated key column(s)")
    parser.add_argument("--tolerance", type=float, default=1e-9)
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args()

    left, right = load(args.left), load(args.right)
    report: dict = {"left": str(args.left), "right": str(args.right), "differences": []}
    diffs: list[str] = report["differences"]

    report["rows"] = {"left": len(left), "right": len(right)}
    if len(left) != len(right):
        diffs.append(f"row count: {len(left)} vs {len(right)}")

    only_left = [c for c in left.columns if c not in right.columns]
    only_right = [c for c in right.columns if c not in left.columns]
    shared = [c for c in left.columns if c in right.columns]
    report["columns"] = {"only_left": only_left, "only_right": only_right, "shared": shared}
    if only_left:
        diffs.append(f"columns only in left: {only_left}")
    if only_right:
        diffs.append(f"columns only in right: {only_right}")

    report["column_checks"] = {}
    for col in shared:
        lp, rp = profile(left[col]), profile(right[col])
        same = lp == rp or (
            lp["kind"] == rp["kind"] == "number"
            and lp["nulls"] == rp["nulls"]
            and lp["distinct"] == rp["distinct"]
            and all(abs(lp[k] - rp[k]) <= max(args.tolerance, 1e-6) for k in ("min", "max", "sum"))
        )
        report["column_checks"][col] = {"left": lp, "right": rp, "match": same}
        if not same:
            changed = [k for k in lp if lp.get(k) != rp.get(k)]
            diffs.append(f"column {col}: differs on {changed} (left {lp}, right {rp})")

    if args.key:
        keys = [k.strip() for k in args.key.split(",")]
        missing = [k for k in keys if k not in left.columns or k not in right.columns]
        if missing:
            print(f"Key column(s) not in both tables: {missing}")
            return 2
        dup_left = int(left.duplicated(keys).sum())
        dup_right = int(right.duplicated(keys).sum())
        if dup_left or dup_right:
            diffs.append(f"duplicate keys: {dup_left} in left, {dup_right} in right")
        li = left.drop_duplicates(keys).set_index(keys)
        ri = right.drop_duplicates(keys).set_index(keys)
        only_l = li.index.difference(ri.index)
        only_r = ri.index.difference(li.index)
        both = li.index.intersection(ri.index)
        changed_rows = []
        value_cols = [c for c in shared if c not in keys]
        for key in both:
            bad = [c for c in value_cols if not values_equal(li.at[key, c], ri.at[key, c], args.tolerance)]
            if bad:
                changed_rows.append(
                    {"key": key if not isinstance(key, tuple) else list(key),
                     "columns": {c: [None if pd.isna(li.at[key, c]) else str(li.at[key, c]),
                                     None if pd.isna(ri.at[key, c]) else str(ri.at[key, c])] for c in bad}}
                )
        report["keys"] = {
            "only_left": [str(k) for k in list(only_l)[:20]],
            "only_left_count": len(only_l),
            "only_right": [str(k) for k in list(only_r)[:20]],
            "only_right_count": len(only_r),
            "changed_count": len(changed_rows),
            "changed_sample": changed_rows[:20],
        }
        if len(only_l):
            diffs.append(f"{len(only_l)} key(s) only in left, e.g. {report['keys']['only_left'][:5]}")
        if len(only_r):
            diffs.append(f"{len(only_r)} key(s) only in right, e.g. {report['keys']['only_right'][:5]}")
        if changed_rows:
            diffs.append(f"{len(changed_rows)} row(s) with different values, e.g. {changed_rows[0]}")

    report["verdict"] = "identical" if not diffs else "different"
    if args.json:
        print(json.dumps(report, indent=2, default=str))
    else:
        print(f"Rows: {len(left)} (left) / {len(right)} (right)")
        for col, c in report["column_checks"].items():
            print(("  match   " if c["match"] else "  DIFFERS ") + col)
        for d in diffs:
            print("DIFFERENCE:", d)
        print("Verdict:", report["verdict"].upper())
    return 0 if not diffs else 1


if __name__ == "__main__":
    sys.exit(main())
