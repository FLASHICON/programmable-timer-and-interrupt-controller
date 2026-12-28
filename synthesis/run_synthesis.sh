#!/usr/bin/env bash
# Generic Yosys synthesis. Requires Yosys.
# Reports cell counts and sequential cells; fails on errors, latches or warnings.

set -u
set -o pipefail

cd "$(dirname "$0")/.." || {
    echo "ERROR: Cannot enter project directory"
    exit 1
}

mkdir -p synthesis/reports

for W in 1 3 8 32; do
    echo "========== SYNTHESIS WIDTH=$W =========="

    stat_file="synthesis/reports/stat_w${W}.txt"
    log_file="synthesis/reports/yosys_w${W}.log"
    err_file="synthesis/reports/err_w${W}.txt"
    netlist="synthesis/reports/netlist_w${W}.v"

    if yosys -l "$log_file" -q -p \
        "read_verilog -sv rtl/programmable_timer.sv; chparam -set WIDTH $W programmable_timer; hierarchy -check -top programmable_timer; proc; opt; check -assert; synth -top programmable_timer -flatten; check -assert; tee -o $stat_file stat; write_verilog -noattr $netlist" \
        >/dev/null 2>"$err_file"; then
        rc=0
    else
        rc=$?
    fi

    if [ "$rc" -ne 0 ] || [ ! -s "$stat_file" ] || [ ! -s "$netlist" ]; then
        echo "WIDTH=$W yosys_exit=$rc ERROR: synthesis failed or output missing"
        cat "$err_file"
        exit 1
    fi

    read -r cells dffe dff < <(
        awk '
        /Number of cells:/ { cells=$NF }
        $1 == "$_DFFE_PN0P_" { dffe=$2 }
        $1 == "$_DFF_PN0_"   { dff=$2 }
        END { printf "%d %d %d\n", cells, dffe, dff }
        ' "$stat_file"
    )

    ffs=$((dffe + dff))

    lat=$(grep -E -c '\$_DLATCH|\$dlatch|\$_DLATCHSR_|\$_SR_' "$stat_file" || true)

    warn=$(awk '
        tolower($0) ~ /warning/ &&
        $0 !~ /ABC: Warning: The network is combinational/ { n++ }
        END { print n+0 }
    ' "$log_file")

    echo "WIDTH=$W yosys_exit=$rc cells=$cells DFFE=$dffe DFF=$dff flipflops=$ffs latches=$lat warnings=$warn"

    if [ "$cells" -le 0 ] || [ "$ffs" -le 0 ] ||
       [ "$lat" -ne 0 ] || [ "$warn" -ne 0 ]; then
        echo "ERROR: WIDTH=$W failed synthesis acceptance checks"
        exit 1
    fi
done

echo "SYNTH OK"
