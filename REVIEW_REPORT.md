# P2 Engineering Verification and Sign-off Report

Updated: 28 December 2026

This report distinguishes measured results, configured automation, and outstanding sign-off. A generic synthesis PASS is not ASIC physical-design sign-off.

## Design identity

- Project: Programmable Timer and Interrupt Controller
- RTL: `rtl/programmable_timer.sv`
- Top module: `programmable_timer`
- Language: SystemVerilog
- Frozen specification: `specification/FROZEN_SPECIFICATION.md`
- Supported parameter values: WIDTH = 1 to 32 (verified at 1, 3, 8 and 32)
- Interface: simple 32-bit read/write register interface; this is not an APB or AXI bus implementation.

## Previously recorded user-machine regression

Source evidence: `logs/user_final_full_run.log`, `logs/user_coverage_report.txt`, `logs/user_mutation_report.md`, and `logs/user_synth.log`.

- Full regression: PASS; 30/30 model tests and 846,162 model checks.
- Model mutation testing: 22/22.
- Verilator lint: clean for WIDTH 1, 3, 8 and 32.
- Directed and two randomized RTL trace runs: PASS.
- SVA and functional coverage: 40 user coverpoints and 125 native covergroup bins; no uncovered bins reported.
- RTL code coverage: line 52/52 (100%), branch 112/112 (100%), expression 200/200 (100%), toggle 1312/1408 (93.2%). Raw toggle coverage is 93.2%, not 100%; see the analysis below.
- RTL mutation testing: 36/36 non-equivalent mutants killed; 2 equivalent mutants survived with written justifications.
- Generic Yosys synthesis: PASS for all four widths; no latches or warnings reported.

| WIDTH | Generic cells | DFFE | DFF | Total flip-flops |
|---:|---:|---:|---:|---:|
| 1 | 332 | 41 | 4 | 45 |
| 3 | 368 | 49 | 4 | 53 |
| 8 | 465 | 69 | 4 | 73 |
| 32 | 956 | 165 | 4 | 169 |

These are generic Yosys cell counts, not foundry standard-cell area.

## Toggle coverage analysis

All 96 unhit points are structurally unreachable.

- `rdata` is 32 bits. Registers of WIDTH bits are zero-extended, PRESCALE is 16 bits and the other registers use at most 4 bits. So for WIDTH of 16 or less, `rdata[31:16]` is always 0.
- That gives 16 bits x 2 directions x 3 instances (WIDTH=1, 3, 8) = 96 points that cannot toggle.
- The total is 1408, so at most 1312 points can be hit. 1312 were hit: every reachable point is covered.

This follows from the RTL and the recorded totals. No test, exclusion or RTL change was made, and the reported figure stays 93.2%.

## Constraint (SDC) review

Desk review of `asic/openlane/constraints.sdc`. The file was not changed, so the recorded timing results still apply to it.

| Item | Observation | Needed from the system |
|:--|:--|:--|
| Clock | 100 ns, 1 ns uncertainty (applied to setup and hold) | Real frequency and jitter |
| Input delay | 5 ns with no separate `-min`, so hold on inputs assumes data never changes earlier than 5 ns after the edge | Minimum arrival time; then add `set_input_delay -min` |
| Output delay | 5 ns | Receiver setup and hold budgets |
| Load and drive | 5 fF output load; input transition 0.1 ns, no driving cell | Real loads and drivers |
| Reset | `rst_n` is timed as a 5 ns input; synchronous release is left to the integrator | Reset synchronizer and recovery/removal budget |
| Paths | `addr` and `re` to `rdata` is combinational, covered by the input and output delays | Bus timing budget |

Specification note: section 3 makes `rdata` combinational from `addr`, while section 4 rule 11 ends with "There is no input-to-output path". The RTL follows section 3. The sentence is read as applying to `irq` and `IRQ_ID` only; the frozen specification was not changed.

## Acceptance criteria (frozen specification, section 5)

| # | Criterion | Status | Evidence |
|:-:|:--|:-:|:--|
| 1 | Reference model compared every cycle | PASS | `tb/tb_top.sv`, regression log |
| 2 | Directed tests | PASS | Model tests 30/30, directed trace |
| 3 | Random traffic, cycle minimums, two seeds | PASS | `scripts/run_all.sh` sets 1,000,000 (WIDTH=8, 32) and 300,000 (WIDTH=1, 3), seeds 1 and 2; log shows PASS |
| 4 | SVA with covers | PASS | Coverage report |
| 5 | Functional coverage | PASS | 40 covers, 125 bins, none unhit |
| 6 | Mutation testing | PASS | 36/36 non-equivalent killed, 2 justified |
| 7 | WIDTH 0 and 33 rejected | PASS | Regression log |
| 8 | Yosys synthesis, no latches | PASS | `logs/user_synth.log` |
| 9 | README cells and username | PASS | No TBD cells; author `dhruvalmistry07` |
| 10 | `run_all.sh` exits 0 on the user's machine | PASS | `logs/user_final_full_run.log`; later changes to its inputs are a comment, a script path and optional waveform dumping |

