#!/usr/bin/env python3
"""Check a documented notebook against the notebook-documenter structure.

    python check_notebook_docs.py DOCUMENTED.ipynb [--original ORIGINAL.ipynb] [--allow-tidy] [--json]

Checks:
  1. Exactly one H1, and it is in the first cell.
  2. A header block near the top naming Purpose, Reads and Writes.
  3. No heading deeper than H3.
  4. Every code cell that defines a function has a markdown cell directly above it.
  5. With --original: the code is unchanged. By default the code cells must be
     the same cells in the same order (trailing whitespace ignored). With
     --allow-tidy, lines may move between cells (imports gathered at the top,
     parameters in one cell) but any added, removed or edited line is reported.

Exits 0 when every check passes, 1 otherwise. Standard library only.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from collections import Counter
from pathlib import Path

HEADING = re.compile(r"^(#{1,6})\s+\S", re.M)
FENCE = re.compile(r"```.*?```", re.S)
DEF = re.compile(r"^\s*(async\s+)?def\s+\w+\s*\(", re.M)


def load_cells(path: Path) -> list[dict]:
    nb = json.loads(path.read_text(encoding="utf-8"))
    cells = []
    for cell in nb.get("cells", []):
        src = cell.get("source", "")
        if isinstance(src, list):
            src = "".join(src)
        cells.append({"type": cell.get("cell_type"), "source": src})
    return cells


def headings(markdown: str) -> list[int]:
    """Heading levels in a markdown cell, ignoring fenced code blocks."""
    return [len(m.group(1)) for m in HEADING.finditer(FENCE.sub("", markdown))]


def code_lines(cells: list[dict]) -> Counter:
    lines: Counter = Counter()
    for cell in cells:
        if cell["type"] != "code":
            continue
        for line in cell["source"].splitlines():
            stripped = line.strip()
            if stripped and not stripped.startswith("#"):
                lines[stripped] += 1
    return lines


def code_cells(cells: list[dict]) -> list[str]:
    return ["\n".join(line.rstrip() for line in c["source"].strip().splitlines()) for c in cells if c["type"] == "code"]


def check(doc: list[dict], original: list[dict] | None, allow_tidy: bool = False) -> list[dict]:
    results = []

    def add(name: str, passed: bool, detail: str) -> None:
        results.append({"check": name, "passed": passed, "detail": detail})

    md = [(i, c) for i, c in enumerate(doc) if c["type"] == "markdown"]
    levels = [(i, lvl) for i, c in md for lvl in headings(c["source"])]

    h1 = [i for i, lvl in levels if lvl == 1]
    add(
        "one-h1-at-top",
        len(h1) == 1 and h1[0] == 0,
        f"{len(h1)} H1 heading(s); first in cell {h1[0] if h1 else 'none'} (expected exactly one, in cell 0)",
    )

    top = "\n".join(c["source"] for _, c in md[:3])
    missing = [k for k in ("Purpose", "Reads", "Writes") if not re.search(rf"\*\*{k}:?\*\*", top)]
    add("header-block", not missing, "header block complete" if not missing else f"missing: {', '.join(missing)}")

    deep = [(i, lvl) for i, lvl in levels if lvl > 3]
    add("max-depth-h3", not deep, "no heading deeper than H3" if not deep else f"deeper headings in cells {sorted({i for i, _ in deep})}")

    bare = [
        i
        for i, c in enumerate(doc)
        if c["type"] == "code" and DEF.search(c["source"]) and (i == 0 or doc[i - 1]["type"] != "markdown")
    ]
    add("functions-explained", not bare, "every function has a markdown cell above it" if not bare else f"no markdown above code cells {bare}")

    if original is not None:
        before, after = code_lines(original), code_lines(doc)
        removed = list((before - after).elements())
        added = list((after - before).elements())
        lines_same = not removed and not added
        cells_before, cells_after = code_cells(original), code_cells(doc)
        if not lines_same:
            add("code-unchanged", False,
                f"{len(removed)} line(s) removed or edited, {len(added)} added. Removed: {removed[:5]} Added: {added[:5]}")
        elif allow_tidy:
            moved = "" if cells_before == cells_after else " (lines moved between cells, allowed by --allow-tidy)"
            add("code-unchanged", True, "code lines identical" + moved)
        elif cells_before == cells_after:
            add("code-unchanged", True, f"all {len(cells_after)} code cells identical and in the same order")
        else:
            first = next((i for i, (a, b) in enumerate(zip(cells_before, cells_after)) if a != b), min(len(cells_before), len(cells_after)))
            add("code-unchanged", False,
                f"every code line is still present, but the cells differ: {len(cells_before)} code cells before, {len(cells_after)} after; "
                f"first difference at code cell {first}. Lines were moved, merged or split. Restore the original cells, "
                f"or pass --allow-tidy if the person asked for the code to be tidied.")

    return results


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("documented", type=Path)
    parser.add_argument("--original", type=Path)
    parser.add_argument("--allow-tidy", action="store_true", help="accept code lines that moved between cells")
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args()

    doc = load_cells(args.documented)
    original = load_cells(args.original) if args.original else None
    results = check(doc, original, args.allow_tidy)
    ok = all(r["passed"] for r in results)

    if args.json:
        print(json.dumps({"passed": ok, "checks": results}, indent=2))
    else:
        for r in results:
            print(("PASS " if r["passed"] else "FAIL ") + r["check"] + ": " + r["detail"])
        print("All checks passed." if ok else "Some checks failed.")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
