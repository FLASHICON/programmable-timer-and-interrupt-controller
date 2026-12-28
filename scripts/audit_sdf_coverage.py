#!/usr/bin/env python3
"""Structural SDF-to-final-netlist coverage audit; not timing simulation."""
import argparse
import re
import sys
import zipfile
from pathlib import Path

INSTANCE = re.compile(r"^\\s*(sky130_fd_sc_hd__\\w+)\\s+(\\\\?[^\\s(]+)\\s*\\(", re.M)
SDF_CELL = re.compile(r'\\(CELL\\s*\\(CELLTYPE\\s+"([^"]+)"\\)\\s*\\(INSTANCE\\s*([^)]*)\\)', re.S)


def physical_or_tie(cell):
    return bool(re.search(r"__(?:tapvpwrvgnd|fill|decap)_", cell)) or cell.endswith("__conb_1")


def audit(path):
    results = []
    with zipfile.ZipFile(path) as z:
        nets = [n for n in z.namelist() if n.endswith("/final/nl/programmable_timer.nl.v")]
        if len(nets) != 1:
            raise ValueError(f"{path}: expected one final mapped netlist, got {len(nets)}")
        net = z.read(nets[0]).decode(errors="replace")
        by_inst = {m.group(2).lstrip("\\\\"): m.group(1) for m in INSTANCE.finditer(net)}
        if len(by_inst) != len(list(INSTANCE.finditer(net))):
            raise ValueError(f"{path}: duplicate netlist instance names")
        prefix = nets[0].split("/")[0]
        sdfs = sorted(n for n in z.namelist() if n.startswith(prefix + "/final/sdf/") and n.endswith(".sdf"))
        if len(sdfs) != 9:
            raise ValueError(f"{path}: expected 9 final corner SDFs, got {len(sdfs)}")
        for name in sdfs:
            sdf = z.read(name).decode(errors="replace")
            pairs = [(cell, inst.strip()) for cell, inst in SDF_CELL.findall(sdf) if inst.strip()]
            sdf_by_inst = {inst: cell for cell, inst in pairs}
            expected = {i: c for i, c in by_inst.items() if not physical_or_tie(c)}
            missing = sorted(expected.keys() - sdf_by_inst.keys())
            extra = sorted(sdf_by_inst.keys() - expected.keys())
            wrong = sorted(i for i in expected.keys() & sdf_by_inst.keys() if expected[i] != sdf_by_inst[i])
            ok = not (missing or extra or wrong or len(pairs) != len(sdf_by_inst))
            msg = (f"{path.name}:{Path(name).parent.name}: {'PASS' if ok else 'FAIL'} "
                   f"netlist={len(by_inst)} timed_sdf={len(sdf_by_inst)} "
                   f"physical_or_tie_excluded={len(by_inst)-len(expected)} "
                   f"IOPATH={sdf.count('(IOPATH ')} INTERCONNECT={sdf.count('(INTERCONNECT ')} "
                   f"missing={len(missing)} extra={len(extra)} type_mismatch={len(wrong)}")
            results.append((ok, msg))
    return results


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("artifacts", nargs="+", type=Path)
    args = parser.parse_args()
    ok = True
    for path in args.artifacts:
        try:
            for passed, message in audit(path):
                print(message)
                ok &= passed
        except (OSError, zipfile.BadZipFile, ValueError) as exc:
            print(f"FAIL: {exc}")
            ok = False
    print("SDF_STRUCTURAL_AUDIT PASS" if ok else "SDF_STRUCTURAL_AUDIT FAIL")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
