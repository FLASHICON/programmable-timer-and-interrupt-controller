#!/usr/bin/env bash
# Reproducible P2 verification runner.
# Requirements: Python 3, Verilator 5.x, Yosys.
# Optional: STEPS="model lint width sim synth mut"

set -u

cd "$(dirname "$0")/.." || {
    echo "ERROR: Cannot enter project directory"
    exit 1
}

STEPS=${STEPS:-"model lint width sim synth mut"}
T=${TMPDIR:-/tmp}/p2_traces

mkdir -p "$T" logs build

fail=0
has() {
    [[ " $STEPS " == *" $1 "* ]]
}

run_logged() {
    local logfile=$1
    shift

    "$@" 2>&1 | tee -a "$logfile"
    local rc=${PIPESTATUS[0]}

    return "$rc"
}

VF="--binary --timing --assert -Wno-fatal -Wno-WIDTH -Wno-UNUSEDSIGNAL -Wno-DECLFILENAME --top-module tb_top"
SRC="rtl/programmable_timer.sv tb/timer_sva.sv tb/timer_cov.sv tb/timer_bind.sv tb/tb_top.sv"

if has model; then
    echo "========== REFERENCE MODEL =========="
    : > logs/user_model.log

    if ! run_logged logs/user_model.log python3 model/test_ref_model.py; then
        echo "REFERENCE MODEL TEST FAILED"
        fail=1
    fi

    if ! run_logged logs/user_model.log python3 model/mutate_model.py; then
        echo "MODEL MUTATION TEST FAILED"
        fail=1
    fi

    grep -q "failed=0" logs/user_model.log || fail=1
    grep -q "SCORE 22/22" logs/user_model.log || fail=1
fi

if has lint; then
    echo "========== VERILATOR LINT =========="
    : > logs/user_lint.log

    if ! run_logged logs/user_lint.log verilator --version; then
        fail=1
    fi

    for w in 1 3 8 32; do
        if verilator --lint-only -Wall -GWIDTH="$w" \
            --top-module programmable_timer rtl/programmable_timer.sv \
            >> logs/user_lint.log 2>&1; then
            echo "LINT WIDTH=$w CLEAN" | tee -a logs/user_lint.log
        else
            echo "LINT WIDTH=$w FAILED" | tee -a logs/user_lint.log
            fail=1
        fi
    done

    [ "$(grep -c 'LINT WIDTH=.* CLEAN' logs/user_lint.log)" -eq 4 ] || fail=1
fi

if has width; then
    echo "========== WIDTH BOUNDARY CHECK =========="
    : > logs/user_width_check.log

    for w in 0 33; do
        if verilator --lint-only -GWIDTH="$w" \
            --top-module programmable_timer rtl/programmable_timer.sv \
            >"/tmp/p2_width_${w}.log" 2>&1; then
            echo "WIDTH=$w NOT REJECTED (FAIL)" | tee -a logs/user_width_check.log
            fail=1
        elif grep -q USERERROR "/tmp/p2_width_${w}.log"; then
            echo "WIDTH=$w rejected as required" | tee -a logs/user_width_check.log
        else
            echo "WIDTH=$w failed for an unexpected reason" | tee -a logs/user_width_check.log
            fail=1
        fi
    done

    [ "$(grep -c 'rejected as required' logs/user_width_check.log)" -eq 2 ] || fail=1
fi