Items outside section 5 (not mandatory): WIDTH=1 and 3 SKY130A implementation and zero-delay gate-level re-simulation have since completed on the optional `p2-gate-width1-3` branch (workflow run #30); SDF timing simulation (NOT RUN), formal equivalence (NOT RUN), PDK/Liberty and IR-drop warnings (open), historical WIDTH=8 mismatch (exact old netlist/harness not reproducible).


## CI regression (GitHub Actions, 28 December 2026)

`bash scripts/run_all.sh`: PASS. Model 30/30 tests (846,162 checks), model mutation 22/22, lint clean for WIDTH 1/3/8/32, directed and two random RTL traces PASS, 40 cover points and 125 covergroup bins with none unhit, line/branch/expression coverage 100%, toggle 93.2%, RTL mutation 36/36 non-equivalent killed (2/2 equivalent survivors), Yosys synthesis with no latches or warnings.

## Gate-level re-simulation

Netlists: `final/nl/programmable_timer.nl.v` for WIDTH=8 and WIDTH=32 (SKY130A HD), functional cell models, Icarus Verilog 12. Evidence: https://github.com/FLASHICON/programmable-timer-and-interrupt-controller/actions/runs/52304739575

| WIDTH | Directed | Random (seed 8675309) |
|---:|:--|:--|
| 8 | PASS, 159,453 cycles, 637,812 checks, 0 errors | PASS, 101,638 cycles, 406,552 checks, 0 errors |
| 32 | PASS, 159,597 cycles, 638,388 checks, 0 errors | PASS, 101,686 cycles, 406,744 checks, 0 errors |

A deliberately corrupted expected value is reported as FAIL. The separate WIDTH=1 and WIDTH=3 results are recorded below.

Causes fixed:

1. The testbench connected `VPWR`/`VGND` to the `nl` netlist, which has no power ports, so elaboration failed.
2. The cell models were compiled without `FUNCTIONAL`, so sequential outputs stayed unknown (X). The CI job repeats the run without it: 487,182 errors (WIDTH=8) and 487,686 (WIDTH=32), against 0 with it.
3. The reset pulse and post-edge sample time were adjusted for the flip-flop model delay.

Historical WIDTH=8 result (4,128 mismatches, user-reported): its netlist and harness are not tracked, so that exact count has not been reproduced and its cause is not established. The current WIDTH=8 netlist passes.

## Automated repository verification

- `.github/workflows/p2-verification.yml`: runs on push and pull request to main and on manual dispatch.
- `.github/workflows/sky130-asic.yml`: runs when RTL, constraints, flow or gate-level files change, and on manual dispatch. It now prints signoff metrics and STA checks into the job log.

## SDF artifact inspection

The WIDTH=1 and WIDTH=3 LibreLane run artifacts each contain nine final corner-specific SDF files. In the representative `max_ss_100C_1v60` files, WIDTH=1 contains 490 cell entries, 946 IOPATH entries and 958 INTERCONNECT entries; WIDTH=3 contains 551 cell entries, 1,071 IOPATH entries and 1,080 INTERCONNECT entries. The SDF files contain no conditional (`COND`) entries. This confirms SDF generation, not successful SDF annotation or timing simulation. The artifacts are available from [workflow run #30](https://github.com/FLASHICON/programmable-timer-and-interrupt-controller/actions/runs/52321669252).

Icarus Verilog is not currently accepted as a full timing-signoff simulator for this flow: its SDF support has documented limitations, including incomplete INTERCONNECT handling and unimplemented timing checks. A timing simulation must use a simulator with the required SDF and timing-check support, and must report annotation coverage and timing-check results. See the [Icarus SDF limitations](https://github.com/steveicarus/iverilog/issues/943).

## Additional SKY130A implementation (WIDTH=1 and 3)

Optional experiment on branch `p2-gate-width1-3`, commit `dd208dd9a195796f77d5e965dfac33f596314ac5`. GitHub Actions workflow run #30: https://github.com/FLASHICON/programmable-timer-and-interrupt-controller/actions/runs/52321669252

| Result | WIDTH=1 | WIDTH=3 |
|:--|:--|:--|
| Gate-level directed trace | PASS, 159,411 cycles, 637,644 checks, 0 errors | PASS, 159,423 cycles, 637,692 checks, 0 errors |
| Gate-level random trace | PASS, 100,648 cycles, 402,592 checks, 0 errors | PASS, 101,314 cycles, 405,256 checks, 0 errors |
| Setup slack at provisional 100 ns clock | +83.875 ns | +84.726 ns |
| Setup / hold violations | 0 / 0 | 0 / 0 |
| DRC / LVS / antenna violations | 0 / 0 / 0 | 0 / 0 / 0 |
| Final standard-cell instances | 1,163 | 1,330 |

Both jobs also passed the workflow's sign-off metric and electrical-violation context steps, and uploaded their implementation artifacts. The timing metrics report 35 unannotated nets per corner; therefore these slack values are not fully annotated timing sign-off. The gate-level tests use zero-delay functional SKY130 cell models and are not SDF timing simulations or formal equivalence proofs. This optional branch experiment does not alter the main-branch acceptance baseline.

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

Not done: review of clock period, I/O budgets and operating corner against a real system; reset recovery/removal review; SDF-annotated timing simulation; formal equivalence. The WIDTH=1 and WIDTH=3 LibreLane artifacts do contain nine corner-specific SDF files each (generated by OpenSTA), but no SDF simulation has been run.

## Completion statement

The repository contains a parameterized synthesizable RTL implementation, a frozen specification, a Python reference model, a multi-width self-checking testbench, assertions and coverage, mutation testing, generic Yosys synthesis scripts and reports, waveform evidence, and a one-command regression runner.

RTL verification, generic synthesis, the SKY130A flow and WIDTH=8/32 gate-level re-simulation have passing evidence. No electrical-rule violations remain. This is **not** foundry or product sign-off: the constraints are provisional and the items under "Not done" are open.
