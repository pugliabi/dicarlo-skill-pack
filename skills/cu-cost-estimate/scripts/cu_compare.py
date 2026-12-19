#!/usr/bin/env python3
"""Turn measured capacity use per question into a monthly estimate and a share of the capacity.

    python cu_compare.py --measurements measurements.csv --scenario scenario.json [--json]

measurements.csv   one row per question per option: question_id, question, option, cu_seconds, turns, how_measured.
                   cu_seconds is what you read from the capacity's metrics for that question (all turns,
                   and the queries the feature ran), in a quiet test window.
scenario.json      {"capacity": {"sku", "capacity_units", "source"}, "users",
                    "questions_per_user_per_week": {"low", "expected", "high"}, "working_days_per_month",
                    "peak_window_hours", "share_of_questions_in_peak_window", "build": {"pages_to_build", "hours"},
                    "not_measured": [...]}

It reports, per option: the median and range per question, the month at low, expected and high
volume, each as a share of what the capacity provides in a month, and the share during the peak
window. It also says how many questions each option was measured on, because options measured
on different question sets cannot be compared directly.

Every number comes from the two files. The script holds no consumption rates and no prices: the
capacity's size is the capacity_units you give it, with the source you read it from. It converts
nothing to money. Standard library only.
"""
from __future__ import annotations

import argparse
import csv
import json
import statistics
import sys
from pathlib import Path


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--measurements", type=Path, required=True)
    parser.add_argument("--scenario", type=Path, required=True)
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args()
    with args.measurements.open(encoding="utf-8-sig", newline="") as fh:
        rows = list(csv.DictReader(fh))
    sc = json.loads(args.scenario.read_text(encoding="utf-8"))
    cap = sc.get("capacity", {})
    cus = cap.get("capacity_units")
    if not rows:
        raise SystemExit("No measurements. Measure first: this script does not estimate from remembered rates.")
    if not cus:
        raise SystemExit("scenario.json needs capacity.capacity_units, read from the current capacity documentation or the admin portal.")
    unmeasured = [r for r in rows if not str(r.get("how_measured", "")).strip()]
    by: dict[str, dict[str, float]] = {}
    for r in rows:
        by.setdefault(r["option"], {})[r["question_id"]] = float(r["cu_seconds"])
    all_q = sorted({r["question_id"] for r in rows}, key=lambda x: (len(x), x))
    volumes = {k: sc["users"] * v * 52 / 12 for k, v in sc["questions_per_user_per_week"].items()}
    month_capacity = cus * 86400 * 30
    days = sc.get("working_days_per_month", 21)
    peak_hours, peak_share = sc.get("peak_window_hours"), sc.get("share_of_questions_in_peak_window")
    options = []
    for opt in sorted(by):
        vals = list(by[opt].values())
        med, mean = statistics.median(vals), statistics.fmean(vals)
        entry = {"option": opt, "questions_measured": len(vals), "of": len(all_q), "median": med, "mean": mean, "min": min(vals), "max": max(vals), "volumes": {}}
        for k, n in volumes.items():
            entry["volumes"][k] = {"questions": round(n), "cu_seconds_median": med * n, "cu_seconds_mean": mean * n,
                                   "share_median": med * n / month_capacity, "share_mean": mean * n / month_capacity}
            if peak_hours and peak_share:
                entry["volumes"][k]["peak_share"] = (mean * n / days * peak_share) / (cus * 3600 * peak_hours)
        options.append(entry)
    result = {"capacity": cap, "month_capacity_cu_seconds": month_capacity, "volumes": {k: round(v) for k, v in volumes.items()}, "options": options,
              "not_measured": sc.get("not_measured", []), "rows_without_a_source": len(unmeasured)}
    if args.json:
        print(json.dumps(result, indent=2)); return 0

    print(f"Questions tested: {len(all_q)}      Capacity: {cap.get('sku', '?')} = {cus} capacity units ({cap.get('source', 'source not stated')})")
    print(f"A month of that capacity is {month_capacity:,.0f} CU seconds ({cus} x 86,400 seconds x 30 days).")
    print(f"Volume: {sc['users']} users x {' / '.join(str(v) for v in sc['questions_per_user_per_week'].values())} questions a week (low / expected / high) = " + ", ".join(f"{k} {round(v):,}" for k, v in volumes.items()) + " questions a month")
    print()
    print(f"{'Option':<20}{'measured on':<14}{'per question, CU seconds':<34}{'month at low':<24}{'month at expected':<24}{'month at high'}")
    for o in options:
        per = f"median {o['median']:,.0f} (range {o['min']:,.0f}-{o['max']:,.0f})"
        cells = [f"{o['volumes'][k]['cu_seconds_mean']:,.0f} = {o['volumes'][k]['share_mean']:.2%}" for k in ("low", "expected", "high") if k in o["volumes"]]
        print(f"{o['option']:<20}{str(o['questions_measured']) + ' of ' + str(o['of']):<14}{per:<34}" + "".join(f"{c:<24}" for c in cells))
    print("Monthly figures use the average across the questions tested, because the hard questions cost many times the simple ones; the median alone would understate the total.")
    partial = [o for o in options if o["questions_measured"] < o["of"]]
    for o in partial:
        print(f"CAUTION: {o['option']} was measured on {o['questions_measured']} of {o['of']} questions. Its figures are not comparable with options measured on all of them.")
    full = {o["option"]: o for o in options if o["questions_measured"] == o["of"]}
    if len(full) >= 2:
        names = sorted(full, key=lambda n: full[n]["mean"])
        cheap, dear = full[names[0]], full[names[-1]]
        ratio = dear["mean"] / cheap["mean"] if cheap["mean"] else float("inf")
        print(f"\nPer asking, {dear['option']} used about {ratio:.0f} times the capacity of {cheap['option']} on the same questions.")
        build = sc.get("build") or {}
        if build:
            saved = (dear["mean"] - cheap["mean"]) * volumes.get("expected", 0)
            print(f"{cheap['option']} needs about {build.get('hours', '?')} hours to build {build.get('pages_to_build', '?')} pages. In capacity it is cheaper from the first asking; "
                  f"at expected volume it saves about {saved / 3600:,.0f} CU hours a month ({saved / month_capacity:.2%} of the capacity). Whether that is worth the build depends on how often the same questions come back.")
    if peak_hours and peak_share:
        print(f"\nPeak: if {peak_share:.0%} of a day's questions land in a {peak_hours}-hour window and the load is not smoothed, the share of the capacity in that window is:")
        for o in options:
            print(f"  {o['option']}: " + ", ".join(f"{k} {o['volumes'][k]['peak_share']:.2%}" for k in ("low", "expected", "high") if k in o["volumes"]))
        print("  Check the current documentation for how each kind of operation is smoothed and throttled; that decides whether the peak or the daily total is what matters.")
    print("\nAssumptions: " + f"{sc['users']} users; {' / '.join(str(v) for v in sc['questions_per_user_per_week'].values())} questions per user per week (low / expected / high); {days} working days a month; a 30-day month of capacity.")
    print("Not measured: " + ("; ".join(sc.get("not_measured", [])) or "nothing listed") + (f"; {len(unmeasured)} measurement rows do not say how they were measured" if unmeasured else ""))
    print("Measured on: " + "; ".join(sorted({r['how_measured'] for r in rows if r.get('how_measured')}))[:400])
    return 0


if __name__ == "__main__":
    sys.exit(main())
