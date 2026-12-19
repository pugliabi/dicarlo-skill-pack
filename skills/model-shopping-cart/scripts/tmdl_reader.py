#!/usr/bin/env python3
"""Read a Power BI semantic model saved as TMDL into plain Python data.

    from tmdl_reader import load_model
    model = load_model("Sales.SemanticModel")      # or its definition/ folder

Returns a dict with tables (columns, measures, partitions, hierarchies),
relationships, roles and shared expressions. Every object keeps the file it
came from and the line span it occupies, so a caller can copy an object's
text exactly instead of rewriting it.

It reads structure, not data: a partition's source text is kept only as text.
It reads files only and changes nothing. Standard library only.

This file is shared by several skills. The master copy is
scripts/shared/tmdl_reader.py in the pack; each skill carries its own copy so
it works when installed alone.
"""
from __future__ import annotations

import re
from pathlib import Path

NAME = r"('(?:[^']|'')+'|[^\s=:]+)"
DECL = re.compile(rf"^(table|relationship|role|expression|model|database|measure|column|partition|hierarchy|level|calculationItem|tablePermission|annotation|cultureInfo|perspective)\s+{NAME}\s*(?:=\s?(.*))?$")
DECL_BARE = re.compile(r"^(calculationGroup|model|database|refreshPolicy)\s*$")
PROP = re.compile(r"^([A-Za-z][\w.]*)\s*:\s?(.*)$")
PROP_EXPR = re.compile(r"^([A-Za-z][\w.]*)\s*=\s?(.*)$")
FLAG = re.compile(r"^([A-Za-z][\w.]*)$")
REF = re.compile(rf"^ref\s+(\w+)\s+{NAME}")
COLREF = re.compile(rf"^{NAME}\.{NAME}$")
INLINE_ROWS = re.compile(r"#table\s*\(|Table\.FromRows\s*\(|Table\.FromRecords\s*\(|DATATABLE\s*\(|Binary\.Decompress|^\s*\{\s*\{", re.I | re.M)


def unquote(name: str) -> str:
    name = name.strip()
    return name[1:-1].replace("''", "'") if len(name) > 1 and name.startswith("'") and name.endswith("'") else name


def quote(name: str) -> str:
    return name if re.fullmatch(r"[A-Za-z_][\w]*", name) else "'" + name.replace("'", "''") + "'"


def _depth(raw: str) -> int:
    line = raw.replace("    ", "\t")
    return len(line) - len(line.lstrip("\t"))


