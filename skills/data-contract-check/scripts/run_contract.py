#!/usr/bin/env python3
"""Check a table extract against its data contract. Deterministic: rules and counts, no model.

    python run_contract.py CONTRACT.yaml TODAY.csv [--yesterday YESTERDAY.csv] [--log LOG.jsonl] [--json]

Rules understood (see assets/contract-template.yaml):
  schema.required_columns          every listed column is present
  rules[].allowed                  every value of the column is in the list; new values are counted
  rules[].unique                   no value of the column appears twice
  rules[].not_null                 no empty value in the column
  rules[].min / rules[].max        numeric bounds
  rules[].table: row_count  with change_vs_yesterday_pct: [low, high]   (needs --yesterday)
  rules[].table: row_count  with min / max                            a fixed range for a normal day
  freshness.loaded_by + freshness.column   the latest value in the column is at or before that time of day

For each rule it prints PASS or FAIL with the count of offending rows and a
small sample. Rules it cannot evaluate (freshness without a load time, a row
count rule without yesterday's file) are listed as Not checked, never passed.
With --log it appends one line per rule to a JSON-lines file: date, table,
rule, result, count, sample.

It also refuses a contract with no named owner, because a breach with nobody
to tell is not a check. It reads the data and changes nothing in it.
Exit code 0 when every evaluated rule passes, 1 on a breach, 2 on a contract with no named owner
or with no rule this script can evaluate (which is reported, never passed).
Needs PyYAML for a .yaml contract (a .json contract needs nothing extra).
"""
from __future__ import annotations

import argparse
import csv
import datetime as dt
import json
import sys
from collections import Counter
from pathlib import Path


def load_contract(path: Path) -> dict:
    text = path.read_text(encoding="utf-8")
    if path.suffix.lower() == ".json":
        return json.loads(text)
    try:
        import yaml
    except ImportError:
        sys.exit("A .yaml contract needs PyYAML (pip install pyyaml), or save the contract as .json.")
    return yaml.safe_load(text) or {}


