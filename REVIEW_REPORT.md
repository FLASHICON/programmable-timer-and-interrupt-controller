# P2 Engineering Verification and Sign-off Report

Updated: 28 December 2026

This report distinguishes measured results, configured automation, and outstanding sign-off. A generic synthesis PASS is not ASIC physical-design sign-off.

## Design identity

- Project: Programmable Timer and Interrupt Controller
- RTL: `rtl/programmable_timer.sv`
- Top module: `programmable_timer`
- Language: SystemVerilog
- Frozen specification: `specification/FROZEN_SPECIFICATION.md`
- Supported parameter values: WIDTH = 1, 3, 8 and 32
- Interface: simple 32-bit read/write register interface; this is not an APB or AXI bus implementation.

## Previously recorded user-machine regression

Source evidence: `logs/user_final_full_run.log`, `logs/user_coverage_report.txt`, `logs/user_mutation_report.md`, and `logs/user_synth.log`.

- Full regression: PASS; 30/30 model tests and 846,162 model checks.
- Model mutation testing: 22/22.
- Verilator lint: clean for WIDTH 1, 3, 8 and 32.
- Directed and two randomized RTL trace runs: PASS.
- SVA and functional coverage: 40 user coverpoints and 125 native covergroup bins; no uncovered bins reported.
- RTL code coverage: line 52/52 (100%), branch 112/112 (100%), expression 200/200 (100%), toggle 1312/1408 (93.2%). The 96 unhit toggle points remain documented; do not describe toggle coverage as 100%.
- RTL mutation testing: 36/36 non-equivalent mutants killed; 2 equivalent mutants survived with written justifications.
- Generic Yosys synthesis: PASS for all four widths; no latches or warnings reported.

| WIDTH | Generic cells | DFFE | DFF | Total flip-flops |
|---:|---:|---:|---:|---:|
| 1 | 332 | 41 | 4 | 45 |
| 3 | 368 | 49 | 4 | 53 |
| 8 | 465 | 69 | 4 | 73 |
| 32 | 956 | 165 | 4 | 169 |

These are generic Yosys cell counts, not foundry standard-cell area.

## CI regression (GitHub Actions, 28 December 2026)

`bash scripts/run_all.sh`: PASS. Model 30/30 tests (846,162 checks), model mutation 22/22, lint clean for WIDTH 1/3/8/32, directed and two random RTL traces PASS, 40 cover points and 125 covergroup bins with none unhit, line/branch/expression coverage 100%, toggle 93.2%, RTL mutation 36/36 non-equivalent killed (2/2 equivalent survivors), Yosys synthesis with no latches or warnings.

## Gate-level re-simulation

Netlists: `final/nl/programmable_timer.nl.v` for WIDTH=8 and WIDTH=32 (SKY130A HD), functional cell models, Icarus Verilog 12. Evidence: https://github.com/FLASHICON/programmable-timer-and-interrupt-controller/actions/runs/52304739575

| WIDTH | Directed | Random (seed 8675309) |
|---:|:--|:--|
| 8 | PASS, 159,453 cycles, 637,812 checks, 0 errors | PASS, 101,638 cycles, 406,552 checks, 0 errors |
| 32 | PASS, 159,597 cycles, 638,388 checks, 0 errors | PASS, 101,686 cycles, 406,744 checks, 0 errors |

A deliberately corrupted expected value is reported as FAIL. WIDTH=1 and 3: NOT RUN.

Causes fixed:

1. The testbench connected `VPWR`/`VGND` to the `nl` netlist, which has no power ports, so elaboration failed.
2. The cell models were compiled without `FUNCTIONAL`, so sequential outputs stayed unknown (X). The CI job repeats the run without it: 487,182 errors (WIDTH=8) and 487,686 (WIDTH=32), against 0 with it.
3. The reset pulse and post-edge sample time were adjusted for the flip-flop model delay.

Historical WIDTH=8 result (4,128 mismatches, user-reported): its netlist and harness are not tracked, so that exact count has not been reproduced and its cause is not established. The current WIDTH=8 netlist passes.

## Automated repository verification

- `.github/workflows/p2-verification.yml`: runs on push and pull request to main and on manual dispatch.
- `.github/workflows/sky130-asic.yml`: runs when RTL, constraints, flow or gate-level files change, and on manual dispatch. It now prints signoff metrics and STA checks into the job log.

## SKY130A implementation (WIDTH=8 and 32)

LibreLane 3.1.1, PDK `18519922fbe66f4bb44388c662ab9bb1daa19f53`, project SDC. Evidence: https://github.com/FLASHICON/programmable-timer-and-interrupt-controller/actions/runs/52304739575

| Check | WIDTH=8 | WIDTH=32 |
|:--|:--|:--|
| Setup, worst slack at 100 ns | PASS, +84.85 ns | PASS, +83.86 ns |
| Hold, worst slack | PASS, +0.127 ns | PASS, +0.104 ns |
| DRC, LVS, antenna | PASS | PASS |
| Max slew / capacitance, nine corners | PASS | PASS |
| Max fanout (limit 8), nine corners | PASS | PASS |

History of the WIDTH=32 violations:

- Design-repair margins and a fanout limit reduced slew violations from 87 to 2 and capacitance violations from 9 to 1.
- The last ones were on net `_0364_`: a `sky130_fd_sc_hd__nor4_1` driving about 95 µm of routing to one load ([run](https://github.com/FLASHICON/programmable-timer-and-interrupt-controller/actions/runs/52295110607)). Excluding `nor4_1` removed them.
- The fanout limit of 8 was added by this project. The clock-tree root drove 16 buffers; `CTS_DISTANCE_BETWEEN_BUFFERS` = 60 µm buffers the trunk and removed that violation without changing the limit.

Other flow warnings, not resolved: duplicate Liberty library/cell load warnings from the PDK I/O libraries (STA-1140, STA-1171, ORD-2056), no `VSRC_LOC_FILES` for IR-drop analysis, and no wire-length threshold set.

Not done: review of clock period, I/O budgets and operating corner against a real system; reset recovery/removal review; SDF timing simulation; formal equivalence.

## Completion statement

The repository contains a parameterized synthesizable RTL implementation, a frozen specification, a Python reference model, a multi-width self-checking testbench, assertions and coverage, mutation testing, generic Yosys synthesis scripts and reports, waveform evidence, and a one-command regression runner.

RTL verification, generic synthesis, the SKY130A flow and WIDTH=8/32 gate-level re-simulation have passing evidence. No electrical-rule violations remain. This is **not** foundry or product sign-off: the constraints are provisional and the items under "Not done" are open.