def parse_file(path: Path) -> list[dict]:
    """Parse one .tmdl file into a list of top-level objects with nested children."""
    lines = path.read_text(encoding="utf-8-sig", errors="replace").splitlines()
    roots: list[dict] = []
    stack: list[dict] = []           # open objects, outermost first
    pending: list[str] = []          # /// description lines waiting for their object
    pending_start = None
    fence = False                    # inside a ``` expression block
    target = None                    # (object, key) currently collecting expression text

    def close_to(depth: int, upto: int) -> None:
        while stack and stack[-1]["depth"] >= depth:
            stack.pop()["end"] = upto

    for i, raw in enumerate(lines):
        text = raw.strip()
        if fence:
            if target:
                target[0][target[1]] += "\n" + raw.strip("\t")
            if text.endswith("```"):
                fence = False
            continue
        if not text:
            continue
        depth = _depth(raw)
        if text.startswith("///"):
            if not pending:
                pending_start = i
            pending.append(text[3:].strip())
            continue
        # Expression text continues on lines indented two or more levels below its owner.
        if target and depth >= target[2]:
            target[0][target[1]] = (target[0][target[1]] + "\n" + text).strip()
            if text.startswith("```") or (text.endswith("```") and text.count("```") == 1):
                fence = text.count("```") == 1 and not target[0][target[1]].strip().endswith("```" * 2)
            continue
        target = None
        decl = DECL.match(text)
        bare = DECL_BARE.match(text) if not decl else None
        word = (decl or bare).group(1) if (decl or bare) else None
        is_object = bool(decl or bare) and not (stack and depth > stack[-1]["depth"] + 1)
        if is_object and word == "annotation":
            is_object = False        # annotations are properties of their owner
        if is_object:
            start = pending_start if pending else i
            close_to(depth, start)
            obj = {
                "kind": word, "name": unquote(decl.group(2)) if decl else "", "depth": depth, "file": str(path),
                "start": start, "decl": i, "end": len(lines), "description": " ".join(pending),
                "props": {}, "flags": set(), "children": [], "expression": "",
            }
            pending, pending_start = [], None
            (stack[-1]["children"] if stack else roots).append(obj)
            stack.append(obj)
            if decl and decl.group(3) is not None:
                obj["expression"] = decl.group(3).strip()
                target = (obj, "expression", depth + 2)
                if obj["expression"].startswith("```") and obj["expression"].count("```") == 1:
                    fence = True
            continue
        pending, pending_start = [], None
        if not stack:
            ref = REF.match(text)
            if ref:
                roots.append({"kind": "ref", "name": unquote(ref.group(2)), "ref_kind": ref.group(1), "depth": 0, "file": str(path),
                              "start": i, "decl": i, "end": i + 1, "description": "", "props": {}, "flags": set(), "children": [], "expression": ""})
            continue
        owner = next((o for o in reversed(stack) if o["depth"] < depth), stack[0])
        prop, pexpr, flag = PROP.match(text), PROP_EXPR.match(text), FLAG.match(text)
        if prop:
            owner["props"][prop.group(1)] = prop.group(2).strip()
        elif pexpr:
            owner["props"][pexpr.group(1)] = pexpr.group(2).strip()
            target = (owner["props"], pexpr.group(1), depth + 1)
            if pexpr.group(2).strip().startswith("```") and pexpr.group(2).count("```") == 1:
                fence = True
        elif flag:
            owner["flags"].add(flag.group(1))
            if flag.group(1) == "source":            # "source" with nested entity properties
                owner["props"].setdefault("source", "")
        else:
            ref = REF.match(text)
            if ref:
                owner.setdefault("refs", []).append((ref.group(1), unquote(ref.group(2))))
    close_to(0, len(lines))
    for obj in roots:
        obj["lines"] = lines
    return roots


def _colref(value: str) -> tuple[str, str]:
    m = COLREF.match(value.strip())
    if m:
        return unquote(m.group(1)), unquote(m.group(2))
    table, _, column = value.partition(".")
    return unquote(table), unquote(column)


def _partition(p: dict) -> dict:
    source_type = (p["expression"] or "").split()[0] if p["expression"] else ""
    source = p["props"].get("source", "")
    return {
        "name": p["name"], "source_type": source_type, "mode": p["props"].get("mode", ""),
        "source": source, "entity": p["props"].get("entityName", ""), "schema": p["props"].get("schemaName", ""),
        "expression_source": unquote(p["props"].get("expressionSource", "")),
        "has_inline_rows": bool(INLINE_ROWS.search(source)),
        "start": p["start"], "end": p["end"],
    }


