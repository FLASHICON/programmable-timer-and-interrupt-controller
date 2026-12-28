# SKY130A ASIC implementation plan

Status: open-source reference target configured; physical-design sign-off is not yet complete.

## Target and scope

- PDK: SkyWater SKY130A.
- Standard-cell library: `sky130_fd_sc_hd` (HD).
- RTL top: `programmable_timer`.
- RTL source: `rtl/programmable_timer.sv`.
- Frozen behavior: `specification/FROZEN_SPECIFICATION.md`.
- Physical implementation parameters: WIDTH=32 and WIDTH=8.
- Generic synthesis remains separately recorded for WIDTH=1, 3, 8 and 32.

This is an educational/reproducible open-PDK implementation target. It is not evidence of access to, compatibility with, or sign-off for any proprietary NVIDIA, Intel, AMD, or other foundry process.

## Initial timing assumption

The configuration uses a provisional 100 ns clock period (10 MHz) on `clk` to make an initial implementation experiment possible. This is an engineering assumption, not a frequency guarantee, a measured maximum frequency, or a system integration timing budget. Input/output delays, clock uncertainty, output loads, reset recovery/removal, and the intended operating corner still require engineering review before timing sign-off.

## Reproducible flow

- Configuration: `asic/openlane/config.json`.
- Provisional block SDC: `asic/openlane/constraints.sdc` (100 ns clock, 1 ns uncertainty, 5 ns input/output budgets, 5 fF output loads and a fanout limit of 8; assumptions pending system-level review).
- Workflow: `.github/workflows/sky130-asic.yml`.
- Flow engine: LibreLane Classic, pinned to 3.1.1.
- PDK revision: `18519922fbe66f4bb44388c662ab9bb1daa19f53`.
- PDK enablement: Ciel.
- Containerized EDA tools: Dockerized LibreLane invocation.

The workflow provisions the pinned SKY130 PDK and runs the RTL-to-GDS flow in a Docker container with TTY allocation disabled for non-interactive GitHub Actions. The flow uses the project SDC for PnR and signoff, then re-simulates `final/nl` against the SKY130 functional cell models. Design-repair margins (40%), a post-global-route repair pass and a fanout limit of 8 are set to reduce electrical-rule violations, and `sky130_fd_sc_hd__nor4_1` is excluded because it could not drive its routed net within library limits.

## Required evidence before sign-off

1. Successful elaboration and synthesis, with logs, warnings and inferred-latch checks reviewed.
2. Technology-mapped netlist and standard-cell area report for the selected library.
3. Floorplan, placement, clock-tree synthesis and routing completion.
4. OpenSTA setup/hold reports against reviewed project-specific SDC constraints and the intended timing corner.
5. Antenna, DRC and LVS reports, with zero unresolved violations for any claimed clean result.
6. Final GDS and matching netlist/DEF/LEF artifacts.
7. Gate-level re-simulation against the exact mapped netlist and SKY130 cell models.

The RTL uses asynchronous assertion and synchronous release on `rst_n`. Integration-level reset synchronization and recovery/removal assumptions must be reviewed before treating this as a production macro.

## Additional implementation experiment (WIDTH=1 and 3)

An optional matrix expansion was run on branch `p2-gate-width1-3`, commit `dd208dd9a195796f77d5e965dfac33f596314ac5` (GitHub Actions run #30: https://github.com/FLASHICON/programmable-timer-and-interrupt-controller/actions/runs/52321669252). Both widths completed LibreLane Classic SKY130A HD and exact mapped-netlist zero-delay functional re-simulation with zero errors. DRC, LVS, antenna, setup and hold violation counts were zero. The reports contain 35 unannotated nets per corner, so the timing slack is not fully annotated sign-off evidence. These additional widths are an optional branch experiment; the main-branch baseline remains WIDTH=8 and 32.

## Current status (WIDTH=8 and 32)

Evidence: https://github.com/FLASHICON/programmable-timer-and-interrupt-controller/actions/runs/52304739575

- Setup and hold: no violations.
- DRC, LVS, antenna: clean.
- Max slew and capacitance: no violations in any of the nine corners.
- Gate-level re-simulation: PASS, 0 errors (directed and random).
- Max fanout (limit 8): no violations; the clock trunk is buffered every 60 µm.
- Provisional: 100 ns clock, I/O budgets, loads, fanout limit and corners need system-level review, as does reset recovery/removal.
- The historical WIDTH=8 comparison (4,128 mismatches) cannot be reproduced exactly because its netlist and harness are not tracked.

## Verification limitations

- Gate-level re-simulation uses zero-delay functional cell models. LibreLane generated nine corner-specific SDF files for each WIDTH=1 and WIDTH=3 run, but SDF-annotated timing simulation has not been completed. Icarus has documented SDF limitations (including incomplete interconnect handling and unimplemented timing checks), so it is not treated as a full timing-signoff simulator for this flow.
- Formal equivalence has not been completed.
- The historical WIDTH=8 run with 4,128 mismatches cannot be reproduced exactly because its netlist and harness are not tracked; the current tracked-flow run passes, but the historical cause remains unknown.
- Timing constraints remain provisional and the WIDTH=1/3 reports include unannotated nets. No foundry or product sign-off is claimed.

## Sign-off policy

A successful generic Yosys synthesis is not SKY130A technology mapping. A completed place-and-route run is not sign-off unless timing, DRC and LVS are checked and reports are retained. Mark each stage PASS only when its actual tool result is available. Until then, report it as NOT RUN, BLOCKED, or FAILED with the actual reason.