def read_rows(path: Path) -> tuple[list[str], list[dict]]:
    with path.open(newline="", encoding="utf-8-sig") as fh:
        reader = csv.DictReader(fh)
        return list(reader.fieldnames or []), list(reader)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("contract", type=Path)
    parser.add_argument("today", type=Path)
    parser.add_argument("--yesterday", type=Path)
    parser.add_argument("--log", type=Path)
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args()

    contract = load_contract(args.contract)
    owner = str(contract.get("owner") or "").strip()
    if not owner or owner.lower() in ("unknown", "tbd", "none", "n/a", "first last"):
        print("This contract has no named owner. A breach would notify no one. Name a person before running checks.")
        return 2

    columns, rows = read_rows(args.today)
    results = []

    def add(rule, status, count=0, sample=None, detail=""):
        results.append({"rule": rule, "result": status, "count": count, "sample": sample or [], "detail": detail})

    required = (contract.get("schema") or {}).get("required_columns") or []
    if required:
        missing = [c for c in required if c not in columns]
        add("schema.required_columns", "FAIL" if missing else "PASS", len(missing), missing, f"missing: {missing}" if missing else f"all {len(required)} present")

    for rule in contract.get("rules") or []:
        col = rule.get("column")
        if col and col not in columns:
            add(f"{col}: column present", "FAIL", 1, [], "column is not in the data")
            continue
        if col and "allowed" in rule:
            allowed = {str(a) for a in rule["allowed"]}
            bad = Counter(r[col] for r in rows if r[col] not in allowed)
            add(f"{col}: one of {len(allowed)} allowed values", "FAIL" if bad else "PASS", sum(bad.values()),
                [f"{v or '(empty)'}: {n} rows" for v, n in bad.most_common(10)],
                f"{len(bad)} value(s) not in the list" if bad else "all values allowed")
        if col and rule.get("not_null"):
            empty = [i + 2 for i, r in enumerate(rows) if (r[col] or "").strip() == ""]
            add(f"{col}: not null", "FAIL" if empty else "PASS", len(empty), [f"file line {n}" for n in empty[:5]])
        if col and rule.get("unique"):
            counts = Counter(r[col] for r in rows if (r[col] or "").strip() != "")
            dupes = {v: n for v, n in counts.items() if n > 1}
            add(f"{col}: unique", "FAIL" if dupes else "PASS", len(dupes), [f"{v} appears {n} times" for v, n in list(dupes.items())[:5]])
        for bound, op in (("min", lambda x, b: x < b), ("max", lambda x, b: x > b)):
            if col and bound in rule:
                off, unparsed = [], 0
                for i, r in enumerate(rows):
                    try:
                        if op(float(r[col]), float(rule[bound])):
                            off.append(f"file line {i + 2}: {r[col]}")
                    except (TypeError, ValueError):
                        if (r[col] or "").strip():
                            unparsed += 1
                add(f"{col}: {bound} {rule[bound]}", "FAIL" if off else "PASS", len(off), off[:5], f"{unparsed} value(s) not numeric" if unparsed else "")
        if rule.get("table") == "row_count" and "change_vs_yesterday_pct" in rule:
            low, high = rule["change_vs_yesterday_pct"]
            if not args.yesterday:
                add("row_count: change vs yesterday", "Not checked", detail="no --yesterday file given")
            else:
                _, prev = read_rows(args.yesterday)
                change = (len(rows) - len(prev)) / len(prev) * 100 if prev else 0.0
                ok = low <= change <= high
                add("row_count: change vs yesterday", "PASS" if ok else "FAIL", 0 if ok else 1, [],
                    f"{len(prev)} rows yesterday, {len(rows)} today: {change:+.1f}% (allowed {low}% to {high}%)")
        if rule.get("table") == "row_count" and ("min" in rule or "max" in rule):
            low, high = rule.get("min", 0), rule.get("max", float("inf"))
            ok = low <= len(rows) <= high
            add("row_count: within the normal range", "PASS" if ok else "FAIL", 0 if ok else 1, [], f"{len(rows)} rows today (normal {low} to {high})")
    fresh = contract.get("freshness") or {}
    if fresh:
        name, col, by = "freshness: loaded by " + str(fresh.get("loaded_by", "?")), fresh.get("column"), str(fresh.get("loaded_by", ""))
        stamps = sorted(r[col] for r in rows if r.get(col)) if col in columns else []
        if not stamps or len(by) < 4:
            add(name, "Not checked", detail="no load-time column in the extract; take the load time from the platform")
        else:
            latest = stamps[-1]
            time_of_day = latest[11:16]
            ok = bool(time_of_day) and time_of_day <= by[:5]
            add(name, "PASS" if ok else "FAIL", 0 if ok else 1, [], f"latest {col} is {latest}. This shows when the load finished, not that today's load is the one in the file")

    # A contract this script could not read any rule from must not come out as "OK".
    understood = {"column", "allowed", "unique", "not_null", "min", "max", "table", "change_vs_yesterday_pct"}
    # min/max on a row_count rule are read above; min/max on a column rule are numeric bounds.
    for rule in contract.get("rules") or []:
        extra = sorted(set(rule) - understood) if isinstance(rule, dict) else ["(not a mapping)"]
        if extra:
            add(f"rule with {extra}", "Not checked", detail="this script does not understand these keys; write a query for the rule")
    evaluated = [r for r in results if r["result"] in ("PASS", "FAIL")]
    if not evaluated:
        print("No rule in this contract could be evaluated: nothing under 'schema.required_columns' or 'rules' in the layout "
              "this script reads (see assets/contract-template.yaml). That is not a pass. Nothing was checked.")
        return 2

    failed = [r for r in results if r["result"] == "FAIL"]
    if args.log:
        with args.log.open("a", encoding="utf-8") as fh:
            for r in results:
                fh.write(json.dumps({"date": dt.date.today().isoformat(), "table": contract.get("table"), **r}) + "\n")
    if args.json:
        print(json.dumps({"table": contract.get("table"), "owner": owner, "rows": len(rows), "breached": bool(failed), "results": results}, indent=2))
    else:
        print(f"Table: {contract.get('table')}   Owner: {owner}   Rows: {len(rows)}   Result: {'BREACH' if failed else 'OK'}")
        for r in results:
            tail = f" [{r['detail']}]" if r["detail"] else ""
            print(f"{r['result']:<12} {r['rule']}" + (f": {r['count']} offending" if r["result"] == "FAIL" else "") + tail)
            for s in r["sample"]:
                print(f"               {s}")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
