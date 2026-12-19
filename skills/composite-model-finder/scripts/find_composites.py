#!/usr/bin/env python3
"""Find the composite models in a folder of exported model definitions, and what each is built on.

    python find_composites.py EXPORT_FOLDER [--inventory inventory.json] [--scope Finance "Sales Ops"]
                              [--focus "Enterprise Sales"] [--json]

EXPORT_FOLDER holds <workspace>/<model>.SemanticModel folders saved as TMDL (from Git integration,
the Fabric command line or the definition interface). The optional inventory is a JSON list of every
model with its workspace, owner, endorsement and report count; a model marked "readable": false is
reported as not inspected, never as clean.

A model is composite when:
  DQ to model   it queries another semantic model directly and also holds tables of its own
  mixed modes   its tables use more than one storage mode
  multi-source  it queries more than one source directly

For each composite it reports the rule, the upstream model, the chain depth, the endorsement and
the flags. --focus lists everything that depends on one model, directly or through another model,
including dependents outside --scope. It reads files only and changes nothing.
Standard library only (uses tmdl_reader.py from this folder).
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from tmdl_reader import load_model  # noqa: E402

AS_SOURCE = re.compile(r'AnalysisServices\.Databases?\s*\(\s*"([^"]+)"\s*(?:,\s*"([^"]+)")?', re.I)
M_SOURCE = re.compile(r'\b(Sql\.Databases?|Snowflake\.Databases|Databricks\.Catalogs|Oracle\.Database|PostgreSQL\.Database|GoogleBigQuery\.Database|AzureDataExplorer\.Contents|Odbc\.DataSource)\s*\(\s*"([^"]+)"(?:\s*,\s*"([^"]+)")?', re.I)
KEYISH = re.compile(r"(key|id|code|number|no|date)$", re.I)


def inspect(folder: Path) -> dict:
    model = load_model(folder)
    upstream_by_expr = {}
    for e in model["expressions"]:
        m = AS_SOURCE.search(e["text"])
        if m:
            workspace = m.group(1).rstrip("/").rsplit("/", 1)[-1]
            upstream_by_expr[e["name"]] = (workspace, m.group(2) or "")
    modes, remote_tables, local_tables, dq_sources, upstreams = set(), set(), set(), set(), set()
    for t in model["tables"]:
        for p in t["partitions"]:
            if p["mode"]:
                modes.add(p["mode"])
            if p["expression_source"] in upstream_by_expr:
                remote_tables.add(t["name"]); upstreams.add(upstream_by_expr[p["expression_source"]])
                dq_sources.add("model:" + "/".join(upstream_by_expr[p["expression_source"]]))
                continue
            local_tables.add(t["name"])
            inline_as = AS_SOURCE.search(p["source"])
            if inline_as:
                up = (inline_as.group(1).rstrip("/").rsplit("/", 1)[-1], inline_as.group(2) or "")
                remote_tables.add(t["name"]); local_tables.discard(t["name"]); upstreams.add(up); dq_sources.add("model:" + "/".join(up))
            elif p["mode"].lower() == "directquery":
                s = M_SOURCE.search(p["source"])
                dq_sources.add(f"{s.group(2)}/{s.group(3) or ''}" if s else "unidentified source")
    rules = []
    if upstreams and local_tables:
        rules.append("DQ to model")
    elif upstreams:
        rules.append("DQ to model (no tables of its own)")
    if len(modes) > 1:
        rules.append("mixed modes")
    if len(dq_sources) > 1:
        rules.append("multi-source")
    cross = []
    for r in model["relationships"]:
        if (r["from_table"] in remote_tables) != (r["to_table"] in remote_tables):
            col = r["from_column"]
            cross.append({"relationship": f"{r['from_table']}[{r['from_column']}] - {r['to_table']}[{r['to_column']}]",
                          "many_to_many": r["from_cardinality"] == "many" and r["to_cardinality"] == "many", "key_like": bool(KEYISH.search(col))})
    return {"modes": sorted(modes), "rules": rules, "upstreams": sorted(upstreams), "remote_tables": sorted(remote_tables),
            "local_tables": sorted(local_tables), "dq_sources": sorted(dq_sources), "cross_source_relationships": cross}


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("export", type=Path)
    parser.add_argument("--inventory", type=Path)
    parser.add_argument("--scope", nargs="*", default=[], help="workspaces to report on (default: all)")
    parser.add_argument("--focus", help="a model name: list everything built on it")
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args()

    info: dict[tuple[str, str], dict] = {}
    if args.inventory:
        for m in json.loads(args.inventory.read_text(encoding="utf-8")).get("models", []):
            info[(m["workspace"], m["name"])] = dict(m)
    models: dict[tuple[str, str], dict] = {}
    unreadable: list[tuple[str, str, str]] = []
    for folder in sorted(args.export.glob("*/*.SemanticModel")):
        key = (folder.parent.name, folder.name[: -len(".SemanticModel")])
        try:
            models[key] = inspect(folder)
        except Exception as exc:  # an unreadable definition is a finding, not a crash
            unreadable.append((*key, f"could not parse: {exc}"))
    for key, m in info.items():
        if key not in models and key not in {(w, n) for w, n, _ in unreadable}:
            unreadable.append((*key, m.get("reason") or "definition not in the export"))

    by_name: dict[str, list[tuple[str, str]]] = {}
    for key in list(models) + [(w, n) for w, n, _ in unreadable]:
        by_name.setdefault(key[1], []).append(key)

    def resolve(up: tuple[str, str]) -> tuple[str, str] | None:
        if up in models or up in info:
            return up
        same = by_name.get(up[1], [])
        return same[0] if len(same) == 1 else None

    def depth(key: tuple[str, str], seen: frozenset = frozenset()) -> int:
        m = models.get(key)
        if not m or not m["upstreams"] or key in seen:
            return 0
        return 1 + max(depth(r, seen | {key}) if (r := resolve(u)) else 0 for u in m["upstreams"])

    dependents: dict[tuple[str, str], list[tuple[str, str]]] = {}
    for key, m in models.items():
        for u in m["upstreams"]:
            r = resolve(u)
            if r:
                dependents.setdefault(r, []).append(key)

    def all_dependents(key, via=None, seen=None) -> list[tuple[tuple[str, str], tuple[str, str] | None]]:
        seen = seen or set()
        out = []
        for d in dependents.get(key, []):
            if d not in seen:
                seen.add(d); out.append((d, via)); out += all_dependents(d, d, seen)
        return out

    in_scope = lambda k: not args.scope or k[0] in args.scope
    rows = []
    for key, m in sorted(models.items()):
        if not m["rules"]:
            continue
        meta = info.get(key, {})
        flags = []
        d = depth(key)
        ups = []
        for u in m["upstreams"]:
            r = resolve(u)
            ups.append(f"{u[1]} ({u[0]})" if r else f"{u[1]} ({u[0]}) - NOT FOUND")
            if not r or r not in models:
                flags.append("upstream missing or unreadable")
            elif meta.get("owner") and info.get(r, {}).get("owner") and info[r]["owner"] != meta["owner"]:
                flags.append(f"upstream owned by someone else ({info[r]['owner']})")
        if str(meta.get("endorsement", "")).lower() == "certified":
            flags.append("certified and composite")
        if d >= 2:
            flags.append(f"chain depth {d}")
        for c in m["cross_source_relationships"]:
            if c["many_to_many"] or c["key_like"]:
                flags.append(f"cross-source relationship on {c['relationship']}" + (" (many-to-many)" if c["many_to_many"] else ""))
        rows.append({"workspace": key[0], "model": key[1], "rules": m["rules"], "upstream": ups, "depth": d if m["upstreams"] else None,
                     "modes": m["modes"], "sources": m["dq_sources"], "owner": meta.get("owner", ""), "endorsement": meta.get("endorsement", "not known"),
                     "reports": meta.get("reports"), "flags": flags, "in_scope": in_scope(key)})

    focus = None
    if args.focus:
        hits = by_name.get(args.focus, [])
        focus = {"model": args.focus, "found": [f"{k[1]} ({k[0]})" for k in hits],
                 "dependents": [{"model": d[1], "workspace": d[0], "via": via[1] if via else None, "in_scope": in_scope(d)}
                                for k in hits for d, via in all_dependents(k)]}
    result = {"scanned": len(models), "scope": args.scope or "all workspaces in the export", "composites": rows,
              "not_inspected": [{"workspace": w, "model": n, "reason": why} for w, n, why in sorted(unreadable)], "focus": focus}
    if args.json:
        print(json.dumps(result, indent=2)); return 0

    shown = [r for r in rows if r["in_scope"]]
    print(f"Scope: {', '.join(args.scope) if args.scope else 'all workspaces in the export'}      Models read: {sum(1 for k in models if in_scope(k))}      Composite: {len(shown)}")
    print()
    for r in shown:
        print(f"{r['model']}  [{r['workspace']}]")
        print(f"  rule: {', '.join(r['rules'])}   storage modes: {', '.join(r['modes']) or 'not stated'}")
        print(f"  upstream: {'; '.join(r['upstream']) or '-'}" + (f"   depth: {r['depth']}" if r["depth"] is not None else ""))
        if r["sources"] and not r["upstream"]:
            print(f"  direct-query sources: {', '.join(r['sources'])}")
        print(f"  endorsed: {r['endorsement']}   owner: {r['owner'] or 'not known'}   reports: {r['reports'] if r['reports'] is not None else 'not known'}")
        print(f"  flags: {'; '.join(r['flags']) or 'none'}")
        print()
    outside = [r for r in rows if not r["in_scope"]]
    if outside:
        print("Composite models outside the scope (listed because they may depend on models inside it):")
        for r in outside:
            print(f"  {r['model']} [{r['workspace']}]: {', '.join(r['rules'])}; upstream {'; '.join(r['upstream']) or '-'}")
        print()
    if focus:
        if not focus["found"]:
            print(f"Dependents of {args.focus}: that model is not in the export or the inventory.")
        elif not focus["dependents"]:
            print(f"Dependents of {args.focus}: none found among the models read.")
        else:
            print(f"Dependents of {args.focus}:")
            for d in focus["dependents"]:
                print(f"  {d['model']} [{d['workspace']}]" + (f" (via {d['via']})" if d["via"] else "") + ("" if d["in_scope"] else "  <- outside the scope you named"))
        print()
    not_seen = [u for u in result["not_inspected"] if in_scope((u["workspace"], u["model"]))]
    print(f"Could not inspect: {len(not_seen)}" + ("" if not_seen else " - every model in scope was read"))
    for u in not_seen:
        print(f"  {u['model']} [{u['workspace']}]: {u['reason']}. Unknown, not clean.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
