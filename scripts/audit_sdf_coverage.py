#!/usr/bin/env python3
"""Structural SDF-to-final-netlist coverage audit; not timing simulation."""
import argparse
import re
import sys
import zipfile
from pathlib import Path

NETLIST = re.compile(r"^\s*(sky130_fd_sc_hd__\w+)\s+(\\?[^\s(]+)\s*\(", re.M)
SDF_CELL = re.compile(r'\(CELL\s*\(CELLTYPE\s+"([^"]+)"\)\s*\(INSTANCE\s*([^)]*)\)', re.S)


def excluded_from_timing(cell):
    return (
        re.search(r"__(?:tapvpwrvgnd|fill|decap)_", cell) is not None
        or cell.endswith("__conb_1")
    )


def audit_archive(path):
    results = []
    with zipfile.ZipFile(path) as z:
        netlists = [n for n in z.namelist() if n.endswith("/final/nl/programmable_timer.nl.v")]
        if len(netlists) != 1:
            raise ValueError(f"{path}: expected exactly one final netlist, found {len(netlists)}")
        net_text = z.read(netlists[0]).decode("utf-8", errors="replace")
        net_matches = list(NETLIST.finditer(net_text))
        net_by_instance = {m.group(2).lstrip("\\"): m.group(1) for m in net_matches}
        if len(net_by_instance) != len(net_matches):
            raise ValueError(f"{path}: duplicate mapped-netlist instance names")

        run_prefix = netlists[0].split("/")[0]
        sdf_files = sorted(
            n for n in z.namelist()
            if n.startswith(run_prefix + "/final/sdf/") and n.endswith(".sdf")
        )
        if len(sdf_files) != 9:
            raise ValueError(f"{path}: expected nine final corner SDFs, found {len(sdf_files)}")

        expected = {i: c for i, c in net_by_instance.items() if not excluded_from_timing(c)}
        excluded_count = len(net_by_instance) - len(expected)
        for sdf_path in sdf_files:
            sdf_text = z.read(sdf_path).decode("utf-8", errors="replace")
            pairs = [(cell, inst.strip()) for cell, inst in SDF_CELL.findall(sdf_text) if inst.strip()]
            sdf_by_instance = {inst: cell for cell, inst in pairs}
            missing = sorted(expected.keys() - sdf_by_instance.keys())
            extra = sorted(sdf_by_instance.keys() - expected.keys())
            mismatched = sorted(
                i for i in expected.keys() & sdf_by_instance.keys()
                if expected[i] != sdf_by_instance[i]
            )
            duplicate = len(pairs) != len(sdf_by_instance)
            passed = not (missing or extra or mismatched or duplicate)
            results.append((
                passed,
                f"{path.name}:{Path(sdf_path).parent.name}: "
                f"{'PASS' if passed else 'FAIL'} netlist={len(net_by_instance)} "
                f"timed_sdf={len(sdf_by_instance)} excluded_physical_or_tie={excluded_count} "
                f"IOPATH={sdf_text.count('(IOPATH ')} "
                f"INTERCONNECT={sdf_text.count('(INTERCONNECT ')} "
                f"missing={len(missing)} extra={len(extra)} "
                f"type_mismatch={len(mismatched)} duplicate={duplicate}"
            ))
    return results


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("artifacts", nargs="+", type=Path)
    args = parser.parse_args()
    all_passed = True
    for artifact in args.artifacts:
        try:
            results = audit_archive(artifact)
            for passed, message in results:
                print(message)
                all_passed &= passed
        except (OSError, zipfile.BadZipFile, ValueError) as exc:
            print(f"FAIL: {exc}")
            all_passed = False
    print("SDF_STRUCTURAL_AUDIT PASS" if all_passed else "SDF_STRUCTURAL_AUDIT FAIL")
    return 0 if all_passed else 1


if __name__ == "__main__":
    sys.exit(main())
