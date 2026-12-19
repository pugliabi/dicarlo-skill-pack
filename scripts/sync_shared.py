#!/usr/bin/env python3
"""Copy the shared helper files into each skill that uses them.

    python scripts/sync_shared.py            # copy
    python scripts/sync_shared.py --check    # report copies that differ, write nothing

A skill must work when installed alone, so it cannot import from another
folder. The few helpers used by more than one skill are kept once in
scripts/shared/ and copied into those skills' own scripts/ folders. Edit the
file in scripts/shared/, then run this. Standard library only.
"""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SHARED = {
    "tmdl_reader.py": ["model-viewer", "model-shopping-cart", "empty-model-fake-data", "composite-model-finder"],
}


def main() -> int:
    check = "--check" in sys.argv[1:]
    stale = []
    for name, skills in SHARED.items():
        source = (ROOT / "scripts" / "shared" / name).read_bytes()
        for skill in skills:
            target = ROOT / "skills" / skill / "scripts" / name
            if target.is_file() and target.read_bytes() == source:
                continue
            stale.append(str(target.relative_to(ROOT)))
            if not check:
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_bytes(source)
    if check and stale:
        print("Out of date (run python scripts/sync_shared.py):")
        for s in stale:
            print("  -", s)
        return 1
    print(f"{'Checked' if check else 'Synced'} {sum(len(v) for v in SHARED.values())} copies, {len(stale)} {'differ' if check else 'updated'}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
