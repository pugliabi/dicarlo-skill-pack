#!/usr/bin/env python3
"""Check a paginated report definition (.rdl) for the layout defects that
cause blank pages and reports that cannot run unattended.

    python check_rdl.py REPORT.rdl [--json]

Checks:
  1. The file is well-formed XML with a Report root element.
  2. Width rule: body width + left margin + right margin <= page width.
     This is the usual cause of a blank page after every page.
  3. Every report parameter has a default value.
  4. Every dataset has a query (CommandText).
  5. Advisory: a table header row is set to repeat on each page.
  6. Advisory: a page number appears in the page header or footer.
  7. Advisory: placeholder or example text from the bundled skeleton is still in the file.

Checks 1 to 4 decide the exit code (0 pass, 1 fail). Checks 5 to 7 are
warnings. This script checks layout arithmetic and completeness. It does not
validate the file against the RDL schema and cannot tell you how the report
renders: publish and export it to confirm page count.

Standard library only.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

UNITS_IN = {"in": 1.0, "cm": 1 / 2.54, "mm": 1 / 25.4, "pt": 1 / 72, "pc": 1 / 6}
SIZE = re.compile(r"^\s*([0-9]*\.?[0-9]+)\s*(in|cm|mm|pt|pc)\s*$", re.I)


def local(tag: str) -> str:
    return tag.rsplit("}", 1)[-1]


def find_all(root: ET.Element, name: str) -> list[ET.Element]:
    return [e for e in root.iter() if local(e.tag) == name]


def child(parent: ET.Element | None, name: str) -> ET.Element | None:
    if parent is None:
        return None
    for e in parent:
        if local(e.tag) == name:
            return e
    return None


def inches(text: str | None) -> float | None:
    if not text:
        return None
    m = SIZE.match(text)
    return float(m.group(1)) * UNITS_IN[m.group(2).lower()] if m else None


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("rdl", type=Path)
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args()

    checks: list[dict] = []
    warnings: list[str] = []

    def add(name: str, passed: bool, detail: str) -> None:
        checks.append({"check": name, "passed": passed, "detail": detail})

    try:
        root = ET.parse(args.rdl).getroot()
    except ET.ParseError as exc:
        add("well-formed", False, f"not well-formed XML: {exc}")
        root = None

    if root is not None:
        add("well-formed", local(root.tag) == "Report", f"root element is {local(root.tag)}")

        # RDL 2016 keeps Width and Page under ReportSection; older schemas keep them under Report.
        sections = find_all(root, "ReportSection") or [root]
        for n, section in enumerate(sections, start=1):
            page = child(section, "Page")
            width = inches((child(section, "Width").text if child(section, "Width") is not None else None))
            page_width = inches(child(page, "PageWidth").text if child(page, "PageWidth") is not None else None) or 8.5
            left = inches(child(page, "LeftMargin").text if child(page, "LeftMargin") is not None else None) or 0.0
            right = inches(child(page, "RightMargin").text if child(page, "RightMargin") is not None else None) or 0.0
            label = "width-rule" if len(sections) == 1 else f"width-rule-section-{n}"
            if width is None:
                add(label, False, "no body Width found")
            else:
                total = width + left + right
                add(
                    label,
                    total <= page_width + 1e-6,
                    f"body {width:.3f}in + left {left:.3f}in + right {right:.3f}in = {total:.3f}in; page {page_width:.3f}in",
                )

        params = find_all(root, "ReportParameter")
        no_default = [p.get("Name", "?") for p in params if child(p, "DefaultValue") is None]
        add(
            "parameter-defaults",
            not no_default,
            f"{len(params)} parameter(s), all with defaults" if not no_default else f"no default: {no_default}",
        )

        datasets = find_all(root, "DataSet")
        empty = [d.get("Name", "?") for d in datasets
                 if not any((e.text or "").strip() for e in d.iter() if local(e.tag) == "CommandText")]
        add(
            "dataset-queries",
            bool(datasets) and not empty,
            f"{len(datasets)} dataset(s), all with a query" if datasets and not empty
            else ("no datasets" if not datasets else f"no query: {empty}"),
        )

        if find_all(root, "Tablix") and not any((e.text or "").strip().lower() == "true" for e in find_all(root, "RepeatOnNewPage")):
            warnings.append("no table header row is set to repeat on each page (RepeatOnNewPage)")
        xml_text = args.rdl.read_text(encoding="utf-8", errors="replace")
        leftovers = [p for p in ("WORKSPACE NAME", "SEMANTIC MODEL NAME", "DEFAULT CLIENT NAME", "REPORT TITLE", "'Client'[Client Name]", "[Billed Amount]") if p in xml_text]
        if leftovers:
            warnings.append(f"placeholder or example text from the skeleton is still in the file: {leftovers}")
        if "Globals!PageNumber" not in xml_text:
            warnings.append("no page number found (Globals!PageNumber) in a header or footer")

    passed = all(c["passed"] for c in checks)
    if args.json:
        print(json.dumps({"passed": passed, "checks": checks, "warnings": warnings}, indent=2))
    else:
        for c in checks:
            print(("PASS " if c["passed"] else "FAIL ") + c["check"] + ": " + c["detail"])
        for w in warnings:
            print("WARN " + w)
        print("Layout checks passed. Publish and export to confirm rendering." if passed else "Layout checks failed.")
    return 0 if passed else 1


if __name__ == "__main__":
    sys.exit(main())
