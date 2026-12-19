#!/usr/bin/env python3
"""Pull the originating error out of a long Python or Spark stack trace.

    python first_error.py TRACE.txt [--json]

A failed notebook cell usually prints a wrapper error ("Py4JJavaError: An error
occurred while calling ...", "Job aborted due to stage failure") above hundreds
of lines of frames. The cause is further down. This prints:
  - the wrapper line the trace opens with
  - every exception line in the chain, in order
  - the originating exception: the deepest "Caused by", or the last exception
    raised when there is no cause chain
  - any structured error class in brackets, such as [UNRESOLVED_COLUMN.WITH_SUGGESTION]
  - the first frame that belongs to the notebook's own code (not a library)

It reads the file and nothing else. Use it to find where to look; then read
the cells that built the failing cell's inputs. Standard library only.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

EXC = re.compile(r"^\s*(?:Caused by:\s*)?((?:[\w$]+\.)*[\w$]*(?:Error|Exception|Failure|Warning|Interrupt)[\w$]*)\s*:\s*(.*)$")
CAUSED = re.compile(r"^\s*Caused by:\s*(.*)$")
CLASS = re.compile(r"\[([A-Z][A-Z0-9_]+(?:\.[A-Z0-9_]+)*)\]")
OWN_FRAME = re.compile(r'^\s*(?:File "(<ipython-input[^"]*>|<stdin>|[^"]*(?:/tmp/|ipykernel|notebook|cell)[^"]*)", line (\d+)|Cell In\[(\d+)\], line (\d+)|----> ?(\d+) )')
WRAPPERS = ("Py4JJavaError", "SparkException: Job aborted", "An error occurred while calling", "ExecutionError", "Exception: Notebook run failed")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("trace", type=Path)
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args()

    lines = args.trace.read_text(encoding="utf-8", errors="replace").splitlines()
    chain, caused, own = [], [], []
    for n, line in enumerate(lines, start=1):
        m = EXC.match(line)
        if m and not line.lstrip().startswith("at "):
            chain.append({"line": n, "type": m.group(1), "message": m.group(2).strip()[:400]})
        c = CAUSED.match(line)
        if c:
            caused.append({"line": n, "text": c.group(1).strip()[:400]})
        if OWN_FRAME.match(line):
            own.append({"line": n, "text": line.strip()[:200]})

    wrapper = next((c for c in chain if any(w in f"{c['type']}: {c['message']}" for w in WRAPPERS)), chain[0] if chain else None)
    if caused:
        origin = {"line": caused[-1]["line"], "text": caused[-1]["text"]}
    else:
        real = [c for c in chain if not any(w in f"{c['type']}: {c['message']}" for w in WRAPPERS)]
        pick = (real or chain or [None])[-1]
        origin = {"line": pick["line"], "text": f"{pick['type']}: {pick['message']}"} if pick else None
    classes = sorted(set(CLASS.findall("\n".join(lines))))
    out = {"total_lines": len(lines), "wrapper": wrapper, "originating_error": origin, "error_classes": classes,
           "exception_chain": chain, "first_frame_in_notebook_code": own[0] if own else None}
    if args.json:
        print(json.dumps(out, indent=2)); return 0
    print(f"{len(lines)} lines of trace.")
    if wrapper:
        print(f"Wrapper (line {wrapper['line']}): {wrapper['type']}: {wrapper['message'][:160]}")
    print("Originating error" + (f" (line {origin['line']}): {origin['text']}" if origin else ": none recognised; read the trace from the bottom"))
    if classes:
        print("Error class: " + ", ".join(classes))
    if own:
        print(f"First frame in the notebook's own code (line {own[0]['line']}): {own[0]['text']}")
    if len(chain) > 1:
        print("Exception chain:")
        for c in chain:
            print(f"  line {c['line']}: {c['type']}: {c['message'][:140]}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
