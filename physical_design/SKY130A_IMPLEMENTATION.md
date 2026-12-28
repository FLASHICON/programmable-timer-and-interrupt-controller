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
- Provisional block SDC: `asic/openlane/constraints.sdc` (100 ns clock, 1 ns uncertainty, 5 ns input/output budgets and 5 fF output loads; assumptions pending system-level review).
- Workflow: `.github/workflows/sky130-asic.yml`.
- Flow engine: LibreLane Classic, pinned to 3.1.1.
- PDK revision: `18519922fbe66f4bb44388c662ab9bb1daa19f53`.
- PDK enablement: Ciel.
- Containerized EDA tools: Dockerized LibreLane invocation.

The workflow provisions the pinned SKY130 PDK and runs the RTL-to-GDS flow in a Docker container with TTY allocation disabled for non-interactive GitHub Actions. The first completed WIDTH=32 run finished all 81 LibreLane stages; its logs report clean DRC, LVS, antenna, and final setup/hold violation checks. The flow emitted warnings for max slew and used generic fallback SDC files because project-specific PNR/signoff SDC files were not yet configured. A project-specific provisional SDC has now been added and is being exercised in a fresh run. The new workflow also locates the mapped netlist and attempts interface-level gate re-simulation against SKY130 cell models.

## Required evidence before sign-off

1. Successful elaboration and synthesis, with logs, warnings and inferred-latch checks reviewed.
2. Technology-mapped netlist and standard-cell area report for the selected library.
3. Floorplan, placement, clock-tree synthesis and routing completion.
4. OpenSTA setup/hold reports against reviewed project-specific SDC constraints and the intended timing corner.
5. Antenna, DRC and LVS reports, with zero unresolved violations for any claimed clean result.
6. Final GDS and matching netlist/DEF/LEF artifacts.
7. Gate-level re-simulation against the exact mapped netlist and SKY130 cell models.

The RTL uses asynchronous assertion and synchronous release on `rst_n`. Integration-level reset synchronization and recovery/removal assumptions must be reviewed before treating this as a production macro.

## Existing open issue

A previous WIDTH=8 Icarus gate-level comparison reported 4,128 mismatches. The exact old netlist and its comparison harness are not available in the repository, so that historical result's root cause is not established. A new interface-only gate trace testbench (`tb/tb_gate_top.sv`) and runner (`scripts/run_gate_trace.sh`) have now been committed. This avoids probing RTL-only internal signals that synthesis may optimize away. The runner requires the actual mapped WIDTH=32 netlist and its standard-cell Verilog models; no gate-level PASS is claimed until it is run against the exact flow output.

## Current blockers and status

- One WIDTH=32 SKY130A implementation completed all 81 LibreLane stages. Its logs report clean DRC, LVS, antenna and final setup/hold violation checks. Max-slew warnings remain, and the run used generic fallback SDC constraints.
- A project-specific provisional SDC has been committed and is being exercised by a fresh physical run. Its timing and electrical-rule results are not yet verified.
- The latest ASIC workflow includes a gate-level trace comparison against the mapped WIDTH=32 netlist and SKY130 standard-cell models. That step has not yet produced a verified PASS.
- The historical WIDTH=8 gate-level comparison still has 4,128 unexplained mismatches; its exact old netlist and harness are unavailable, so it cannot be closed by assumption.
- The 100 ns clock period and IO budgets are provisional block-level assumptions. System-level timing, operating-corner, reset recovery/removal and electrical constraints require review.
- This open-PDK educational flow is not proprietary commercial-foundry or product-level sign-off.

## Sign-off policy

A successful generic Yosys synthesis is not SKY130A technology mapping. A completed place-and-route run is not sign-off unless timing, DRC and LVS are checked and reports are retained. Mark each stage PASS only when its actual tool result is available. Until then, report it as NOT RUN, BLOCKED, or FAILED with the actual reason.