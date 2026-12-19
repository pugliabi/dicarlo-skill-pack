#!/usr/bin/env python3
"""Classify workspaces from an inventory export, the same way every time.

    python classify_workspaces.py INVENTORY.json [--as-of YYYY-MM-DD]
        [--active-days 30] [--dormant-days 90] [--scratch-days 60] [--json]

INVENTORY.json is a list of workspaces. Fields used (missing ones are treated as unknown):
  name, type ("shared" | "personal"), domain, created,
  admins: [{"user": ..., "active": true|false}], members: [...]
  item_count, last_view, last_refresh, last_edit        (dates, or null)
  shared_with_count, published_app, used_by_workspaces: [...]
  view_months: ["2025-01", ...]   months with at least one view, if the export has them

Classes, in the order they are tested (a workspace gets the first that fits):
  Critical orphan             no active admin AND (viewed within the active window OR feeds another workspace OR publishes an app)
  Orphaned                    no active admin
  Personal with shared content  personal workspace that is shared, publishes an app or feeds others
  Empty                       no items
  Test or scratch             name marks it temporary (test, tmp, temp, scratch, sandbox, demo, copy, old) and older than the scratch window
  Dormant                     no view and no refresh within the dormant window
  Active                      viewed or refreshed within the active window
  Quiet                       between the two windows: neither active nor dormant

Flags added beside the class, because they change the recommendation:
  feeds-others    another workspace uses items from this one: never archive on view dates alone
  refresh-only    refreshed recently but not viewed: something scheduled still runs
  yearly-pattern  the months it was viewed repeat year on year: looks dormant for most of the year
  no-domain       no domain assigned

It reads the file and changes nothing. No recommendation here is automatic:
the output is evidence for a person to decide on. Standard library only.
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import re
import sys
from collections import Counter
from pathlib import Path

SCRATCH = re.compile(r"(^|[\s_\-.(])(test|tmp|temp|scratch|sandbox|demo|copy|old|poc|playground)([\s_\-.)\d]|$)", re.I)


def day(value):
    try:
        return dt.date.fromisoformat(str(value)[:10]) if value else None
    except ValueError:
        return None


def classify(ws: dict, today: dt.date, active_days: int, dormant_days: int, scratch_days: int) -> dict:
    def age(field):
        d = day(ws.get(field))
        return (today - d).days if d else None

    view, refresh, created = age("last_view"), age("last_refresh"), age("created")
    admins = ws.get("admins") or []
    active_admins = [a.get("user") for a in admins if a.get("active")]
    feeds = ws.get("used_by_workspaces") or []
    shared = (ws.get("shared_with_count") or 0) > 0 or bool(ws.get("published_app")) or bool(feeds)
    recent_view = view is not None and view <= active_days
    recent_use = recent_view or (refresh is not None and refresh <= active_days)
    last_use = min([x for x in (view, refresh) if x is not None], default=None)

    if not active_admins and (recent_view or feeds or ws.get("published_app")):
        cls = "Critical orphan"
    elif not active_admins:
        cls = "Orphaned"
    elif ws.get("type") == "personal" and shared:
        cls = "Personal with shared content"
    elif (ws.get("item_count") or 0) == 0:
        cls = "Empty"
    elif SCRATCH.search(ws.get("name", "")) and (created is None or created > scratch_days):
        cls = "Test or scratch"
    elif last_use is None or last_use > dormant_days:
        cls = "Dormant"
    elif recent_use:
        cls = "Active"
    else:
        cls = "Quiet"

    flags = []
    if feeds:
        flags.append("feeds-others")
    if refresh is not None and refresh <= active_days and not recent_view:
        flags.append("refresh-only")
    months = Counter(m[5:7] for m in ws.get("view_months") or [])
    years = {m[:4] for m in ws.get("view_months") or []}
    if len(years) >= 2 and months and len(months) <= 3 and all(n >= 2 for n in months.values()):
        flags.append("yearly-pattern")
    if not ws.get("domain"):
        flags.append("no-domain")

    evidence = []
    evidence.append("no active admin" if not active_admins else f"admin {', '.join(active_admins)}")
    if admins and not active_admins:
        evidence.append("former admin " + ", ".join(a.get("user", "?") for a in admins))
    evidence.append(f"last view {view} days ago" if view is not None else "never viewed")
    if refresh is not None:
        evidence.append(f"last refresh {refresh} days ago")
    if feeds:
        evidence.append(f"used by {len(feeds)} workspace(s)")
    if ws.get("shared_with_count"):
        evidence.append(f"shared with {ws['shared_with_count']} people")
    if ws.get("published_app"):
        evidence.append("publishes an app")
    evidence.append(f"{ws.get('item_count') or 0} items")
    return {"name": ws.get("name"), "class": cls, "flags": flags, "evidence": "; ".join(evidence)}


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("inventory", type=Path)
    parser.add_argument("--as-of")
    parser.add_argument("--active-days", type=int, default=30)
    parser.add_argument("--dormant-days", type=int, default=90)
    parser.add_argument("--scratch-days", type=int, default=60)
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args()

    data = json.loads(args.inventory.read_text(encoding="utf-8"))
    workspaces = data["workspaces"] if isinstance(data, dict) else data
    today = day(args.as_of) or dt.date.today()
    rows = [classify(w, today, args.active_days, args.dormant_days, args.scratch_days) for w in workspaces]
    order = ["Critical orphan", "Personal with shared content", "Orphaned", "Dormant", "Test or scratch", "Empty", "Quiet", "Active"]
    rows.sort(key=lambda r: (order.index(r["class"]), r["name"] or ""))
    counts = Counter(r["class"] for r in rows)
    if args.json:
        print(json.dumps({"as_of": today.isoformat(), "counts": counts, "workspaces": rows}, indent=2)); return 0
    print(f"Scope: {len(rows)} workspaces      As of: {today.isoformat()}      Windows: active {args.active_days}d, dormant {args.dormant_days}d")
    print("   ".join(f"{c} {counts.get(c, 0)}" for c in order))
    print()
    for r in rows:
        flags = f"  [{', '.join(r['flags'])}]" if r["flags"] else ""
        print(f"{r['class']:<30} {r['name']:<34}{flags}\n{'':<30} {r['evidence']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
