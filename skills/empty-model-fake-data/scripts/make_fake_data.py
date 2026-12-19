#!/usr/bin/env python3
"""Fill a semantic model saved as TMDL with invented data that behaves like real data.

    python make_fake_data.py generate PATH/TO/Name.SemanticModel --out synthetic [--seed 42]
           [--fact-rows 20000] [--dim-rows 200] [--start 2025-01-01] [--end 2026-12-31] [--dip 2026-03]
    python make_fake_data.py check PATH/TO/Name.SemanticModel synthetic

generate writes one CSV per table (dimensions first, then facts), plus SYNTHETIC-DATA.md and a
generator/ folder holding this script and the exact arguments, so the same data can be made again.
check    reads the CSVs back and reports, per relationship, how many fact keys have no matching
         dimension row (must be zero), and how skewed and how spread over time the facts are.

What the data has on purpose: every key resolves; a few customers and products dominate; dates carry
a trend, a weekly rhythm, a season and an optional dip; amounts sit in bands; a few blanks, one long
name and one outlier. Every name is built from made-up syllables and every email ends in
example.invalid. Nothing is read from any real source. Same seed, same files.

Standard library only (uses tmdl_reader.py from this folder).
"""
from __future__ import annotations

import argparse
import csv
import datetime as dt
import json
import math
import random
import shutil
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from tmdl_reader import classify_tables, load_model  # noqa: E402

SYL = ["ra", "vel", "mor", "ti", "ka", "lun", "es", "dor", "fi", "na", "bel", "os", "tri", "ven", "ul", "sar", "ne", "pho", "qui", "zan", "el", "mi", "tor", "ya"]
LOW_CARD = ("category", "segment", "region", "country", "brand", "type", "status", "band", "channel", "format", "city", "tier", "group", "class")
QTY = ("qty", "quantity", "units", "count", "onhand", "on hand")
MONEY = ("price", "amount", "revenue", "sales", "value", "cost", "salary", "budget", "target", "fee")
RATE = ("discount", "rate", "percent", "pct", "share", "margin %")


def word(rng: random.Random, parts: int = 2) -> str:
    return "".join(rng.choice(SYL) for _ in range(parts)).capitalize()


def is_int(t: str) -> bool:
    return t.lower() in ("int64", "integer", "whole number")


def is_num(t: str) -> bool:
    return t.lower() in ("decimal", "double", "currency", "fixed decimal number", "decimal number")


def is_date(t: str) -> bool:
    return t.lower() in ("datetime", "date")


def plan(model: dict) -> tuple[list[dict], dict, dict]:
    """Order tables parents-first; map (table, column) -> parent (table, column) and the reverse."""
    fk = {(r["from_table"], r["from_column"]): (r["to_table"], r["to_column"]) for r in model["relationships"]}
    pk = set(fk.values())
    tables = {t["name"]: t for t in model["tables"] if not t["calculation_group"]}
    done, order = set(), []
    while len(order) < len(tables):
        ready = [n for n in tables if n not in done and all(p[0] in done or p[0] == n or p[0] not in tables for (t, _), p in fk.items() if t == n)]
        if not ready:                      # a cycle: take what is left as it comes
            ready = [n for n in tables if n not in done]
        for n in ready:
            done.add(n); order.append(tables[n])
    return order, fk, pk


