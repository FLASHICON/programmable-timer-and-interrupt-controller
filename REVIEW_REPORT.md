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

## Cross-simulator evidence and open issue

- Icarus RTL comparison at WIDTH=8: PASS, 159,453 cycles, 3,507,966 checks, zero errors (user-reported local result).
- Icarus gate-level comparison at WIDTH=8: NOT SIGNED OFF. A prior diagnostic run reported 4,128 mismatches. The root cause and corrected rerun are not present in this repository. The diagnostic testbench and exact netlist used for that comparison are not tracked, so the mismatch cannot responsibly be attributed to a specific RTL or synthesis defect from repository evidence alone.
- No gate-level equivalence PASS is claimed.

## Automated repository verification

Workflows: `.github/workflows/p2-verification.yml` (RTL verification) and `.github/workflows/sky130-asic.yml` (SKY130A implementation).

- Triggers: push to main, pull request to main, and manual dispatch.
- Installs Python, Yosys and a source build of Verilator v5.054.
- Runs `bash scripts/run_all.sh` and uploads logs and synthesis reports.
- The latest RTL CI run (commit `39ec480`) is building Verilator 5.054; the full regression has not started yet.
- A first SKY130A WIDTH=32 run completed all 81 LibreLane stages. Its logs report clean DRC, LVS, antenna and final setup/hold violation checks, but also max-slew warnings and generic fallback SDC usage.
- A project-specific provisional SDC and mapped-netlist gate-level regression have been added. The updated ASIC run is queued; its SDC timing and gate-level results are not yet verified.

## ASIC implementation and timing sign-off

Partially completed; final sign-off remains open:

- Target selected: SkyWater SKY130A for an open-source reference implementation, with the `sky130_fd_sc_hd` standard-cell library. The LibreLane workflow pins PDK revision `18519922fbe66f4bb44388c662ab9bb1daa19f53` and provisions it through Ciel; see `physical_design/SKY130A_IMPLEMENTATION.md`.
- The implementation config uses a provisional 100 ns (10 MHz) clock period. A project-specific provisional SDC now defines a 1 ns uncertainty, 5 ns input/output budgets and 5 fF output loads. These are explicit block-level assumptions, not approved system constraints; operating-corner and reset recovery/removal review remain outstanding.
- One successful SKY130A flow run completed technology mapping, floorplan, placement, CTS, routing and GDS generation; its logs report clean DRC, LVS, antenna and final setup/hold violation checks. Max-slew warnings were present, and this run used fallback SDC constraints. The exact mapped netlist, area and detailed timing reports still need artifact review from the run.
- The fresh run using the committed project-specific SDC and gate-level checker has not yet completed.
- FPGA implementation is not applicable without a specified target board and constraints.
- No public EDA Playground run URL is recorded.

## Completion statement

The repository contains a parameterized synthesizable RTL implementation, a frozen specification, a Python reference model, a multi-width self-checking testbench, assertions and coverage, mutation testing, generic Yosys synthesis scripts and reports, waveform evidence, and a one-command regression runner.

The verified scope includes the previously recorded RTL verification and generic synthesis, plus one completed SKY130A physical-flow run with reported DRC/LVS/antenna and final setup/hold checks. The project is **not fully signed off**: current RTL CI, the SDC-constrained physical rerun, gate-level trace comparison, max-slew warning disposition, artifact review and historical WIDTH=8 mismatch resolution remain open. Do not claim 100% completion, production ASIC sign-off, timing closure, or gate-level equivalence until these items are closed with reproducible evidence.
