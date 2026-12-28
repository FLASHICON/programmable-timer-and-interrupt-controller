#!/usr/bin/env python3
"""Prepare the exact mapped netlist for a same-width Yosys equivalence attempt.

Only physical-only tap/fill/decap instances are removed. Logical and tie cells
are retained. The original artifact is never modified.
"""
import argparse
import re
from pathlib import Path

PHYSICAL = re.compile(
    r"^\s*sky130_fd_sc_hd__(?:tapvpwrvgnd|fill|decap)_\w+\s+\S+\s*\(\s*\)\s*;\s*$",
    re.M,
)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--input", required=True, type=Path)
    p.add_argument("--output", required=True, type=Path)
    args = p.parse_args()
    text = args.input.read_text()
    cleaned, removed = PHYSICAL.subn("", text)
    if removed == 0:
        raise SystemExit("ERROR: no recognized physical-only instances found; refusing to continue")
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(cleaned)
    print(f"FORMAL_PREP removed_physical_only={removed} retained_logical_and_tie_cells=yes")
    print(f"FORMAL_PREP output={args.output}")


if __name__ == "__main__":
    main()