def generate(model: dict, args) -> dict:
    rng = random.Random(args.seed)
    kinds = classify_tables(model)
    order, fk, pk = plan(model)
    start, end = dt.date.fromisoformat(args.start), dt.date.fromisoformat(args.end)
    days = [start + dt.timedelta(d) for d in range((end - start).days + 1)]
    dip = tuple(int(x) for x in args.dip.split("-")) if args.dip else None

    def day_weight(d: dt.date) -> float:
        w = 1 + 0.35 * (d - start).days / max(len(days), 1)              # trend
        w *= (1.0, 1.05, 1.1, 1.1, 1.3, 0.7, 0.45)[d.weekday()]         # weekly rhythm
        w *= 1 + 0.3 * math.cos((d.timetuple().tm_yday - 345) / 365 * 2 * math.pi)   # season, peaking in December
        if dip and (d.year, d.month) == dip:
            w *= 0.45
        return w

    weights_by_day = [day_weight(d) for d in days]
    data: dict[str, list[dict]] = {}
    keys: dict[tuple[str, str], list] = {}
    key_weights: dict[tuple[str, str], list[float]] = {}
    pools: dict[tuple[str, str], list[str]] = {}
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    counts = {}

    for t in order:
        name, kind = t["name"], kinds[t["name"]]
        cols = [c for c in t["columns"] if not c["expression"]]
        date_table = kind == "date" or (t["data_category"] == "Time")
        n = len(days) if date_table else (args.fact_rows if kind == "fact" else min(args.dim_rows, 12) if any(k in name.lower() for k in ("region", "country", "segment", "category")) else args.dim_rows)
        rows = []
        parent_price: dict = {}
        for i in range(n):
            row, base_price = {}, None
            for c in cols:
                cname, low, ctype, ref = c["name"], c["name"].lower(), c["data_type"], (name, c["name"])
                if date_table and is_date(ctype):
                    v = days[i].isoformat()
                elif date_table and "year" in low:
                    v = days[i].year
                elif date_table and "month" in low and is_int(ctype):
                    v = days[i].month
                elif date_table and "month" in low:
                    v = days[i].strftime("%Y-%m")
                elif date_table and ("weekday" in low or "day name" in low):
                    v = days[i].strftime("%A")
                elif ref in fk and fk[ref] in keys:
                    parent = fk[ref]
                    if is_date(ctype) and parent in keys and len(keys[parent]) == len(days):
                        v = rng.choices(keys[parent], weights=weights_by_day)[0]
                    else:
                        v = rng.choices(keys[parent], weights=key_weights[parent])[0]
                    if base_price is None and parent in parent_price:
                        base_price = parent_price[parent].get(v)
                elif ref in pk or c["key"]:
                    v = i + 1 if is_int(ctype) else f"{name[:1].upper()}{i + 1:05d}"
                elif is_int(ctype):
                    if any(k in low for k in QTY):
                        v = min(1 + int(rng.expovariate(0.9)), 12)
                    elif "year" in low:
                        v = rng.choice([start.year, end.year])
                    elif low.endswith("id") or low.endswith("key"):
                        v = i + 1
                    else:
                        v = rng.randint(1, 1000)
                elif is_num(ctype):
                    if any(k in low for k in RATE):
                        v = rng.choice([0, 0, 0, 0, 0.05, 0.1, 0.15, 0.25])
                    elif "cost" in low:
                        v = round((base_price or rng.uniform(8, 300)) * rng.uniform(0.55, 0.8), 2)
                    elif any(k in low for k in MONEY):
                        v = round(base_price * rng.uniform(0.97, 1.03), 2) if base_price else round(rng.choice([9, 19, 29, 49, 89, 149, 299]) * rng.uniform(0.9, 1.1), 2)
                    else:
                        v = round(rng.uniform(10, 500), 2)
                elif is_date(ctype):
                    v = (start - dt.timedelta(rng.randint(0, 900))).isoformat() if "join" in low or "open" in low or "birth" in low else rng.choices(days, weights=weights_by_day)[0].isoformat()
                elif ctype.lower() == "boolean":
                    v = rng.random() < 0.8
                elif "email" in low:
                    v = f"{word(rng).lower()}.{word(rng).lower()}{i}@example.invalid"
                elif any(k in low for k in LOW_CARD):
                    pool = pools.setdefault(ref, [word(rng, rng.choice([2, 3])) for _ in range(rng.randint(4, 9))])
                    v = pool[min(int(rng.expovariate(0.6)), len(pool) - 1)]
                elif "name" in low and any(k in name.lower() for k in ("customer", "employee", "person", "contact", "rep")):
                    v = f"{word(rng)} {word(rng, 3)}"
                else:
                    v = f"{word(rng)} {word(rng)}"
                row[cname] = v
            rows.append(row)
            for c in cols:                 # remember a price per dimension row so facts sit in bands
                if is_num(c["data_type"]) and any(k in c["name"].lower() for k in ("price",)):
                    for kc in cols:
                        if (name, kc["name"]) in pk or kc["key"]:
                            parent_price.setdefault((name, kc["name"]), {})[row[kc["name"]]] = row[c["name"]]
        if rows and kind != "date":        # mess on purpose
            text_cols = [c["name"] for c in cols if c["data_type"].lower() == "string" and (name, c["name"]) not in pk and (name, c["name"]) not in fk and not c["key"]]
            num_cols = [c["name"] for c in cols if is_num(c["data_type"]) and any(k in c["name"].lower() for k in MONEY)]
            if text_cols:
                for _ in range(max(1, n // 200)):
                    rows[rng.randrange(n)][rng.choice(text_cols)] = ""
                rows[rng.randrange(n)][text_cols[0]] = " ".join(word(rng, 3) for _ in range(9))
            if num_cols and kind == "fact":
                r = rows[rng.randrange(n)]
                r[num_cols[0]] = round(float(r[num_cols[0]] or 1) * 40, 2)
        for c in cols:                     # publish keys, with a skewed popularity for whoever points here
            ref = (name, c["name"])
            if ref in pk or c["key"]:
                keys[ref] = [r[c["name"]] for r in rows]
                ranks = list(range(1, len(rows) + 1)); rng.shuffle(ranks)
                key_weights[ref] = [1 / (k ** 0.9) for k in ranks]
        data[name] = rows
        counts[name] = len(rows)
        with (out / f"{name}.csv").open("w", newline="", encoding="utf-8") as fh:
            w = csv.DictWriter(fh, fieldnames=[c["name"] for c in cols], lineterminator="\n")
            w.writeheader(); w.writerows(rows)

    settings = {"model": model["name"], "seed": args.seed, "fact_rows": args.fact_rows, "dim_rows": args.dim_rows, "start": args.start, "end": args.end, "dip": args.dip, "rows": counts}
    gen = out / "generator"
    gen.mkdir(exist_ok=True)
    for f in ("make_fake_data.py", "tmdl_reader.py"):
        shutil.copyfile(Path(__file__).resolve().parent / f, gen / f)
    (gen / "settings.json").write_text(json.dumps(settings, indent=2) + "\n", encoding="utf-8")
    story = f" Sales dip built in for {args.dip}." if args.dip else ""
    (out / "SYNTHETIC-DATA.md").write_text(
        f"# SYNTHETIC DATA - not real\n\nInvented data for the {model['name']} model. Every name, email and number is made up; nothing came from a real system.\n"
        f"Seed {args.seed}; dates {args.start} to {args.end}.{story}\n\n" + "\n".join(f"- {k}: {v} rows" for k, v in counts.items()) +
        "\n\nTo make it again: `python generator/make_fake_data.py generate <model folder> --out <folder>` with the values in generator/settings.json.\n"
        "Watermark any report built on this data, and put \"Synthetic data\" in the table descriptions.\n", encoding="utf-8")
    return settings


def check(model: dict, folder: Path) -> int:
    tables = {}
    for t in model["tables"]:
        f = folder / f"{t['name']}.csv"
        if f.is_file():
            with f.open(encoding="utf-8", newline="") as fh:
                tables[t["name"]] = list(csv.DictReader(fh))
    missing = [t["name"] for t in model["tables"] if t["name"] not in tables and not t["calculation_group"]]
    bad = 0
    print(f"Tables with data: {len(tables)} of {len(model['tables'])}" + (f" (no file for: {', '.join(missing)})" if missing else ""))
    print("Relationship                                   fact rows  orphan keys  top 10% of keys hold")
    for r in model["relationships"]:
        child, parent = tables.get(r["from_table"]), tables.get(r["to_table"])
        if child is None or parent is None:
            print(f"{r['from_table']}[{r['from_column']}] -> {r['to_table']}[{r['to_column']}]: not checked (missing file)"); bad += 1
            continue
        parent_keys = {p[r["to_column"]] for p in parent}
        values = [c[r["from_column"]] for c in child]
        orphans = sum(1 for v in values if v not in parent_keys)
        freq: dict[str, int] = {}
        for v in values:
            freq[v] = freq.get(v, 0) + 1
        top = sorted(freq.values(), reverse=True)[: max(1, len(parent_keys) // 10)]
        share = 100 * sum(top) / max(len(values), 1)
        bad += orphans > 0
        label = f"{r['from_table']}[{r['from_column']}] -> {r['to_table']}[{r['to_column']}]"
        print(f"{label:<46} {len(values):>9}  {orphans:>11}  {share:>5.0f}% of rows")
    for name, rows in tables.items():
        blanks = sum(1 for r in rows for v in r.values() if v == "")
        if blanks:
            print(f"{name}: {blanks} blank cells left in on purpose")
    marker = folder / "SYNTHETIC-DATA.md"
    print("Labelled synthetic: " + ("yes" if marker.is_file() else "NO - SYNTHETIC-DATA.md is missing"))
    print("Generator saved with its seed: " + ("yes" if (folder / "generator" / "settings.json").is_file() else "NO"))
    print("RESULT: " + ("every key resolves" if not bad else f"{bad} relationship(s) with orphan keys or missing files"))
    return 1 if bad else 0


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = parser.add_subparsers(dest="cmd", required=True)
    g = sub.add_parser("generate"); g.add_argument("model", type=Path); g.add_argument("--out", required=True)
    g.add_argument("--seed", type=int, default=42); g.add_argument("--fact-rows", type=int, default=20000); g.add_argument("--dim-rows", type=int, default=200)
    g.add_argument("--start", default="2025-01-01"); g.add_argument("--end", default="2026-12-31"); g.add_argument("--dip", default="", help="YYYY-MM with visibly lower volume")
    c = sub.add_parser("check"); c.add_argument("model", type=Path); c.add_argument("folder", type=Path)
    args = parser.parse_args()
    model = load_model(args.model)
    if args.cmd == "check":
        return check(model, args.folder)
    marker = Path(args.out) / "SYNTHETIC-DATA.md"
    if Path(args.out).exists() and any(Path(args.out).iterdir()) and not marker.is_file():
        raise SystemExit(f"{args.out} holds files that were not made by this script. Choose an empty folder so synthetic and real data never mix.")
    s = generate(model, args)
    print(f"Wrote {sum(s['rows'].values())} rows across {len(s['rows'])} tables to {args.out} (seed {s['seed']}): " + ", ".join(f"{k} {v}" for k, v in s["rows"].items()))
    return check(model, Path(args.out))


if __name__ == "__main__":
    sys.exit(main())
