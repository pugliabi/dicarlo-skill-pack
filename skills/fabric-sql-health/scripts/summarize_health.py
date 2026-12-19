#!/usr/bin/env python3
"""Rank the findings from the read-only health checks across every SQL database in a workspace.

    python summarize_health.py EXPORT_FOLDER [--workspace workspace.json] [--top 5] [--json]

EXPORT_FOLDER holds one folder per database with the results of assets/health_checks.sql saved as CSV:
running.csv, top_statements.csv, regressions.csv, resource_stats.csv, waits.csv, storage.csv,
missing_indexes.csv, index_usage.csv. A check that could not run is recorded in
<database>/not_available.json as {"<check>": "<why>"} ({"*": "..."} when the whole database was out of reach).
The optional workspace file lists every database, so one with no folder is reported, not forgotten.

It turns the rows into findings (what, why it matters, likely cause, what to do and the risk),
ranks them across databases by effect on users, and prints one row per database. It reads the
exported files only. It never connects to a database and never suggests ending a session without
naming the session, its statement and its owner. Standard library only.
"""
from __future__ import annotations

import argparse
import csv
import json
import re
import sys
from pathlib import Path

CHECKS = ["running", "top_statements", "regressions", "resource_stats", "waits", "storage", "missing_indexes", "index_usage"]


def read(folder: Path, name: str) -> list[dict] | None:
    f = folder / f"{name}.csv"
    if not f.is_file():
        return None
    with f.open(encoding="utf-8-sig", newline="") as fh:
        return list(csv.DictReader(fh))


def num(v, default=0.0) -> float:
    try:
        return float(v)
    except (TypeError, ValueError):
        return default


def short(sql: str, n: int = 110) -> str:
    sql = re.sub(r"\s+", " ", sql or "").strip()
    return sql if len(sql) <= n else sql[: n - 1] + "…"


def tables_in(sql: str) -> set[str]:
    return {m.lower() for m in re.findall(r"\b(?:FROM|JOIN|UPDATE|INTO)\s+([\w.\[\]]+)", sql or "", flags=re.I)}