if has sim; then
    echo "========== SIMULATION AND COVERAGE =========="
    sim_fail=0
    rm -f build/cov_d.dat build/cov_r1.dat build/cov_r2.dat build/cov_merged.dat

    rm -rf build/cov
    mkdir -p build/cov
    : > logs/user_sim.log
    : > logs/user_gen.log

    if verilator $VF --coverage -Mdir build/cov -o simc $SRC \
        > logs/user_build.log 2>&1; then
        echo "SIMULATION BUILD PASS"
    else
        echo "SIMULATION BUILD FAILED"
        sim_fail=1
    fi

    if [ -x build/cov/simc ]; then

        if ! python3 scripts/gen_trace.py --kind directed \
            --prefix "$T/d" --cycles 1:0,3:0,8:0,32:0 \
            > logs/user_gen.log 2>&1; then
            echo "DIRECTED TRACE GENERATION FAILED"
            sim_fail=1
        fi

        if ! python3 scripts/gen_trace.py --kind random --seed 1 \
            --prefix "$T/r1" \
            --cycles 1:300000,3:300000,8:1000000,32:1000000 \
            >> logs/user_gen.log 2>&1; then
            echo "RANDOM SEED 1 TRACE GENERATION FAILED"
            sim_fail=1
        fi

        if ! python3 scripts/gen_trace.py --kind random --seed 2 \
            --prefix "$T/r2" \
            --cycles 1:300000,3:300000,8:1000000,32:1000000 \
            >> logs/user_gen.log 2>&1; then
            echo "RANDOM SEED 2 TRACE GENERATION FAILED"
            sim_fail=1
        fi

        for k in d r1 r2; do
            if build/cov/simc "+TRACE=$T/$k" "+TAG=$k" \
                "+verilator+coverage+file+build/cov_$k.dat" \
                >> logs/user_sim.log 2>&1; then
                echo "SIMULATION $k PASS"
            else
                echo "SIMULATION $k FAILED"
                sim_fail=1
            fi
        done

        for k in d r1 r2; do
            if [ ! -s "build/cov_$k.dat" ]; then
                echo "COVERAGE DATA MISSING: $k"
                sim_fail=1
            fi
        done

        if [ "$sim_fail" -eq 0 ] &&
           verilator_coverage -write build/cov_merged.dat \
               build/cov_d.dat build/cov_r1.dat build/cov_r2.dat \
               > logs/user_coverage_merge.log 2>&1; then

            if python3 scripts/report_cov.py build/cov_merged.dat \
                --out logs/user_coverage_report.txt \
                --json logs/user_coverage.json --require-all \
                > logs/user_coverage_check.log 2>&1; then
                echo "COVERAGE/SVA CHECK PASS"
                grep -E "total=|bins=|points" logs/user_coverage_report.txt || true
            else
                echo "COVERAGE/SVA CHECK FAILED"
                cat logs/user_coverage_check.log
                sim_fail=1
            fi
        else
            echo "COVERAGE MERGE FAILED OR INPUT DATA MISSING"
            sim_fail=1
        fi

        if grep -E "MISMATCH|Assertion failed|FAIL" logs/user_sim.log; then
            echo "SIMULATION ERROR DETECTED"
            sim_fail=1
        fi

        [ "$(grep -c 'RESULT .*_total PASS' logs/user_sim.log)" -eq 3 ] || sim_fail=1

    else
        echo "SIMULATION EXECUTABLE MISSING"
        sim_fail=1
    fi

    if [ "$sim_fail" -ne 0 ]; then
        fail=1
    fi

    rm -rf "$T"
fi

if has synth; then
    echo "========== YOSYS SYNTHESIS =========="
    : > logs/user_synth.log
    if ! run_logged logs/user_synth.log bash synthesis/run_synthesis.sh; then
        echo "SYNTHESIS FAILED"
        fail=1
    fi
fi

if has mut; then
    echo "========== RTL MUTATION TEST =========="
    : > logs/user_mutation.log
    if run_logged logs/user_mutation.log \
        python3 scripts/mutation_test.py build/mut; then
        if [ -f build/mut/mutation_report.md ]; then
            cp build/mut/mutation_report.md logs/user_mutation_report.md
        else
            echo "MUTATION REPORT MISSING"
            fail=1
        fi
    else
        echo "MUTATION TEST FAILED"
        fail=1
    fi
fi

if [ "$fail" -eq 0 ]; then
    echo "RUN_ALL: ALL CHECKS PASSED"
else
    echo "RUN_ALL: FAILED"
fi

exit "$fail"
