# SKY130A ASIC implementation plan

Status: open-source reference target configured; physical-design sign-off is not yet complete.

## Target and scope

- PDK: SkyWater SKY130A.
- Standard-cell library: `sky130_fd_sc_hd` (HD).
- RTL top: `programmable_timer`.
- RTL source: `rtl/programmable_timer.sv`.
- Frozen behavior: `specification/FROZEN_SPECIFICATION.md`.
- Initial physical implementation parameter: WIDTH=32.
- Generic synthesis remains separately recorded for WIDTH=1, 3, 8 and 32.

This is an educational/reproducible open-PDK implementation target. It is not evidence of access to, compatibility with, or sign-off for any proprietary NVIDIA, Intel, AMD, or other foundry process.

## Initial timing assumption

The configuration uses a provisional 100 ns clock period (10 MHz) on `clk` to make an initial implementation experiment possible. This is an engineering assumption, not a frequency guarantee, a measured maximum frequency, or a system integration timing budget. Input/output delays, clock uncertainty, output loads, reset recovery/removal, and the intended operating corner still require engineering review before timing sign-off.

## Reproducible flow

- Configuration: `asic/openlane/config.json`.
- Workflow: `.github/workflows/sky130-asic.yml`.
- Flow engine: LibreLane Classic, pinned to 3.1.1.
- PDK revision: `18519922fbe66f4bb44388c662ab9bb1daa19f53`.
- PDK enablement: Ciel.
- Containerized EDA tools: Dockerized LibreLane invocation.

The workflow is intended to provision the pinned SKY130 PDK, run the RTL-to-GDS flow, and upload run artifacts. A workflow being queued or completing setup does not prove that synthesis, timing, routing, DRC, or LVS passed.

## Required evidence before sign-off

1. Successful elaboration and synthesis, with logs, warnings and inferred-latch checks reviewed.
2. Technology-mapped netlist and standard-cell area report for the selected library.
3. Floorplan, placement, clock-tree synthesis and routing completion.
4. OpenSTA setup/hold reports against reviewed SDC constraints and the intended timing corner.
5. Antenna, DRC and LVS reports, with zero unresolved violations for any claimed clean result.
6. Final GDS and matching netlist/DEF/LEF artifacts.
7. Gate-level re-simulation against the exact mapped netlist.

The RTL uses asynchronous assertion and synchronous release on `rst_n`. Integration-level reset synchronization and recovery/removal assumptions must be reviewed before treating this as a production macro.

## Existing open issue

A previous WIDTH=8 Icarus gate-level comparison reported 4,128 mismatches. The exact netlist and diagnostic testbench are not currently tracked in the repository, so the root cause is not established. No gate-level equivalence PASS is claimed. Do not make speculative RTL changes to hide this mismatch.

## Current blockers and status

- The LibreLane workflow has been added and its first run failed during the Python setup action before LibreLane installation or PDK provisioning. The failure was caused by pip caching being requested when the repository had no dependency manifest; that cache request has been removed.
- The workflow now includes a pinned SKY130 PDK enablement step. A new run must complete to establish whether the PDK provisioning and flow invocation work in GitHub Actions.
- No successful SKY130A technology mapping, standard-cell area, OpenSTA timing report, floorplan, placement, CTS, routing, DRC/LVS report, or GDSII result is currently available.
- The 10 MHz assumption is provisional and must not be presented as timing closure.

## Sign-off policy

A successful generic Yosys synthesis is not SKY130A technology mapping. A completed place-and-route run is not sign-off unless timing, DRC and LVS are checked and reports are retained. Mark each stage PASS only when its actual tool result is available. Until then, report it as NOT RUN, BLOCKED, or FAILED with the actual reason.