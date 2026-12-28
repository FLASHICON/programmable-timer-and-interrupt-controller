# SDF Timing Simulation and Formal Equivalence — Qualification Status

Status: qualification in progress. No SDF timing-simulation or RTL-to-gate formal-equivalence PASS is claimed.

## Exact implementation artifacts inspected

The WIDTH=1 and WIDTH=3 GitHub Actions artifacts from workflow run #30 were downloaded and inspected. Each contains the final mapped netlist, nine corner-specific SDF files, timing libraries, DEF/ODB and metrics.

For the representative `max_ss_100C_1v60` final SDF:

| Item | WIDTH=1 | WIDTH=3 |
|:--|--:|--:|
| SDF version / timescale | 3.0 / 1 ns | 3.0 / 1 ns |
| CELL / INSTANCE blocks | 490 | 551 |
| IOPATH entries | 946 | 1,071 |
| INTERCONNECT entries | 958 | 1,080 |
| TIMINGCHECK entries | 45 | 53 |
| Conditional COND entries | 0 | 0 |
| Final mapped netlist instances | 1,163 | 1,330 |
| Distinct mapped cell types | 71 | 74 |

This confirms that the SDF contains cell delay, interconnect delay and timing-check data. It does not prove that a simulator has annotated or exercised those data.

The final netlists also contain physical-only tap, decap and fill instances (658 at WIDTH=1; 764 at WIDTH=3). Any formal logical view must identify and exclude only these non-functional physical-only instances, while retaining all logic, tie, buffer and sequential cells. The original implementation artifacts must remain unchanged.

## SDF simulator qualification

The current gate-level CI uses Icarus Verilog with functional SKY130 models and a unit-delay define. Its testbench checks functional traces; it does not annotate SDF or run the timing checks. It is not an SDF timing-simulation PASS.

LibreLane's timing-closure guide recommends CVC for SDF-annotated gate-level simulation because Icarus has limited SDF support and Verilator does not provide the required SDF support. CVC's documented command-line support includes SDF annotation, maximum/typical/minimum delay selection, a separate SDF log and verbose annotation output. References:

- https://librelane.readthedocs.io/en/stable/usage/timing_closure/index.html
- https://github.com/cambridgehackers/open-src-cvc
- https://www.tachyon-da.com/licensing-faq/

OSS CVC is distributed under a modified Artistic license. The vendor states it is free for electronic design, but users must read and accept the license terms before downloading or using it. This workflow must not silently accept a license, fetch and execute an unreviewed simulator binary, or redistribute the simulator. The repository owner must explicitly confirm acceptance and provision a reviewed CVC build before CVC-based CI is enabled.

A valid timing run must:
1. Use the exact final mapped netlist and matching SKY130A HD Verilog cell models from the same PDK revision.
2. Annotate one explicit corner SDF at the correct DUT hierarchy; select and record min/typ/max consistently.
3. Preserve timing checks (do not use a no-timing-check option).
4. Capture verbose annotation output and a separate SDF log; fail on annotation errors or unreviewed missing timing arcs.
5. Run the trace with a period and stimulus setup/hold margins consistent with the selected SDF corner and reviewed constraints.
6. Report functional mismatches separately from simulator timing-check violations.
7. Repeat at WIDTH=1 and WIDTH=3. SDF simulation supplements STA; it does not replace STA or constitute product/foundry sign-off.

No CVC timing simulation has been run yet. No simulator license has been accepted on the repository owner's behalf.

## Formal-equivalence qualification

No RTL-to-gate formal equivalence has been run.

The final mapped netlists use SKY130A HD cells and include physical-only tap, decap and fill cells. A proof flow must use the exact same-width RTL and exact final netlist, plus functional models for every logical mapped cell. It must also preserve asynchronous reset semantics and correctly handle technology-mapped flops, inserted inverters/buffers and tie cells.

Generic Yosys synthesis of the RTL, a gate-level trace match, or a combinational compare of top-level names is not formal equivalence. A valid result must:
- specialize the frozen RTL at the same WIDTH as the mapped netlist;
- establish complete cell-model coverage and reject unresolved/unknown logical cells;
- create a sequential-equivalence problem with a documented reset/initial-state strategy;
- discharge every required compare point, with no unmatched or inconclusive partitions;
- retain exact source/netlist/model hashes, tool versions, commands and proof logs;
- run for WIDTH=1 and WIDTH=3 independently.

Yosys provides equivalence passes such as `equiv_make`, `equiv_simple` and `equiv_induct`, but these commands alone do not guarantee a valid proof. In particular, temporal induction has explicit assumptions about synchronized compare points. The mapped SKY130 netlist's internal state names and physical-only cells must be handled deliberately; a successful command exit without complete compare-point status is not a PASS.

