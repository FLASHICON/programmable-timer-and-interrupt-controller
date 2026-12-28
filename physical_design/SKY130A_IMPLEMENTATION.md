# SKY130A ASIC implementation plan

Status: target selected for the open-source reference implementation; physical-design sign-off is not yet complete.

## Target and scope

- PDK: SkyWater SKY130A.
- RTL top: `programmable_timer`.
- RTL source: `rtl/programmable_timer.sv`.
- Frozen behavior: `specification/FROZEN_SPECIFICATION.md`.
- Parameter configurations already covered by generic synthesis: WIDTH=1, 3, 8 and 32.

This is an educational/reproducible open-PDK implementation target. It is not evidence of access to, compatibility with, or sign-off for any proprietary NVIDIA, Intel, AMD, or other foundry process.

## What must be completed

1. Install and pin a SKY130A PDK revision and record its source/version.
2. Select the exact SKY130A standard-cell library variant and timing corner.
3. Obtain the matching Liberty files and technology LEF/LEF files.
4. Set a real clock period and input/output delay assumptions from the intended system integration. The frozen RTL specification does not define a clock frequency or external timing budget; these must not be guessed.
5. Run technology mapping and preserve the mapped netlist and synthesis logs.
6. Run static timing analysis with the matching Liberty corner and reviewed SDC.
7. Run floorplanning, placement, clock-tree synthesis and routing using a pinned OpenROAD/OpenLane flow.
8. Run DRC and LVS with the matching technology setup; resolve all violations.
9. Archive machine-readable reports, tool versions, configuration, netlist and final GDSII.
10. Re-run gate-level simulation against the exact mapped netlist. The previously reported WIDTH=8 comparison has 4,128 mismatches and remains unresolved; do not treat it as a pass.

## Current blockers

- No PDK installation or pinned SKY130A revision is present in this repository.
- No selected library variant/corner or matching Liberty/LEF files are present.
- No system clock period or external input/output timing budget is specified.
- No SDC, technology-mapped netlist, STA report, floorplan, routed database, DRC/LVS report or GDSII is present.
- The WIDTH=8 gate-level mismatch has not been diagnosed from the exact netlist and testbench.

## Sign-off policy

A successful generic Yosys synthesis is not SKY130A technology mapping. A completed place-and-route run is not sign-off unless timing, DRC and LVS are checked and the reports are retained. Mark each stage PASS only when its actual tool result is available. Until then, report it as NOT RUN or BLOCKED.

## Required timing input

Before writing an executable SDC, obtain the intended timer peripheral clock period and integration-level input/output delay budget. Do not substitute an arbitrary clock value merely to make the flow run.
