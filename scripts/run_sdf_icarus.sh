#!/usr/bin/env bash
set -euo pipefail

W="\${GATE_WIDTH:?Set GATE_WIDTH to 1 or 3}"
ARTIFACT="\${ARTIFACT_NAME:?Set ARTIFACT_NAME}"
ROOT="$(cd "$(dirname "\${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"

case "$W" in
  1|3) ;;
  *) echo "Unsupported width: $W" >&2; exit 2 ;;
esac

RUN_DIR="$(find artifacts -type f -name programmable_timer.nl.v -print -quit | xargs -r dirname | xargs -r dirname | xargs -r dirname)"
[[ -n "$RUN_DIR" && -f "$RUN_DIR/final/nl/programmable_timer.nl.v" ]] || {
  echo "ERROR: final mapped netlist missing" >&2; exit 2;
}
NETLIST="$RUN_DIR/final/nl/programmable_timer.nl.v"
SDF="$RUN_DIR/final/sdf/max_tt_025C_1v80/programmable_timer.sdf"
[[ -f "$SDF" ]] || SDF="$(find "$RUN_DIR/final/sdf" -type f -name '*.sdf' | sort | head -n1)"
[[ -f "$SDF" ]] || { echo "ERROR: final SDF missing" >&2; exit 2; }

PDK_ROOT="$HOME/.ciel/ciel/sky130/versions/18519922fbe66f4bb44388c662ab9bb1daa19f53/sky130A"
CELL_DIR="$PDK_ROOT/libs.ref/sky130_fd_sc_hd/verilog"
CELL_MODELS="$CELL_DIR/primitives.v $CELL_DIR/sky130_fd_sc_hd.v"
for f in $CELL_MODELS; do [[ -f "$f" ]] || { echo "ERROR: missing model $f" >&2; exit 2; }; done

RESULTS="$ROOT/sdf-results"
mkdir -p "$RESULTS"
WORK="$(mktemp -d)"
trap 'rm -rf "$WORK"' EXIT
cp "$NETLIST" "$RESULTS/"
cp "$SDF" "$RESULTS/selected_corner.sdf"
cp "$PDK_ROOT/libs.ref/sky130_fd_sc_hd/lib/sky130_fd_sc_hd__tt_025C_1v80.lib" "$RESULTS/" 2>/dev/null || true

# No FUNCTIONAL define: this intentionally exercises timing-capable cell models.
iverilog -g2012 -gspecify -Tmax -s tb_gate_sdf_top -o "$WORK/sdf_sim.vvp" \
  $CELL_MODELS "$NETLIST" tb/tb_gate_sdf_top.sv 2>&1 | tee "$RESULTS/compile.log"

for kind in directed random; do
  if [[ "$kind" == directed ]]; then seed=1; cycles=1; else seed=8675309; cycles=100000; fi
  prefix="$WORK/$kind"
  python3 scripts/gen_trace.py --kind "$kind" --seed "$seed" --cycles "$W:$cycles" --prefix "$prefix"
  expected="$(wc -l < "\${prefix}_w\${W}.stim")"
  log="$RESULTS/\${kind}.log"
  set +e
  timeout 900 vvp "$WORK/sdf_sim.vvp" +TRACE="$prefix" +WIDTH="$W" \
    +SDF="$SDF" +SDF_LOG="$RESULTS/\${kind}.sdf.log" >"$log" 2>&1
  rc=$?
  set -e
  cat "$log"
  if [[ $rc -ne 0 ]]; then
    echo "SDF_EXPERIMENT_INCONCLUSIVE width=$W kind=$kind exit=$rc"
    exit "$rc"
  fi
  grep -Eq "^SDF_RESULT PASS cycles=\${expected} checks=[0-9]+ errors=0$" "$log"
done

echo "SDF_EXPERIMENT_PASS width=$W"