References:
- https://yosyshq.readthedocs.io/projects/yosys/en/latest/cmd/index_passes_equiv.html
- https://yosyshq.readthedocs.io/projects/yosys/en/0.38/cmd/equiv_make.html

## Other sign-off limitations

The existing SDC remains provisional: 100 ns clock, 1 ns uncertainty, 5 ns I/O budgets and 5 fF output load. Separate input minimum delays, actual driving cells, receiver setup/hold budgets, integration reset recovery/removal assumptions and system-level timing budgets are not available. These values must not be invented or silently changed.

The WIDTH=1/3 timing reports also contain 35 unannotated nets per corner. The historical WIDTH=8 gate-level mismatch (4,128 errors) remains unreproduced because its original netlist and harness are not tracked.

## Next gates

1. Repository owner explicitly accepts the OSS CVC modified Artistic license and provisions a reviewed CVC build. Then qualify SDF annotation and timing-aware trace simulation on WIDTH=1 before WIDTH=3.
2. Build and validate a sequential-equivalence flow using the exact final netlists and matching cell models. Prove WIDTH=1 first, then WIDTH=3.
3. Keep both advanced checks marked NOT RUN until their complete logs and artifact provenance support a genuine PASS.
4. Keep this work isolated from `main` until it is reviewed. No changes to the frozen specification or provisional SDC are authorized by this report.


## Safe offline artifact audit (28 December 2026)

A second static audit was performed directly against both downloaded GitHub Actions implementation ZIPs. No proprietary simulator, license-gated tool, network-fetched executable, or repository workflow was invoked.

For the final `max_ss_100C_1v60` SDF and final logical netlist:

| Static item | WIDTH=1 | WIDTH=3 |
|:--|--:|--:|
| SDF CELL blocks | 490 | 551 |
| SDF INSTANCE blocks | 490 | 551 |
| IOPATH records | 946 | 1,071 |
| INTERCONNECT records | 958 | 1,080 |
| TIMINGCHECK blocks | 45 | 53 |
| SETUP records | 90 | 106 |
| HOLD records | 90 | 106 |
| WIDTH records | 135 | 159 |
| RECOVERY / REMOVAL records | 45 / 45 | 53 / 53 |
| Conditional COND records | 0 | 0 |
| Final mapped netlist cell instances | 1,163 | 1,330 |
| Distinct SKY130 HD cell types | 71 | 74 |

The final netlists include physical-only tap, decap and fill cells in addition to logical cells. These physical-only cells must not be mistaken for functional logic during formal model coverage checks. The artifact ZIPs do not include the complete SKY130 Verilog simulation model source files, so a self-contained formal or SDF simulation cannot be run from these ZIPs alone.

The current execution environment was also checked for `yosys`, `yosys-smtbmc`, `cvc`, `iverilog`, `verilator` and `openroad`; none is installed in this environment. Consequently, no local tool run or proof was attempted. This is an environment limitation, not evidence that the user's machine lacks those tools.

Safe work completed: artifact contents, SDF timing-check record classes, final netlist instance counts and logical cell-type diversity have been inspected. No repository CI workflow was modified, no simulator was downloaded or executed, no license was accepted, and no SDF/formal PASS is claimed.


## Full-corner SDF-to-netlist structural coverage audit (28 December 2026)

The downloaded WIDTH=1 and WIDTH=3 implementation archives were audited across **all nine final SDF corners per width** using `scripts/audit_sdf_coverage.py`. Result: **18/18 corner files PASS**.

For every corner, the audit:
- parses the exact final mapped netlist and final corner SDF;
- requires every logical mapped SKY130 HD instance to appear exactly once in SDF with the same cell type;
- rejects missing, extra, duplicate or cell-type-mismatched timed instances;
- excludes only the identified physical-only tap/fill/decap cells and SKY130 tie cells from timed-instance coverage;
- reports IOPATH and INTERCONNECT record counts.

| Width | Final netlist instances | SDF timed instances per corner | Physical/tie instances excluded | IOPATH per corner | INTERCONNECT per corner | Corners passed |
|---|---:|---:|---:|---:|---:|---:|
| 1 | 1,163 | 489 | 674 | 946 | 958 | 9/9 |
| 3 | 1,330 | 550 | 780 | 1,071 | 1,080 | 9/9 |

Reproduction (using the two GitHub Actions artifact ZIPs from run #30):

```sh
python3 scripts/audit_sdf_coverage.py p2-sky130a-librelane-w1.zip p2-sky130a-librelane-w3.zip
```

This result establishes structural SDF instance coverage against the corresponding final netlists. It does **not** establish successful simulator annotation, delay-value correctness, timing-check execution, timing-aware functional behavior, or RTL-to-gate formal equivalence. Those qualification gates remain NOT RUN.
