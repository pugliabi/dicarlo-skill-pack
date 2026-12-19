#!/usr/bin/env python3
"""Test a Power BI report saved as project files against a written standards file.

    python check_report_standards.py PATH/TO/Name.Report STANDARDS.yaml [--json]

Reads the report's definition (pages/<page>/page.json and
pages/<page>/visuals/<visual>/visual.json) and evaluates each rule in the
standards file. Every rule is reported as PASS, FAIL or Not checked, and every
failure names the page, the visual and the value found.

Rules understood (see assets/report-standards.yaml for the file layout):
  page.size, page.max_visuals,
  text.min_font_size, text.title_required (with text.title_exempt_types),
  accessibility.alt_text_required, accessibility.tab_order_set,
  theme.no_visual_level_colours, theme.no_visual_level_fonts,
  naming.page_names_not_default, naming.visual_names_not_default
Any other rule in the file is listed under "Not checked" so it cannot pass by silence.

A colour or font counts as set on the visual only when it is a literal value.
A theme colour reference, or a colour driven by a measure or a rule
(conditional formatting), is not an override and is not flagged.

It reads files only and changes nothing. Exit code 0 when no rule fails, 1 otherwise.
Needs PyYAML for a .yaml standards file (a .json file needs nothing extra).
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

HEX = re.compile(r"^'?#(?:[0-9A-Fa-f]{6}|[0-9A-Fa-f]{8}|[0-9A-Fa-f]{3})'?$")
NUM = re.compile(r"^'?(-?\d+(?:\.\d+)?)[DL]?'?$")
DEFAULT_PAGE = re.compile(r"^(Page|Duplicate of Page|Seite|Página)\s*\d+$", re.I)
DEFAULT_VISUAL = re.compile(r"^[0-9a-f]{16,}$")
DYNAMIC = ("Measure", "FillRule", "Conditional", "Aggregation", "Column", "ThemeDataColor")


def load_standards(path: Path) -> dict:
    text = path.read_text(encoding="utf-8")
    if path.suffix.lower() == ".json":
        return json.loads(text)
    try:
        import yaml
    except ImportError:
        sys.exit("A .yaml standards file needs PyYAML (pip install pyyaml), or save the standards as .json.")
    return yaml.safe_load(text) or {}


def load(path: Path):
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return None


def literals(node, key_path=()):
    """Yield (key path, literal value) for every Literal under node, skipping dynamic expressions."""
    if isinstance(node, dict):
        lit = node.get("Literal")
        if isinstance(lit, dict) and "Value" in lit:
            yield key_path, str(lit["Value"])
        for k, v in node.items():
            if k in DYNAMIC:
                continue
            yield from literals(v, key_path + (k,))
    elif isinstance(node, list):
        for item in node:
            yield from literals(item, key_path)


def first_literal(node):
    for _, value in literals(node):
        return value.strip("'")
    return None


def prop(objects: dict | None, obj: str, name: str):
    for entry in (objects or {}).get(obj, []) or []:
        p = (entry.get("properties") or {}).get(name)
        if p is not None:
            return p
    return None


def read_report(report: Path) -> list[dict]:
    pages_dir = report / "definition" / "pages"
    order = (load(pages_dir / "pages.json") or {}).get("pageOrder", [])
    dirs = sorted((p for p in pages_dir.iterdir() if p.is_dir()), key=lambda p: order.index(p.name) if p.name in order else 999) if pages_dir.is_dir() else []
    pages = []
    for d in dirs:
        page = load(d / "page.json") or {}
        visuals = []
        for vf in sorted(d.glob("visuals/*/visual.json")):
            data = load(vf) or {}
            visual = data.get("visual", {})
            container = data.get("visualContainerObjects") or visual.get("visualContainerObjects") or {}
            title_text = first_literal(prop(container, "title", "text"))
            title_show = first_literal(prop(container, "title", "show"))
            visuals.append({
                "name": data.get("name", vf.parent.name), "type": visual.get("visualType", ""),
                "label": title_text or data.get("name", vf.parent.name),
                "title": title_text if (title_show or "true").lower() != "false" else None,
                "alt": first_literal(prop(container, "general", "altText")),
                "tab_order": (data.get("position") or {}).get("tabOrder"),
                "literals": list(literals({"objects": visual.get("objects"), "container": container})),
            })
        pages.append({"name": page.get("displayName", d.name), "width": page.get("width"), "height": page.get("height"), "visuals": visuals})
    return pages


def evaluate(pages: list[dict], std: dict) -> list[dict]:
    results: list[dict] = []
    known = set()

    def rule(name, failures, passed_text):
        known.add(name)
        results.append({"rule": name, "status": "FAIL" if failures else "PASS", "detail": failures or [passed_text]})

    def on(section, key, default=None):
        return (std.get(section) or {}).get(key, default)

    every = [(p, v) for p in pages for v in p["visuals"]]

    size = on("page", "size")
    if size:
        rule("page.size", [f"{p['name']}: {p['width']}x{p['height']} (required {size[0]}x{size[1]})" for p in pages if [p["width"], p["height"]] != list(size)],
             f"{len(pages)} page(s) at {size[0]}x{size[1]}")
    mx = on("page", "max_visuals")
    if mx:
        rule("page.max_visuals", [f"{p['name']}: {len(p['visuals'])} visuals (maximum {mx})" for p in pages if len(p["visuals"]) > mx], f"no page has more than {mx} visuals")
    mn = on("text", "min_font_size")
    if mn:
        fails = []
        for p, v in every:
            for path, value in v["literals"]:
                m = NUM.match(value)
                if path and "fontsize" in path[-2 if path[-1] == "expr" else -1].lower() and m and float(m.group(1)) < mn:
                    fails.append(f"{p['name']} / {v['label']}: {m.group(1)}pt in {'.'.join(k for k in path if k not in ('objects', 'properties', 'expr'))} (minimum {mn})")
        rule("text.min_font_size", fails, f"no text smaller than {mn}pt")
    if on("text", "title_required"):
        exempt = {t.lower() for t in on("text", "title_exempt_types", ["textbox", "shape", "image", "slicer", "actionButton"])}
        rule("text.title_required", [f"{p['name']} / {v['name']} ({v['type']}): no title" for p, v in every if v["type"].lower() not in exempt and not v["title"]], "every data visual has a title")
    if on("accessibility", "alt_text_required"):
        rule("accessibility.alt_text_required", [f"{p['name']} / {v['label']} ({v['type']}): no alt text" for p, v in every if not v["alt"]], "every visual has alt text")
    if on("accessibility", "tab_order_set"):
        fails = []
        for p in pages:
            missing = [v["label"] for v in p["visuals"] if v["tab_order"] is None]
            orders = [v["tab_order"] for v in p["visuals"] if v["tab_order"] is not None]
            if missing:
                fails.append(f"{p['name']}: no tab order on {missing}")
            if len(orders) != len(set(orders)):
                fails.append(f"{p['name']}: duplicate tab order values {sorted(orders)}")
        rule("accessibility.tab_order_set", fails, "every visual has a distinct tab order")
    if on("theme", "no_visual_level_colours"):
        fails = []
        for p, v in every:
            for path, value in v["literals"]:
                if HEX.match(value):
                    fails.append(f"{p['name']} / {v['label']}: {value.strip(chr(39))} set on the visual ({'.'.join(k for k in path if k not in ('objects', 'properties', 'expr', 'solid', 'color'))})")
        rule("theme.no_visual_level_colours", fails, "no literal colour on any visual")
    if on("theme", "no_visual_level_fonts"):
        fails = []
        for p, v in every:
            for path, value in v["literals"]:
                if any("fontfamily" in k.lower() for k in path):
                    fails.append(f"{p['name']} / {v['label']}: font {value} set on the visual")
        rule("theme.no_visual_level_fonts", fails, "no literal font on any visual")
    if on("naming", "page_names_not_default"):
        rule("naming.page_names_not_default", [f"{p['name']}: default page name" for p in pages if DEFAULT_PAGE.match(p["name"] or "")], "no default page names")
    if on("naming", "visual_names_not_default"):
        rule("naming.visual_names_not_default", [f"{p['name']} / {v['name']}: default visual name" for p, v in every if DEFAULT_VISUAL.match(v["name"])], "no default visual names")

    for section, rules in std.items():
        if not isinstance(rules, dict):
            continue
        for key, value in rules.items():
            name = f"{section}.{key}"
            if name in known or key == "title_exempt_types":
                continue
            if value is False:
                results.append({"rule": name, "status": "Not checked", "detail": ["disabled in the standards file"]})
            else:
                results.append({"rule": name, "status": "Not checked", "detail": ["this script has no test for it; check by hand or add one"]})
    return results


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("report", type=Path)
    parser.add_argument("standards", type=Path)
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args()

    pages = read_report(args.report)
    if not pages:
        print(f"No pages found under {args.report}/definition/pages. Is this a report saved as project files?")
        return 1
    results = evaluate(pages, load_standards(args.standards))
    failed = [r for r in results if r["status"] == "FAIL"]
    judged = [r for r in results if r["status"] != "Not checked"]
    if args.json:
        print(json.dumps({"report": args.report.name, "result": "FAIL" if failed else "PASS", "rules": results}, indent=2))
        return 1 if failed else 0
    unchecked = len(results) - len(judged)
    print(f"Report: {args.report.name}     Standards: {args.standards.name}     Result: {'FAIL' if failed else 'PASS'} "
          f"({len(failed)} of {len(judged)} tested rules failed; {unchecked} not checked by this script)")
    missing = [n for n in ("definition.pbir", "definition/report.json") if not (args.report / n).is_file()]
    if missing:
        print(f"Note: {', '.join(missing)} not found. The folder is not a complete report project, and report-level settings (filters, theme) cannot be tested.")
    print()
    for r in results:
        if r["status"] == "FAIL":
            for line in r["detail"]:
                print(f"FAIL  {r['rule']:<34} {line}")
    for r in results:
        if r["status"] == "PASS":
            print(f"PASS  {r['rule']:<34} {r['detail'][0]}")
    for r in results:
        if r["status"] == "Not checked":
            print(f"Not checked: {r['rule']} ({r['detail'][0]})")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
