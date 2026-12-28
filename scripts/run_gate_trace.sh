#!/usr/bin/env bash
set -euo pipefail

# Usage:
#   NETLIST=/absolute/path/to/programmable_timer.v \
#   CELL_MODELS="/path/to/primitives.v /path/to/sky130_fd_sc_hd.v" \
#   bash scripts/run_gate_trace.sh
#
# The mapped netlist must implement the WIDTH=32 top-level module programmable_timer.
: "${NETLIST:?Set NETLIST to the mapped WIDTH=32 Verilog netlist}"
: "${CELL_MODELS:?Set CELL_MODELS to the required standard-cell Verilog model files}"

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"
[[ -f "$NETLIST" ]] || { echo "ERROR: netlist not found: $NETLIST" >&2; exit 2; }
command -v iverilog >/dev/null || { echo "ERROR: iverilog is required" >&2; exit 2; }
command -v vvp >/dev/null || { echo "ERROR: vvp is required" >&2; exit 2; }

read -r -a model_files <<< "$CELL_MODELS"
for f in "${model_files[@]}"; do
  [[ -f "$f" ]] || { echo "ERROR: cell model not found: $f" >&2; exit 2; }
done

WORK="$(mktemp -d)"
trap 'rm -rf "$WORK"' EXIT
mkdir -p "$WORK/build"

# The mapped SKY130 netlist instantiates cells with explicit VPWR/VGND/VNB/VPB
# connections. The PDK functional models expose these ports when this macro is set.
iverilog -g2012 -D USE_POWER_PINS -s tb_gate_top -o "$WORK/build/gate_sim.vvp" \
  "${model_files[@]}" "$NETLIST" tb/tb_gate_top.sv

run_trace() {
  local kind="$1"
  local seed="$2"
  local cycles="$3"
  local prefix="$WORK/${kind}"
  python3 scripts/gen_trace.py --kind "$kind" --seed "$seed" --cycles "32:$cycles" --prefix "$prefix"
  local log="$WORK/${kind}.log"
  vvp "$WORK/build/gate_sim.vvp" +TRACE="$prefix" | tee "$log"
  grep -q '^GATE_RESULT PASS ' "$log"
}

run_trace directed 1 1
run_trace random 8675309 100000
echo "GATE_LEVEL_TRACE: ALL CHECKS PASSED"
