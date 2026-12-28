# Repository verification and implementation review

Updated 28 Dec 2026. The implementation and verification evidence described below are committed in the public GitHub repository. The opening addendum records the user's machine run; the historical sandbox section is retained as historical context and must not be treated as the source of the user's measured results.

## Current repository state

- Canonical frozen specification: `specification/FROZEN_SPECIFICATION.md`.
- RTL source remains at `rtl/programmable_timer.sv`; `rtl` is the standard industry abbreviation for register-transfer-level design.
- GitHub Actions workflow: `.github/workflows/p2-verification.yml`. It is configured for pushes to `main`, pull requests, and manual runs. Its first successful run is not yet confirmed in this report.
- The WIDTH=8 Icarus gate-level comparison previously reported 4,128 mismatches. This remains an open sign-off item; no gate-level equivalence or full gate-level simulation PASS is claimed.
- No target standard-cell Liberty/SDC setup or OpenSTA timing result is currently included. Generic Yosys synthesis is not physical-design or timing sign-off.
- FPGA implementation and a published EDA Playground run are outside the currently evidenced deliverables.

## User-machine regression evidence (27 Dec 2026)

Final regression: PASS (exit 0), Verilator 5.054, Yosys 0.33. Evidence: `logs/user_final_full_run.log`.

- Model: 30/30 tests; 846162 checks; model mutations 22/22.
- Lint: WIDTH 1, 3, 8, 32 clean. Directed and both random simulations PASS.
- Coverage: 40 user covers and 125 covergroup bins, zero-hit count 0; line 52/52, branch 112/112, expression 200/200, toggle 1312/1408 (93.2%).
- RTL mutations: 36/36 non-equivalent killed; 2 equivalent survivors justified. Inventory 38/38.
- Yosys: WIDTH 1: 332 cells/45 FF; WIDTH 3: 368/53; WIDTH 8: 465/73; WIDTH 32: 956/169. All widths: 0 latches, 0 warnings.
- Toggle points not hit: 96; their causes are not established.
- No sky130 mapping, STA, or gate-level equivalence sign-off is claimed.

---

# Project 02 - Implementation Review Report (for independent review)

Status: implementation complete in Claude's sandbox. NOT pushed to GitHub. All numbers below come from tool output in `logs/sandbox/`.
They are sandbox results, not results from the user's machine. The user must run `scripts/run_all.sh` and compare.

## 1. Content
| Path | Purpose |
|---|---|
| specification/FROZEN_SPECIFICATION.md | frozen spec (unchanged since approval) |
| model/ref_model.py | approved reference model. Only change since approval: `Out.post_regs` added and sampling phase documented in the header |
| rtl/programmable_timer.sv | synthesizable RTL, parameter WIDTH 1..32, elaboration `$error` outside that range |
| tb/tb_top.sv | trace-compare testbench: 4 DUT instances (WIDTH 1, 3, 8, 32) in one build |
| tb/timer_sva.sv, timer_cov.sv, timer_bind.sv | 32 SVA assertions and 40 covers, native covergroup, bound into the DUT |
| scripts/gen_trace.py | writes stimulus and expected traces from the Python model |
| scripts/report_cov.py | parses the simulator's coverage.dat |
| scripts/mutants.py, mutation_test.py | 36 non-equivalent + 2 equivalent mutants and the harness |
| synth/run_synth.sh | generic Yosys, fails on latches/warnings |
| scripts/run_all.sh | one-command reproduction |
| mutants/*.diff | the exact edit of every mutant |

## 2. Sampling phase (answers the reviewer request)
Inputs change at the falling edge. Check 1, 4 ns before the rising edge: `rdata` and all nine register values (`dut.rd_all[i]`) must equal the previous cycle's post-edge values (zero in a reset cycle, which proves the asynchronous reset) and `rdata` must equal the model.
Check 2, 1 ns after the rising edge: all nine register values, `overflow_event`, `compare_event`, `irq`, `IRQ_ID` against the model's `post_regs` and flags. `post_regs` of cycle n equals `pre_regs` of cycle n+1.

## 3. Results (sandbox, Verilator 5.055)
- Model: 30/30 tests, 846,162 checks; model mutation 22/22 (re-run after the `post_regs` change).
- Lint `-Wall`: clean for WIDTH 1, 3, 8, 32. WIDTH 0 and 33: elaboration error raised (also in Yosys for 33).
- Trace compare, 0 errors in all runs (per cycle: 10 pre-edge + 13 post-edge checks):

| Run | cycles per instance | W1 | W3 | W8 | W32 |
|---|---|---|---|---|---|
| directed (18 scenario groups) | ~159.4k | PASS | PASS | PASS | PASS |
| random seed 1 | 302k / 304k / 1,016k / 1,017k | PASS | PASS | PASS | PASS |
| random seed 2 | 302k / 304k / 1,016k / 1,016k | PASS | PASS | PASS | PASS |

  Total compared checks 136,051,670 (directed 14,671,332; seed 1 60,693,136; seed 2 60,687,202). Exact lines: `logs/sandbox/sandbox_sim.log`.
- SVA: no assertion failed on the clean RTL. Verilator reports assertion failures but not pass counts, so every implication assertion has a companion cover of its antecedent. 40 user covers, all with count > 0 in all four widths (`sandbox_coverage_report.txt`). A first version of `a_reset_vals` was vacuous (the default `disable iff` masked it); this check found it and it was fixed.
- Covergroup: 125 legal bins, all hit in all widths (9 impossible cross bins "event while not counting" are `ignore_bins`).
- RTL code coverage (Verilator, merged runs): line 140/140, branch 156/156, expression 200/200, toggle 1312/1408 (93.2%). The 96 unhit toggle points are rdata bits above max(WIDTH,16) that are constant 0 for the narrow instances (inferred, not separately proven).
- Mutation: 36/36 non-equivalent mutants killed, 2/2 equivalent mutants survived with written justification (`logs/sandbox/sandbox_mutation_report.md`, per-mutant edit in `mutants/`). Every kill was by trace-compare; most also by an SVA. A mutant that fails to compile is counted as invalid, never as killed.
- Yosys generic synthesis (`synth -flatten`, `check -assert`): latches 0, warnings 0 (the informational "ABC: network is combinational" note is excluded and documented in the script).

| WIDTH | cells | flip-flops |
|---|---|---|
| 1 | 319 | 45 |
| 3 | 341 | 53 |
| 8 | 445 | 73 |
| 32 | 925 | 169 |

## 4. Honest limits
- One simulator (Verilator, 2-state). Not cross-checked on Icarus or a commercial tool.
- No sky130 mapping or STA yet (needs the user's liberty file).
- Directed scenarios compare against the model; their expected values are not hand-derived (the model's own tests are).
- Python model and RTL were written by the same author (Claude), from the same frozen spec; independence is of code, not of authorship. Reviewer attention is most useful on spec rules 4.5, 4.8 and 4.9.
- README of the repo is unchanged and still contains 17 TBD cells and the wrong username; fill happens only after the user's own run.

## 5. User run
`cd` into the unzipped folder, then `bash scripts/run_all.sh` (needs python3, verilator 5.x, yosys; about 5 to 10 minutes including mutation). Logs appear as `logs/user_*.log`. Expected last line: `RUN_ALL: ALL CHECKS PASSED`.