def database(folder: Path) -> dict:
    na = {}
    if (folder / "not_available.json").is_file():
        na = json.loads((folder / "not_available.json").read_text(encoding="utf-8"))
    data = {c: read(folder, c) for c in CHECKS}
    for c in CHECKS:
        if data[c] is None and c not in na and "*" not in na:
            na[c] = "no result file"
    findings = []
    name = folder.name

    running = data["running"] or []
    by_id = {r["session_id"]: r for r in running}
    blocked = [r for r in running if r.get("blocking_session_id") not in (None, "", "0")]

    def head(r: dict, seen=()) -> str:
        b = r.get("blocking_session_id")
        return r["session_id"] if b in (None, "", "0") or b not in by_id or b in seen else head(by_id[b], (*seen, r["session_id"]))

    heads: dict[str, list[dict]] = {}
    for r in blocked:
        heads.setdefault(head(r) if r["blocking_session_id"] in by_id else r["blocking_session_id"], []).append(r)
    for sid, victims in heads.items():
        h = by_id.get(sid, {})
        mins = num(h.get("elapsed_seconds")) / 60
        who = f"{h.get('login_name', 'unknown login')}, {h.get('program_name', 'unknown program')}"
        findings.append({"db": name, "kind": "blocking", "score": 1000 + 10 * len(victims) + mins,
            "what": f"Session {sid} ({who}) has held locks for {mins:.0f} minutes and is blocking {len(victims)} other session(s). Its last statement: {short(h.get('statement', 'not captured'))}",
            "why": f"{len(victims)} requests are waiting and cannot finish; to the app's users this is a frozen screen.",
            "cause": ("The session is " + h.get("status", "?") + ": it finished its statement but never committed or rolled back, so its locks are still held." if h.get("status") == "sleeping" else "A long-running statement is holding locks others need."),
            "do": f"Ask the owner of {h.get('program_name', 'that program')} to commit or roll back session {sid}. Ending the session is their call or a database owner's: it rolls back whatever that session changed. Then find why the transaction was left open, or it will happen again."})
    for r in running:
        if r["session_id"] not in heads and r not in blocked and num(r.get("elapsed_seconds")) >= 60:
            findings.append({"db": name, "kind": "long-running", "score": 300 + num(r["elapsed_seconds"]) / 60,
                "what": f"Session {r['session_id']} ({r.get('login_name')}, {r.get('program_name')}) has been running for {num(r['elapsed_seconds']) / 60:.0f} minutes: {short(r.get('statement'))}",
                "why": "A statement this long in an app database usually means a scan or a report query competing with the app.", "cause": "Not determined from this data; look at its plan.",
                "do": "Find out who owns it and whether it is expected. Do not end it without asking them."})

    stmts = data["top_statements"] or []
    total = sum(num(s.get("total_duration_s_24h")) for s in stmts)
    missing = data["missing_indexes"] or []
    usage = data["index_usage"] or []
    for s in sorted(stmts, key=lambda s: -num(s.get("total_duration_s_24h")))[:3]:
        share = num(s.get("total_duration_s_24h")) / total if total else 0
        if share < 0.4 or num(s.get("total_duration_s_24h")) < 600:
            continue
        hint = next((m for m in missing if m.get("table_name", "").lower() in tables_in(s.get("statement", "")) and num(m.get("avg_user_impact")) >= 50), None)
        existing = [u["index_name"] for u in usage if hint and u.get("table_name") == hint["table_name"]]
        cols = ", ".join(x for x in (hint or {}).get("equality_columns", "").split(",") + (hint or {}).get("inequality_columns", "").split(",") if x.strip())
        findings.append({"db": name, "kind": "dominant statement", "score": 600 + 100 * share,
            "what": f"One statement is {share:.0%} of all query time in the last 24 hours: it takes {num(s['avg_duration_ms']) / 1000:.1f} seconds and ran {int(num(s['executions_24h'])):,} times. {short(s.get('statement'))}",
            "why": "It is most of the database's work. Whatever screen or job runs it waits on it every time.",
            "cause": (f"It reads about {int(num(s.get('avg_logical_reads'))):,} pages per run, which looks like a scan. The engine suggests an index on {hint['table_name']} ({cols.strip()}), estimated to cut the cost by {num(hint['avg_user_impact']):.0f}% over {int(num(hint['user_seeks'])):,} lookups." if hint else f"It reads about {int(num(s.get('avg_logical_reads'))):,} pages per run. No index suggestion matched; look at its plan."),
            "do": (f"Consider an index on {hint['table_name']} ({cols.strip()}), including {hint.get('included_columns') or 'no extra columns'}. Treat the suggestion as a hint: the table already has {', '.join(existing) or 'no recorded indexes'}, so check for overlap first. Cost: every insert and update on the table gets a little slower." if hint else "Review the query's plan with the app's owner before changing anything.")})

    plans: dict[str, list[dict]] = {}
    for r in data["regressions"] or []:
        plans.setdefault(r["query_id"], []).append(r)
    for qid, ps in plans.items():
        ps = sorted(ps, key=lambda p: p.get("first_seen", ""))
        if len(ps) > 1 and num(ps[-1]["avg_duration_ms"]) >= 3 * max(num(ps[0]["avg_duration_ms"]), 1):
            findings.append({"db": name, "kind": "regression", "score": 400 + num(ps[-1]["avg_duration_ms"]) / max(num(ps[0]["avg_duration_ms"]), 1),
                "what": f"Query {qid} got slower after a plan change on {ps[-1].get('first_seen')}: {num(ps[0]['avg_duration_ms']):.0f} ms before, {num(ps[-1]['avg_duration_ms']):.0f} ms now.",
                "why": "Nothing in the app changed, but the same query now costs several times more each run.", "cause": "The engine chose a different plan, often after statistics or data volumes shifted.",
                "do": "Compare the two plans in Query Store. Forcing the earlier plan is a decision for the database owner; it can go stale too."})

    res = {r["window"]: r for r in data["resource_stats"] or []}
    hour = res.get("last_1h")
    if hour and (num(hour.get("avg_cpu_percent")) >= 70 or num(hour.get("avg_data_io_percent")) >= 70):
        top_wait = max(data["waits"] or [{}], key=lambda w: num(w.get("share_percent")), default={})
        findings.append({"db": name, "kind": "resource pressure", "score": 350 + num(hour.get("avg_cpu_percent")),
            "what": f"CPU averaged {num(hour['avg_cpu_percent']):.0f}% over the last hour (peak {num(hour.get('max_cpu_percent')):.0f}%), against {num(res.get('last_24h', {}).get('avg_cpu_percent')):.0f}% over the last day.",
            "why": "The database is working much harder than usual right now; everything on it slows together.",
            "cause": (f"Most waiting is on {top_wait.get('wait_type')} ({top_wait.get('share_percent')}% of wait time). " if top_wait else "") + "Usually the consequence of the findings above, not a separate problem.",
            "do": "Fix the blocking and the dominant statement first, then look again. If pressure remains with nothing obvious here, the cause may be the capacity, not this database: check the capacity's own metrics."})

    storage = data["storage"] or []
    used = sum(num(s.get("used_mb")) for s in storage)
    for s in storage:
        share = num(s.get("used_mb")) / used if used else 0
        if share >= 0.6 and num(s.get("growth_7d_percent")) >= 10:
            findings.append({"db": name, "kind": "storage growth", "score": 200 + num(s["growth_7d_percent"]),
                "what": f"{s['table_name']} is {share:.0%} of the database ({num(s['used_mb']) / 1024:.1f} GB) and grew {num(s['growth_7d_percent']):.0f}% this week.",
                "why": "At that rate it doubles in about six weeks, and storage is billed whether or not anyone reads it.", "cause": "A log or audit table with no retention rule is the usual reason.",
                "do": "Ask the app's owner how long these rows must be kept, then add a retention job. Deleting is theirs to approve."})
        elif num(s.get("unused_mb")) >= 500 and num(s.get("unused_mb")) >= 0.5 * num(s.get("used_mb")):
            findings.append({"db": name, "kind": "unused space", "score": 60,
                "what": f"{s['table_name']} holds {num(s['unused_mb']) / 1024:.1f} GB of reserved but unused space beside {num(s['used_mb']) / 1024:.1f} GB of data.",
                "why": "It is paid for and does nothing.", "cause": "Rows were deleted or the table was reloaded and the space was never given back.",
                "do": "Mention it to the owner; reclaiming it means rebuilding the table, which takes locks."})
    for u in usage:
        if num(u.get("user_seeks")) + num(u.get("user_scans")) == 0 and num(u.get("user_updates")) >= 10000 and not u["index_name"].upper().startswith("PK"):
            findings.append({"db": name, "kind": "unused index", "score": 80,
                "what": f"Index {u['index_name']} on {u['table_name']} was updated {int(num(u['user_updates'])):,} times and never read.",
                "why": "Every insert and update pays to maintain it and no query benefits.", "cause": "Left over from an old query or feature.",
                "do": "Confirm with the owner that nothing seasonal uses it, then drop it. The counters reset on restart, so check how long they cover."})

    row = {"db": name, "running": len(running), "blocked": len(blocked), "cpu_1h": hour.get("avg_cpu_percent") if hour else None,
           "storage_gb": round(used / 1024, 1) if storage else None, "query_store": "top_statements" not in na and "*" not in na, "not_available": na}
    return {"row": row, "findings": findings}


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("export", type=Path)
    parser.add_argument("--workspace", type=Path)
    parser.add_argument("--top", type=int, default=5)
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args()
    meta = json.loads(args.workspace.read_text(encoding="utf-8")) if args.workspace else {}
    folders = {f.name: f for f in sorted(args.export.iterdir()) if f.is_dir()}
    names = list(dict.fromkeys(list(meta.get("databases", [])) + list(folders)))
    rows, findings = [], []
    for n in names:
        if n not in folders:
            rows.append({"db": n, "skipped": "no results were exported for this database"})
            continue
        d = database(folders[n])
        if "*" in d["row"]["not_available"]:
            rows.append({"db": n, "skipped": d["row"]["not_available"]["*"]})
            continue
        rows.append(d["row"]); findings += d["findings"]
    findings.sort(key=lambda f: -f["score"])
    if args.json:
        print(json.dumps({"workspace": meta.get("workspace"), "databases": rows, "findings": findings}, indent=2)); return 0
    checked = sum(1 for r in rows if "skipped" not in r)
    print(f"Workspace: {meta.get('workspace', 'not stated')}      Databases checked: {checked} of {len(rows)}      Results exported at: {meta.get('exported_at', 'not stated')}")
    print("\nTop findings")
    if not findings:
        print("  None above the thresholds. That is not proof of health; it means none of these checks tripped.")
    for i, f in enumerate(findings[: args.top], start=1):
        print(f"{i}. [{f['db']}] {f['kind']}")
        print(f"   What: {f['what']}")
        print(f"   Why it matters: {f['why']}")
        print(f"   Likely cause: {f['cause']}")
        print(f"   What to do, and the risk: {f['do']}")
    if len(findings) > args.top:
        print(f"   (+{len(findings) - args.top} smaller findings: " + "; ".join(f"[{f['db']}] {f['kind']}" for f in findings[args.top:]) + ")")
    print("\nPer database")
    for r in rows:
        if "skipped" in r:
            print(f"{r['db']:<20} NOT CHECKED: {r['skipped']}")
        else:
            cpu = f"{num(r['cpu_1h']):.0f}%" if r["cpu_1h"] is not None else "n/a"
            print(f"{r['db']:<20} running: {r['running']}   blocked: {r['blocked']}   CPU last hour: {cpu}   storage: {r['storage_gb'] if r['storage_gb'] is not None else 'n/a'} GB   Query Store data: {'yes' if r['query_store'] else 'no'}")
    gaps = [(r["db"], c, why) for r in rows if "skipped" not in r for c, why in r["not_available"].items()]
    if gaps:
        print("\nNot available")
        for db, c, why in gaps:
            print(f"  {db}: {c} ({why})")
    print("\nNothing was changed. These findings come from exported query results; the queries are in assets/health_checks.sql.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
