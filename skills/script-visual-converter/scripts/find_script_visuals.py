#!/usr/bin/env python3
"""Find every R and Python script visual in Power BI reports saved as project files.

    python find_script_visuals.py PATH/TO/FOLDER [--json] [--scripts-to DIR]

Walks the folder for visual.json files whose visual type is a script visual
(R: scriptVisual, Python: pythonVisual) and prints one row per visual:
report, page, visual name, language, the fields bound to it, the libraries the
script loads, and signs that it computes something and does not only draw
(model fitting, clustering, forecasting, correlation, sampling or randomness).

With --scripts-to, each script is also saved as its own file so it can be read
and compared with its replacement. The output is the start of the migration
table: every script visual in scope, converted or not.

It reads the reports and changes nothing in them. Standard library only.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

LANGUAGE = {"scriptvisual": "R", "pythonvisual": "Python"}
COMPUTES = {
    "fits a model": r"\b(lm|glm|loess|nls|LinearRegression|LogisticRegression|polyfit|curve_fit|statsmodels|ols)\b",
    "clusters": r"\b(kmeans|KMeans|hclust|DBSCAN|AgglomerativeClustering)\b",
    "forecasts": r"\b(forecast|auto\.arima|arima|ARIMA|prophet|Prophet|ExponentialSmoothing|ets)\b",
    "correlation or summary statistics": r"\b(cor|corr|corrcoef|pearsonr|t\.test|ttest_ind|anova|aov)\b",
    "uses randomness or sampling": r"\b(sample|set\.seed|random_state|np\.random|rnorm|runif|shuffle)\b",
}
SEEDED = re.compile(r"set\.seed\s*\(|random_state\s*=\s*\d|np\.random\.seed\s*\(|random\.seed\s*\(")
LIBS = re.compile(r"^\s*(?:library|require)\(\s*([\w.]+)|^\s*(?:import|from)\s+([\w.]+)", re.M)


def load(path: Path):
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return None


def fields_of(node, out: list[str]) -> None:
    if isinstance(node, dict):
        for kind in ("Measure", "Column", "Aggregation"):
            inner = node.get(kind)
            if isinstance(inner, dict) and inner.get("Property"):
                entity = (inner.get("Expression") or {}).get("SourceRef", {}).get("Entity", "")
                name = f"{entity}.{inner['Property']}" if entity else inner["Property"]
                if name not in out:
                    out.append(name)
        for v in node.values():
            fields_of(v, out)
    elif isinstance(node, list):
        for item in node:
            fields_of(item, out)


def script_text(visual: dict) -> str:
    for entry in (visual.get("objects") or {}).get("script", []) or []:
        src = (entry.get("properties") or {}).get("source")
        lit = ((src or {}).get("expr") or {}).get("Literal", {}).get("Value")
        if isinstance(lit, str):
            text = lit[1:-1] if lit.startswith("'") and lit.endswith("'") else lit
            return text.replace("''", "'")
    return ""


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("folder", type=Path)
    parser.add_argument("--json", action="store_true")
    parser.add_argument("--scripts-to", type=Path)
    args = parser.parse_args()

    rows = []
    for vf in sorted(args.folder.rglob("visual.json")):
        data = load(vf) or {}
        visual = data.get("visual", {})
        language = LANGUAGE.get(str(visual.get("visualType", "")).lower())
        if not language:
            continue
        script = script_text(visual)
        fields: list[str] = []
        fields_of(visual.get("query", {}), fields)
        page_dir = vf.parent.parent.parent
        page = (load(page_dir / "page.json") or {}).get("displayName", page_dir.name)
        report = next((p.name for p in vf.parents if p.name.endswith(".Report")), "")
        computes = [label for label, pattern in COMPUTES.items() if re.search(pattern, script)]
        # k-means starts from random centres, so it is random even when the script never says so.
        is_random = "uses randomness or sampling" in computes or re.search(r"\b(kmeans|KMeans)\b", script)
        random_unseeded = bool(is_random) and not SEEDED.search(script)
        libs = sorted({a or b for a, b in LIBS.findall(script)})
        row = {"report": report, "page": page, "visual": data.get("name", vf.parent.name), "language": language,
               "fields": fields, "libraries": libs, "computes": computes, "random_without_seed": random_unseeded,
               "script_lines": len(script.splitlines()), "file": str(vf.relative_to(args.folder)), "script": script}
        rows.append(row)
        if args.scripts_to:
            args.scripts_to.mkdir(parents=True, exist_ok=True)
            ext = ".R" if language == "R" else ".py"
            safe = re.sub(r"[^\w-]+", "_", f"{report}__{page}__{row['visual']}")
            (args.scripts_to / f"{safe}{ext}").write_text(script, encoding="utf-8")

    if args.json:
        print(json.dumps(rows, indent=2))
        return 0
    if not rows:
        print("No R or Python script visuals found.")
        return 0
    print(f"{len(rows)} script visual(s) found.\n")
    print("Report | Page | Visual | Language | Fields | Libraries | Computes")
    for r in rows:
        computes = "; ".join(r["computes"]) or "nothing found: drawing only?"
        if r["random_without_seed"]:
            computes += " (NO SEED: results change every run)"
        print(f"{r['report']} | {r['page']} | {r['visual']} | {r['language']} | {', '.join(r['fields'])} | {', '.join(r['libraries'])} | {computes}")
    print("\nThe 'Computes' column is a keyword scan to tell you where to look. Read each script before deciding its replacement.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
