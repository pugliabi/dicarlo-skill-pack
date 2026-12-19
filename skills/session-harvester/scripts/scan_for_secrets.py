#!/usr/bin/env python3
"""Scan files for things that should never be saved into a skill or instruction file.

    python scan_for_secrets.py FILE [FILE ...] [--also VALUE] [--json]

Run it on every file you are about to change, and on the proposed text itself,
before saving a harvested lesson. It flags:
  - assignments whose name looks secret (secret, password, token, api key, client secret, ...)
  - sentences that state a secret in prose ("the secret is abc123")
  - connection strings carrying a key or password
  - private key blocks, bearer tokens and common provider key formats
  - any literal value passed with --also (use this for a value the person typed in
    the session; pass it on the command line, do not write it to a file)

It reports file, line number and the kind of finding. It never prints the value.
A clean result does not prove a file is safe; read what you are saving.

Exits 0 when nothing is found, 1 when something is. Standard library only.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

NAME = r"(?:client[_\s-]?secret|secret|password|passwd|pwd|api[_\s-]?key|access[_\s-]?key|account[_\s-]?key|shared[_\s-]?access[_\s-]?key|token|credential)"
PATTERNS = [
    ("secret assignment", re.compile(rf"(?i)\b[\w.-]*{NAME}[\w.-]*\s*[:=]\s*[\"']?(?!<|\$\{{|\{{\{{|%|your[_-]|xxx|\*\*\*|\.\.\.)[^\s\"'<>]{{4,}}")),
    ("secret stated in prose", re.compile(rf"(?i)\b{NAME}\b[^.\n]{{0,40}}?\b(?:is|was|=|:)\s+[\"'`]?(?!stored|kept|in\b|not\b|held|managed|rotated|unknown|the\b|a\b|an\b)[A-Za-z0-9+/_\-~.]{{5,}}")),
    ("connection string with key", re.compile(r"(?i)(?:AccountKey|SharedAccessKey|Password|Pwd)\s*=\s*[^;\s\"']{4,}")),
    ("private key block", re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----")),
    ("bearer token", re.compile(r"(?i)\bBearer\s+[A-Za-z0-9\-_.=]{20,}")),
    ("JSON web token", re.compile(r"\beyJ[A-Za-z0-9_-]{10,}\.[A-Za-z0-9_-]{10,}\.[A-Za-z0-9_-]{5,}")),
    ("provider key format", re.compile(r"\b(?:sk-[A-Za-z0-9_-]{20,}|ghp_[A-Za-z0-9]{30,}|github_pat_[A-Za-z0-9_]{30,}|AKIA[0-9A-Z]{16}|xox[baprs]-[A-Za-z0-9-]{10,})\b")),
]


def scan(path: Path, extra: list[str]) -> list[dict]:
    findings = []
    try:
        text = path.read_text(encoding="utf-8", errors="replace")
    except OSError as exc:
        return [{"file": str(path), "line": 0, "kind": f"could not read: {exc}"}]
    for number, line in enumerate(text.splitlines(), start=1):
        for kind, pattern in PATTERNS:
            if pattern.search(line):
                findings.append({"file": str(path), "line": number, "kind": kind})
        for value in extra:
            if value and value in line:
                findings.append({"file": str(path), "line": number, "kind": "value given with --also"})
    return findings


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("files", nargs="+", type=Path)
    parser.add_argument("--also", action="append", default=[], help="a literal value to look for; never printed")
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args()

    findings: list[dict] = []
    for path in args.files:
        targets = [p for p in path.rglob("*") if p.is_file()] if path.is_dir() else [path]
        for target in targets:
            findings.extend(scan(target, args.also))

    if args.json:
        print(json.dumps({"clean": not findings, "findings": findings}, indent=2))
    else:
        for f in findings:
            print(f"{f['file']}:{f['line']}: {f['kind']}")
        print("Nothing found. Still read what you are saving." if not findings else f"{len(findings)} finding(s). Remove them before saving.")
    return 1 if findings else 0


if __name__ == "__main__":
    sys.exit(main())
