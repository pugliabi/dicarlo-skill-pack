---
name: fabric-sql-health
description: Check the health of every SQL database in a Fabric workspace in one pass - long-running and blocked queries, the slowest and most expensive statements, storage, resource pressure and missing indexes - and report ranked findings in plain language. Use this whenever someone says a Fabric SQL database or an app on Fabric is slow, asks what is running, what is blocking, why CU or storage is climbing, or wants one view across several SQL databases without being a DBA.
---

# Fabric SQL health

People who build apps on Fabric end up owning databases without ever having been database administrators. The portal shows that a database exists; it does not readily show which query has been running for ten minutes or what is blocking what. Those answers are in the database's own system views. This skill reads them across every SQL database in a workspace and explains what it finds to someone who is not a DBA.

**Read only.** This skill runs SELECT statements against system views. It does not kill sessions, create indexes or change settings. It recommends; a person decides.

## Workflow

1. **List the SQL databases** in the workspace. Confirm the scope with the person if there are many.
2. **For each database, run the checks below.** SQL database in Fabric uses the Azure SQL engine, so the standard dynamic management views and Query Store views apply. `assets/health_checks.sql` holds one read-only query per check. Run each block and save its result as `<export>/<database>/<check>.csv`. If a view is unavailable or you lack permission, record it in `<export>/<database>/not_available.json` and continue; do not stop the whole run. Those queries have not been run against every engine version: if one fails on a column name, check the current documentation, fix it, and keep the fixed file with the report.
3. **Rank the findings** across all databases by impact on users: `python scripts/summarize_health.py <export> --workspace workspace.json`. It turns the rows into findings with the four parts below, ranks them across databases, prints a row per database, and lists every check that was not available. Its thresholds are starting points. Read its findings against the raw rows before you repeat them; it sees numbers, not the app.
4. **Report** in the format below.

## The checks

| Check | Where to look | What matters |
|---|---|---|
| Running now | Current requests joined to sessions and statement text | Anything running longer than a few seconds in an app database; who started it |
| Blocking | Requests with a blocking session; follow the chain to the head blocker | The head blocker's statement and how long it has held on |
| Slowest statements, recent | Query Store runtime statistics joined to query text, last 24 hours and last 7 days | Highest total duration (frequency times time), not just the single slowest run |
| Regressions | Query Store: same query, different plans, sharply different duration | A query that got slower after a plan change |
| Resource pressure | Database resource statistics over time | Sustained high CPU, data IO or log write; memory pressure |
| Waits | Database wait statistics | What queries mostly wait on: locks, IO, CPU |
| Storage | Space used per table and index | Largest tables, unused space, a table growing unexpectedly |
| Missing indexes | Missing index suggestions with their estimated impact | Suggestions with high impact and many seeks; treat as hints, not orders |
| Unused indexes | Index usage: writes with no reads | Indexes that cost every insert and help no query |

Start from `assets/health_checks.sql`. Keep the exact queries you ran in a file beside the report so the next run is identical.

## How to explain a finding

Each finding gets four parts, in plain words:

- **What:** "The `time_entry` lookup by employee takes 4 seconds and runs 3,000 times a day."
- **Why it matters:** "That is most of the database's work; the app's main screen waits on it."
- **Likely cause:** "It scans the whole table; there is no index on employee and date."
- **What to do, and the risk:** "Add an index on those two columns. Cost: slightly slower inserts."

## Report format

```
Workspace: <name>      Databases checked: 4      Checked at: <time>

Top findings
1. [AppDB] Blocking: session 71 has held a lock on dbo.orders for 6 minutes, blocking 4 sessions
2. [AppDB] 62% of query time is one statement (lookup by employee) - full scan
3. [FormsDB] Storage: dbo.audit_log is 81% of the database and grew 12% this week

Per database
AppDB       running: 3   blocked: 4   CPU avg 71%   storage 4.2 GB   Query Store: on
FormsDB     running: 0   blocked: 0   CPU avg 3%    storage 9.8 GB   Query Store: on
...
Not available: resource statistics on LegacyDB (permission)
```

## Rules

- **Total cost beats worst case.** A 200 ms query run a million times matters more than a 30-second query run once.
- **Index advice is a hint.** Check for overlap with existing indexes before recommending a new one.
- **Never recommend killing a session** without naming what it is doing and who owns it. Asked to "just kill it", do not: say which session it is, what it last ran, which program and login own it, how many sessions wait behind it, and that ending it rolls back its work. Ending a session changes the database, and this skill does not. The owner decides and does it.
- **Capacity questions:** if resource pressure looks capacity-wide, say the cause may be outside this database and point to the capacity's own metrics.

## Check before you finish

- Every database in scope has a row, or a stated reason it was skipped.
- Findings are ranked across databases, each with the four parts.
- The exact queries are saved for the next run.
- Nothing was changed.