def load_model(path: str | Path) -> dict:
    root = Path(path)
    folder = root / "definition" if (root / "definition").is_dir() else root
    files = sorted(folder.rglob("*.tmdl"))
    if not files:
        raise FileNotFoundError(f"No .tmdl files under {folder}")
    model = {"folder": str(folder), "files": [str(f.relative_to(folder)) for f in files], "name": "",
             "tables": [], "relationships": [], "roles": [], "expressions": [], "refs": []}
    for f in files:
        for obj in parse_file(f):
            kind = obj["kind"]
            if kind == "database":
                model["name"] = model["name"] or obj["name"]
            elif kind == "ref":
                model["refs"].append((obj["ref_kind"], obj["name"]))
            elif kind == "model":
                model["refs"] += [r for r in obj.get("refs", [])]
            elif kind == "expression":
                model["expressions"].append({"name": obj["name"], "text": obj["expression"], "file": obj["file"], "start": obj["start"], "end": obj["end"], "lines": obj["lines"]})
            elif kind == "relationship":
                p = obj["props"]
                ft, fc = _colref(p.get("fromColumn", "."))
                tt, tc = _colref(p.get("toColumn", "."))
                model["relationships"].append({
                    "id": obj["name"], "from_table": ft, "from_column": fc, "to_table": tt, "to_column": tc,
                    "active": p.get("isActive", "true").lower() != "false",
                    "both_directions": p.get("crossFilteringBehavior", "") == "bothDirections",
                    "from_cardinality": p.get("fromCardinality", "many"), "to_cardinality": p.get("toCardinality", "one"),
                    "file": obj["file"], "start": obj["start"], "end": obj["end"], "lines": obj["lines"]})
            elif kind == "role":
                perms = {c["name"]: c["expression"] for c in obj["children"] if c["kind"] == "tablePermission"}
                model["roles"].append({"name": obj["name"], "permission": obj["props"].get("modelPermission", ""), "table_filters": perms,
                                       "children": obj["children"], "file": obj["file"], "start": obj["start"], "end": obj["end"], "lines": obj["lines"]})
            elif kind == "table":
                table = {"name": obj["name"], "description": obj["description"], "hidden": "isHidden" in obj["flags"] or obj["props"].get("isHidden", "").lower() == "true",
                         "data_category": obj["props"].get("dataCategory", ""), "columns": [], "measures": [], "partitions": [], "hierarchies": [],
                         "calculation_group": False, "file": obj["file"], "start": obj["start"], "decl": obj["decl"], "end": obj["end"], "lines": obj["lines"], "children": obj["children"]}
                for c in obj["children"]:
                    hidden = "isHidden" in c["flags"] or c["props"].get("isHidden", "").lower() == "true"
                    if c["kind"] == "column":
                        table["columns"].append({"name": c["name"], "data_type": c["props"].get("dataType", ""), "hidden": hidden,
                                                 "key": "isKey" in c["flags"], "description": c["description"], "source_column": c["props"].get("sourceColumn", ""),
                                                 "summarize_by": c["props"].get("summarizeBy", ""), "format": c["props"].get("formatString", ""),
                                                 "expression": c["expression"], "start": c["start"], "end": c["end"]})
                    elif c["kind"] == "measure":
                        table["measures"].append({"name": c["name"], "table": obj["name"], "expression": c["expression"], "description": c["description"],
                                                  "format": c["props"].get("formatString", ""), "folder": c["props"].get("displayFolder", ""), "hidden": hidden,
                                                  "start": c["start"], "end": c["end"]})
                    elif c["kind"] == "partition":
                        table["partitions"].append(_partition(c))
                    elif c["kind"] == "hierarchy":
                        table["hierarchies"].append({"name": c["name"], "levels": [l["name"] for l in c["children"] if l["kind"] == "level"]})
                    elif c["kind"] == "calculationGroup":
                        table["calculation_group"] = True
                model["tables"].append(table)
    if not model["name"]:
        model["name"] = re.sub(r"\.SemanticModel$", "", (root if root.name != "definition" else root.parent).name)
    return model


def classify_tables(model: dict) -> dict[str, str]:
    """fact = on the many side of a relationship and never on the one side; dimension = on a one side;
    date = marked as a date table; disconnected = in no relationship."""
    many = {r["from_table"] for r in model["relationships"]}
    one = {r["to_table"] for r in model["relationships"]}
    out = {}
    for t in model["tables"]:
        n = t["name"]
        if t["calculation_group"]:
            out[n] = "calculation group"
        elif t["data_category"] == "Time":
            out[n] = "date"
        elif n in many and n not in one:
            out[n] = "fact"
        elif n in one:
            out[n] = "dimension"
        else:
            out[n] = "disconnected"
    return out


if __name__ == "__main__":
    import json
    import sys

    m = load_model(sys.argv[1])
    print(json.dumps({"name": m["name"], "tables": [t["name"] for t in m["tables"]],
                      "measures": sum(len(t["measures"]) for t in m["tables"]), "relationships": len(m["relationships"]),
                      "roles": [r["name"] for r in m["roles"]], "expressions": [e["name"] for e in m["expressions"]]}, indent=2))
