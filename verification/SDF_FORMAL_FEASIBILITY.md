# SDF Timing Simulation and Formal Equivalence — Feasibility

Status: investigation only. No SDF timing simulation or RTL-to-gate formal-equivalence result is claimed by this document.

## Existing implementation evidence

The isolated `p2-gate-width1-3` implementation artifacts contain, for WIDTH=1 and WIDTH=3:

- The final mapped gate netlist at `final/nl/programmable_timer.nl.v`.
- The final timing models at `final/lib/<corner>/programmable_timer__<corner>.lib`.
- Nine corner-specific SDF files at `final/sdf/<corner>/programmable_timer__<corner>.sdf`.
- Final DEF, ODB and metrics.

The representative `max_ss_100C_1v60` SDF files are SDF 3.0 with a 1 ns timescale. WIDTH=1 contains 980 CELL blocks, 946 IOPATH entries, 958 INTERCONNECT entries and 45 TIMINGCHECK entries. WIDTH=3 contains 1,102 CELL blocks, 1,071 IOPATH entries, 1,080 INTERCONNECT entries and 53 TIMINGCHECK entries. This confirms that the implementation flow generated delay and timing-check data; it does not prove that a simulator successfully annotated or exercised it.

The existing gate-level testbench is a zero-delay functional trace checker. The CI installs Icarus Verilog and uses functional SKY130 cell models with a unit-delay define. It does not invoke `$sdf_annotate`, select an SDF corner, check annotation coverage, or run timing-aware stimulus. Its PASS result must not be described as SDF timing simulation.

## SDF simulator requirements

A valid timing-simulation run must use a simulator that supports the SDF constructs actually present in the generated files, including:

- SDF 3.0 CELL / ABSOLUTE delay data.
- Cell IOPATH delays.
- INTERCONNECT delays.
- TIMINGCHECK constructs (the representative SDFs contain 45 and 53 entries).
- Correct hierarchy matching against `final/nl/programmable_timer.nl.v`.
- Timing checks enabled, with annotation warnings/errors captured and reviewed.

Icarus Verilog's current role in this repository is functional gate-level simulation only. It is not accepted as a substitute for complete SDF annotation and timing-check simulation. Verilator's normal timing mode is likewise not presumed to provide full SDF support. Do not mark this task complete merely because a simulator accepts the `$sdf_annotate` system task or because a run exits zero.

A simulator and version must be selected and qualified against all SDF constructs above before adding a CI job. Any proprietary or separately licensed simulator must be installed and licensed by the repository owner; this repository must not silently download, redistribute, or assume acceptance of a simulator license. The CI job should be opt-in until the simulator and license are provisioned.

## Formal-equivalence requirements

No RTL-to-gate formal equivalence has been run. A future run must compare the frozen RTL for the same WIDTH against the exact `final/nl/programmable_timer.nl.v` from that implementation run, using the matching SKY130A HD cell definitions or Liberty models.

Before claiming a proof, the flow must establish:

1. Correct parameter specialization and top-level port matching.
2. Correct interpretation of asynchronous reset and sequential cell semantics.
3. Supported models for every mapped cell in the final netlist.
4. A sequential-equivalence strategy that handles technology-mapped flops and any inserted buffers/inverters.
5. A proof result with all compare points discharged; unresolved, unmatched, or inconclusive partitions are failures, not passes.
6. Reproducible tool versions, commands, logs, and artifact provenance.

Generic Yosys synthesis already performed on the RTL is not RTL-to-gate formal equivalence. A successful functional trace simulation is not formal proof. Do not claim equivalence based only on matching top-level names or on a combinational compare of unmatched internal signals.

## Next qualification gate

Proceed only after a supported SDF-capable simulator and a supported sequential-equivalence toolchain are available. First qualify them on one representative WIDTH=1 artifact, inspect annotation and proof logs, then repeat for WIDTH=3. Keep this branch isolated from `main` until both flows are genuinely reproducible and reviewed.
