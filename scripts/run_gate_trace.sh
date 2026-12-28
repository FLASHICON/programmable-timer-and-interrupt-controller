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

# FUNCTIONAL selects the zero-delay SKY130 models. Without it the flip-flop models
# depend on timing-check delayed signals that Icarus does not drive, giving X.
# UNIT_DELAY is referenced by the sequential functional models.
# For a powered (final/pnl) netlist, set GATE_DEFINES="-D USE_POWER_PINS".
read -r -a extra_defines <<< "${GATE_DEFINES:-}"
iverilog -g2012 -D FUNCTIONAL '-DUNIT_DELAY=#1' "${extra_defines[@]}" -s tb_gate_top -o "$WORK/build/gate_sim.vvp" \
  "${model_files[@]}" "$NETLIST" tb/tb_gate_top.sv

run_trace() {
  local kind="$1"
  local seed="$2"
  local cycles="$3"
  local prefix="$WORK/${kind}"
  python3 scripts/gen_trace.py --kind "$kind" --seed "$seed" --cycles "32:$cycles" --prefix "$prefix"
  local log="$WORK/${kind}.log"
  vvp "$WORK/build/gate_sim.vvp" +TRACE="$prefix" | tee "$log"
  # Require a PASS line that covers every stimulus cycle with zero errors.
  local expected
  expected=$(wc -l < "${prefix}_w32.stim")
  grep -Eq "^GATE_RESULT PASS cycles=${expected} checks=[0-9]+ errors=0$" "$log"
}

run_trace directed 1 1
run_trace random 8675309 100000

# Negative control: a corrupted expected trace must be reported as FAIL.
sed '10s/^[0-9a-f]*/deadbeef/' "$WORK/directed_w32.exp" > "$WORK/neg_w32.exp"
cp "$WORK/directed_w32.stim" "$WORK/neg_w32.stim"
if vvp "$WORK/build/gate_sim.vvp" +TRACE="$WORK/neg" > "$WORK/neg.log" 2>&1 ||
   ! grep -q '^GATE_RESULT FAIL ' "$WORK/neg.log"; then
  echo "ERROR: checker did not detect a corrupted expected trace" >&2
  exit 1
fi
echo "GATE_NEGATIVE_CONTROL: corrupted trace detected"
echo "GATE_LEVEL_TRACE: ALL CHECKS PASSED"
