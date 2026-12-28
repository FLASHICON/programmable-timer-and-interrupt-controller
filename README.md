<div align="center">

<img src="P2B.png" alt="Programmable Timer and Interrupt Controller poster" width="800"/>

<img src="https://capsule-render.vercel.app/api?type=waving&color=0:0a0e17,60:78350f,100:fbbf24&height=240&section=header&text=Programmable%20Timer%20and%20Interrupt%20Controller&fontSize=38&fontColor=ffffff&animation=fadeIn&fontAlignY=38&desc=SystemVerilog%20RTL%20Design%20-%20Digital%20VLSI%20and%20ASIC&descSize=18&descAlignY=58" alt="Programmable Timer and Interrupt Controller banner" width="100%"/>

<b>A synthesizable, register-mapped programmable timer with overflow detection, automatic reload and maskable interrupt generation, written in SystemVerilog.</b>

<br/>

![HDL](https://img.shields.io/badge/HDL-SystemVerilog-fbbf24?style=for-the-badge&labelColor=0a0e17)
![Simulator](https://img.shields.io/badge/Simulator-Verilator-fcd34d?style=for-the-badge&labelColor=0a0e17)
![Waveform](https://img.shields.io/badge/Waveform-GTKWave-f59e0b?style=for-the-badge&labelColor=0a0e17)
![Synthesis](https://img.shields.io/badge/Synthesis-Yosys-d97706?style=for-the-badge&labelColor=0a0e17)

![Design](https://img.shields.io/badge/Design-Sequential-fbbf24?style=flat-square&labelColor=0a0e17)
![Control](https://img.shields.io/badge/Control-Register--Mapped-fcd34d?style=flat-square&labelColor=0a0e17)
![Output](https://img.shields.io/badge/Output-Interrupt%20Request-f59e0b?style=flat-square&labelColor=0a0e17)
![License](https://img.shields.io/badge/License-MIT-22c55e?style=flat-square&labelColor=0a0e17)

<br/>

[Overview](#overview) |
[At a Glance](#project-at-a-glance) |
[Background](#background-timers-and-interrupts) |
[Functions](#supported-functions) |
[Architecture](#architecture) |
[Functional Description](#functional-description) |
[Interface](#interface) |
[Register Map](#register-map) |
[Operating Sequence](#operating-sequence) |
[Getting Started](#getting-started) |
[Verification](#verification) |
[Synthesis](#synthesis) |
[ASIC Implementation](#asic-implementation) |
[Applications](#applications) |
[FAQ](#faq) |
[License](#license)

</div>

---

## Overview

This project implements a **programmable timer with an integrated interrupt controller** in **SystemVerilog**.

The timer is configured through memory-mapped registers. Software programs LOAD_VAL, RELOAD, COMPARE and PRESCALE, then controls ENABLE and RUN through CTRL. COUNT advances on prescaled timer ticks. Overflow reloads COUNT from RELOAD; compare matches are also detected on timer ticks. Both event types set pending flags, and independently enabled pending sources can assert IRQ.

The design is **sequential**, written in a **synthesis-friendly** style, simulated at RTL level, inspected through waveform analysis and packaged as a reusable timer IP block.

<table>
<tr>
<td width="50%" valign="top">

#### Objectives
- Design a reusable programmable timer IP in SystemVerilog
- Control timer operation through register-mapped ENABLE and RUN bits
- Support configurable load and reload values
- Detect counter overflow and reload automatically
- Generate maskable overflow and compare interrupt requests
- Verify the full configure, count, overflow and interrupt sequence

</td>
<td width="50%" valign="top">

#### Key Features
- Programmable timer
- Sequential logic design
- Prescaler, compare detection and one-shot operation
- Register-mapped control
- Reload register for periodic operation
- Overflow detection
- SystemVerilog RTL
- Synthesizable design

</td>
</tr>
</table>

---

## Project at a Glance

| Attribute | Detail |
|:--|:--|
| **Design type** | Programmable Timer IP |
| **Description language** | SystemVerilog (RTL) |
| **Logic style** | Sequential, clocked |
| **Control method** | Register-mapped ENABLE, RUN, LOAD command and ONESHOT |
| **Configuration** | Load value and reload value |
| **Events** | Overflow detection |
| **Main output** | Interrupt request |
| **Functions** | 10 (timer control, configuration, overflow, interrupt) |
| **Simulation** | Verilator |
| **Waveform analysis** | GTKWave |
| **Synthesis** | Yosys |
| **License** | MIT |

---

## Background: Timers and Interrupts

A **timer** is a hardware counter driven by a clock. Because the clock frequency is known, counting a fixed number of cycles measures a fixed amount of time. Timers are used to create delays, generate periodic events, schedule tasks and measure intervals without keeping the processor busy.

An **interrupt** is a signal that tells the processor an event has happened and needs attention. Instead of polling the timer continuously, the processor waits for an interrupt request and then runs the matching service routine.

Almost every microcontroller and SoC contains programmable timers with interrupt support. Designing one covers the core skills of RTL design: register-mapped control, sequential logic, event detection, interrupt handling and verification.

---

## Supported Functions

| Group | Function | Description |
|:--|:--|:--|
| **Timer control** | `TIMER START` | Starts the counter running |
| **Timer control** | `TIMER STOP` | Stops the counter |
| **Timer control** | `TIMER ENABLE` | Enables the timer block |
| **Timer control** | `TIMER DISABLE` | Disables the timer block |
| **Configuration** | `TIMER LOAD` | Loads the configured load value into the counter |
| **Configuration** | `TIMER RELOAD` | Reloads the configured reload value after overflow |
| **Configuration** | `PRESCALER` | Controls the interval between timer ticks |
| **Event** | `COMPARE DETECTION` | Detects a compare match on a timer tick |
| **Interrupt** | `INTERRUPT PENDING` | Records overflow and compare events until cleared |
| **Interrupt** | `INTERRUPT PRIORITY` | Reports the highest-priority enabled pending source; overflow has priority |

---

## Architecture

The design is organized as a control input stage, register-mapped control, timer configuration, a counter, overflow detection, reload logic and an interrupt control and generation stage.

#### Block diagram

```text
              +--------------------+       +----------------------+
 CLK   ------>|   CONTROL INPUTS   |------>|  REGISTER-MAPPED     |
 RESET ------>|                    |       |  CONTROL             |
 CONTROL ---->|                    |       |  START STOP          |
 SIGNALS      +--------------------+       |  ENABLE DISABLE      |
                                           +----------+-----------+
                                                      |
                                           +----------v-----------+
                                           |  TIMER CONFIGURATION |
                                           |  LOAD VALUE          |
                                           |  RELOAD VALUE        |
                                           +----------+-----------+
                                                      |
                     +--------------------------------v------------------+
                     |                   TIMER COUNTER                    |
                     |            sequential counting on clock            |
                     +--------------------------------+------------------+
                                                      |
                                           +----------v-----------+
                                           |  OVERFLOW DETECTION  |
                                           +----+------------+----+
                                                |            |
                                  overflow      |            | overflow
                                                v            v
                              +-------------------+    +--------------------+
                              |  RELOAD REGISTER  |    |  INTERRUPT CONTROL |
                              |  LOGIC            |    |  enable / disable  |
                              +---------+---------+    +---------+----------+
                                        |                        |
                                        v                        v
                                 back to counter       +--------------------+
                                                       | INTERRUPT          |-----> IRQ
                                                       | GENERATION         |
                                                       +--------------------+
```

#### Data flow

```mermaid
flowchart TB
    IN["CONTROL INPUTS<br/>CLK, RESET, CONTROL SIGNALS"]
    REG["REGISTER-MAPPED CONTROL<br/>ENABLE, RUN, LOAD, ONESHOT"]
    CFG["TIMER CONFIGURATION<br/>LOAD, RELOAD, COMPARE, PRESCALE"]
    CNT["TIMER COUNTER<br/>increments on prescaled timer ticks"]
    OVF["EVENT DETECTION<br/>overflow and compare match"]
    RLD["RELOAD REGISTER LOGIC<br/>reload configured value"]
    IEN["IRQ CONTROL<br/>source enables and pending flags"]
    IRQ["INTERRUPT PRIORITY<br/>enabled pending source selection"]
    OUT["INTERRUPT REQUEST"]

    IN --> REG
    REG --> CFG
    CFG --> CNT
    REG --> CNT
    CNT --> OVF
    OVF --> RLD
    RLD --> CNT
    OVF --> IRQ
    IEN --> IRQ
    IRQ --> OUT

    classDef io fill:#78350f,stroke:#fbbf24,color:#fef3c7,stroke-width:2px;
    classDef ctrl fill:#312e81,stroke:#818cf8,color:#e0e7ff,stroke-width:2px;
    classDef unit fill:#0f172a,stroke:#fbbf24,color:#e2e8f0,stroke-width:1.5px;
    classDef out fill:#064e3b,stroke:#34d399,color:#d1fae5,stroke-width:2px;
    class IN io;
    class REG,IEN ctrl;
    class CFG,CNT,OVF,RLD,IRQ unit;
    class OUT out;
```

#### Block breakdown

| # | Block | Role |
|:-:|:--|:--|
| `01` | **Control Inputs** | Accepts the clock, reset and control signals |
| `02` | **Register-Mapped Control** | Configure ENABLE, RUN, LOAD command and ONESHOT through CTRL |
| `03` | **Timer Configuration** | Holds the load value and the reload value |
| `04` | **Prescaler and Timer Counter** | Generates timer ticks and advances the counter on each tick |
| `05` | **Event Detection** | Detects overflow and compare-match events on timer ticks |
| `06` | **Reload Register Logic** | On overflow, reloads the configured timer value |
| `07` | **Interrupt Control** | Maintains pending flags and independently masks interrupt sources |
| `08` | **Interrupt Priority** | Selects the highest-priority enabled pending source for IRQ_ID |
| `09` | **Functional Verification** | Testbench, RTL simulation and waveform analysis |
| `10` | **Final Block** | Verified timer IP that is reliable, synthesizable and reusable |

> **Final design block:** `CLK + RESET + CONTROL -> TIMER + INTERRUPT LOGIC -> INTERRUPT REQUEST`

---

## Functional Description

#### Control inputs
The clock drives all sequential logic. Reset returns the timer and interrupt logic to a known initial state. The control signals carry register reads and writes into the design.

#### Register-mapped control
ENABLE activates timer counting, while RUN controls whether the timer advances. Both must be set for prescaler and counter advancement. LOAD is a write-one command that loads LOAD_VAL and clears the prescaler. ONESHOT clears RUN after overflow.

#### Timer configuration
Two values are programmed before the timer runs. The **load value** is placed into the counter when the timer is loaded. The **reload value** is placed into the counter after each overflow, which makes the timer periodic.

#### Timer counter
While ENABLE and RUN are both set, the prescaler advances and COUNT increments when a timer tick occurs. When the timer is stopped or disabled, the counter holds its value.

#### Overflow detection
When the counter reaches its limit, the overflow detector raises an overflow event for one step of the design.

#### Reload register logic
On an overflow event, the counter is loaded with the configured reload value, so the timer keeps running and produces a repeating event without any software intervention.

#### Interrupt control
IRQ_PENDING records overflow and compare events. IRQ_EN independently masks each source. IRQ is asserted when any enabled pending source is active.

#### Interrupt generation
Maintains overflow and compare pending flags, independently masks their interrupt sources, and selects the highest-priority enabled pending source for IRQ_ID.

---

## Interface

#### Ports

| Port | Direction | Description |
|:--|:-:|:--|
| Clock | Input | System clock for all sequential logic |
| Reset | Input | Resets the timer and interrupt logic to the initial state |
| Control signals | Input | Register-mapped interface used to program and control the timer |
| Interrupt request | Output | Asserted when an enabled overflow or compare pending source is active |

Exact port names, widths and reset polarity are defined in `rtl/programmable_timer.sv`.

#### Control commands

| Command | Effect |
|:--|:--|
| `START` | Counter begins running |
| `STOP` | Counter stops running |
| `ENABLE` | Timer block becomes active |
| `DISABLE` | Timer block becomes inactive |
| `IRQ_EN` | Independently enables overflow and compare pending sources for IRQ output |
| `INTERRUPT DISABLE` | Interrupt request is masked |

---

## Register Map

| Register | Purpose | Offset | Bit fields |
|:--|:--|:-:|:--|
| CTRL | Enable, run, load command and one-shot mode | `0x00` | [0] ENABLE, [1] RUN, [2] LOAD (write-1 command, reads 0), [3] ONESHOT |
| LOAD_VAL | Value loaded into COUNT | `0x04` | [WIDTH-1:0] |
| RELOAD | Value loaded into COUNT after overflow | `0x08` | [WIDTH-1:0] |
| COMPARE | Value checked on each timer tick | `0x0C` | [WIDTH-1:0] |
| PRESCALE | Clock divider threshold | `0x10` | [15:0] |
| COUNT | Current counter value (read-only) | `0x14` | [WIDTH-1:0] |
| IRQ_EN | Interrupt source enables | `0x18` | [0] overflow, [1] compare |
| IRQ_PENDING | Interrupt pending flags (write-one-to-clear) | `0x1C` | [0] overflow, [1] compare |
| IRQ_ID | Highest-priority enabled pending source (read-only) | `0x20` | [1:0] 0=none, 1=overflow, 2=compare; overflow has priority |

---

## Operating Sequence

The timer follows the same five steps every time: configure, count, overflow, interrupt and verify.

```mermaid
flowchart LR
    A["CONFIGURE<br/>load and reload values"] --> B["COUNT<br/>counter runs on clock"]
    B --> C["OVERFLOW<br/>counter reaches limit"]
    C --> D["INTERRUPT<br/>request raised if enabled"]
    C --> E["RELOAD<br/>configured value reloaded"]
    E --> B

    classDef step fill:#0f172a,stroke:#fbbf24,color:#e2e8f0,stroke-width:1.5px;
    class A,B,C,D,E step;
```

1. **Configure.** Program the load value and the reload value, then set the interrupt enable bit as required.
2. **Start.** Enable the timer and start it. The counter advances on prescaled timer ticks.
3. **Overflow.** The counter reaches its limit and an overflow event is detected.
4. **Interrupt and reload.** The configured reload value is placed back into the counter, and the interrupt request is raised if interrupts are enabled.
5. **Repeat or stop.** The timer keeps repeating steps 3 and 4 until it is stopped or disabled.

---

## Repository Structure

```text
programmable-timer-and-interrupt-controller/
├── rtl/
│   └── programmable_timer.sv
├── tb/
│   ├── tb_top.sv
│   ├── tb_gate_top.sv
│   ├── timer_bind.sv
│   ├── timer_cov.sv
│   └── timer_sva.sv
├── model/
│   ├── ref_model.py
│   ├── test_ref_model.py
│   └── mutate_model.py
├── mutants/
│   └── M01–M36.diff, E01–E02.diff
├── scripts/
│   ├── run_all.sh
│   ├── gen_trace.py
│   ├── run_gate_trace.sh
│   ├── mutants.py
│   ├── mutation_test.py
│   └── report_cov.py
├── synthesis/
│   ├── run_synthesis.sh
│   └── reports/
│       ├── stat_w1.txt
│       ├── stat_w3.txt
│       ├── stat_w8.txt
│       └── stat_w32.txt
├── evidence/
│   └── waveforms/
│       └── p2_wave.vcd.gz
├── screenshots/
│   ├── waveform.png
│   ├── simulation.png
│   └── synthesis.png
├── logs/
├── specification/
│   └── FROZEN_SPECIFICATION.md
├── asic/
│   └── openlane/
│       ├── config.json
│       └── constraints.sdc
├── physical_design/
│   └── SKY130A_IMPLEMENTATION.md
├── .github/
│   └── workflows/
│       ├── p2-verification.yml
│       └── sky130-asic.yml
├── REVIEW_REPORT.md
├── LICENSE
└── README.md
```

---

## Technology Stack

| Tool | Role in this project |
|:--|:--|
| ![SystemVerilog](https://img.shields.io/badge/-SystemVerilog-fbbf24?style=flat-square&labelColor=0a0e17) | RTL design and testbench |
| ![Verilator](https://img.shields.io/badge/-Verilator-fcd34d?style=flat-square&labelColor=0a0e17) | Compiles and simulates the design |
| ![GTKWave](https://img.shields.io/badge/-GTKWave-f59e0b?style=flat-square&labelColor=0a0e17) | Views the simulation waveforms |
| ![Yosys](https://img.shields.io/badge/-Yosys-d97706?style=flat-square&labelColor=0a0e17) | Synthesizes the RTL to a gate-level netlist |

---

## Getting Started

#### Prerequisites

| Tool | Purpose | Version |
|:--|:--|:--|
| Python | Reference model, trace generation and reports | 3.x |
| Verilator | RTL simulation | 5.x or later |
| GTKWave | Waveform viewer | Any recent |
| Yosys | RTL synthesis | Any recent |

```bash
# Ubuntu / Debian
sudo apt update
sudo apt install python3 verilator gtkwave yosys
```

#### 1. Clone

```bash
git clone https://github.com/FLASHICON/programmable-timer-and-interrupt-controller.git
cd programmable-timer-and-interrupt-controller
```

#### 2. Simulate

```bash
bash scripts/run_all.sh
```

#### 3. View waveforms

```bash
gzip -dc evidence/waveforms/p2_wave.vcd.gz > /tmp/p2_wave.vcd
gtkwave /tmp/p2_wave.vcd
```

#### 4. Synthesize

```bash
bash synthesis/run_synthesis.sh
```

---

## Continuous Integration

GitHub Actions is configured to run the complete regression automatically on pushes to `main`, pull requests targeting `main`, and manual dispatch. The workflow installs Python, Verilator and Yosys, runs `scripts/run_all.sh`, and uploads available logs and synthesis reports as a workflow artifact. A green status is only claimed after the workflow has completed successfully.

---

## Verification

The testbench configures the timer through its register interface, lets it count, and checks overflow, reload and interrupt behavior. Results are then inspected as waveforms.

```mermaid
flowchart LR
    T["TESTBENCH<br/>register writes and clock"] --> D["TIMER IP<br/>(DUT)"]
    D --> O["ACTUAL<br/>overflow, reload, IRQ"]
    T --> E["EXPECTED<br/>BEHAVIOR"]
    O --> C{"COMPARE"}
    E --> C
    C -->|match| P["PASS"]
    C -->|mismatch| F["FAIL"]

    classDef io fill:#78350f,stroke:#fbbf24,color:#fef3c7,stroke-width:2px;
    classDef dut fill:#312e81,stroke:#818cf8,color:#e0e7ff,stroke-width:2px;
    classDef ok fill:#064e3b,stroke:#34d399,color:#d1fae5,stroke-width:2px;
    classDef bad fill:#7f1d1d,stroke:#f87171,color:#fee2e2,stroke-width:2px;
    class T,O,E io;
    class D,C dut;
    class P ok;
    class F bad;
```

#### Test plan

| Area | Scenario | Expected behavior |
|:--|:--|:--|
| Reset | Apply reset | Counter, flags and interrupt request return to the initial state |
| Configuration | Write load and reload values | Values are stored and used by the counter |
| Load | Load the counter | Counter takes the configured load value |
| Start | Start the timer | Counter advances on prescaled timer ticks |
| Stop | Stop a running timer | Counter holds its value |
| ENABLE and RUN | Clear either control bit | Timer counting halts and COUNT holds its value |
| Overflow | Run until the limit | Overflow event is detected |
| Reload | Overflow occurs | Counter takes the configured reload value |
| Periodic operation | Run through several overflows | Overflow repeats at a steady interval |
| Interrupt enabled | Enabled overflow or compare event | Corresponding pending flag can assert IRQ |
| Interrupt masked | Event occurs while its IRQ_EN bit is clear | Pending flag is recorded but that source does not assert IRQ |
| Interrupt masking | Change IRQ_EN during operation | IRQ reflects enabled pending sources |

#### Coverage matrix

| Area | Functions checked | Result |
|:--|:--|:-:|
| Timer control | Enable, run, stop, one-shot and hold behavior | PASS |
| Configuration | Load, reload, compare and prescaler programming | PASS |
| Overflow | Detection, event pulse and automatic reload | PASS |
| Interrupt | Overflow/compare sources, masking, pending flags and priority | PASS |

All four areas were exercised by the user-run regression at WIDTH=1, 3, 8 and 32. The run reported 40 user covers and 125 native covergroup bins, with zero unhit cover points/bins across the tested widths. RTL code coverage across the four width instances: line 52/52 (100%), branch 112/112 (100%), expression 200/200 (100%) and toggle 1312/1408 (93.2%). The 96 unhit toggle points are the constant-zero bits `rdata[31:16]` at WIDTH=1, 3 and 8, so all 1312 reachable points are hit (see [REVIEW_REPORT.md](REVIEW_REPORT.md#toggle-coverage-analysis)).

The directed waveform run completed all four widths with zero errors: 637,884 total cycles and 14,671,332 checks. The full regression reported 30/30 tests passed (846,162 checks).

#### Cross-simulator and sign-off status

| Check | Result |
|:--|:--|
| Icarus RTL trace comparison (WIDTH=8) | PASS — 159,453 cycles, 3,507,966 checks, 0 errors (user-machine run) |
| Icarus gate-level comparison, mapped SKY130 netlist (WIDTH=32) | PASS — directed 159,597 and random 101,686 cycles, 0 errors ([CI run](https://github.com/FLASHICON/programmable-timer-and-interrupt-controller/actions/runs/52304739575)) |
| Icarus gate-level comparison, mapped SKY130 netlist (WIDTH=8) | PASS — directed 159,453 and random 101,638 cycles, 0 errors (same run) |
| Icarus gate-level comparison, mapped SKY130 netlist (WIDTH=1) | PASS — directed 159,411 and random 100,648 cycles, 0 errors ([CI run #30](https://github.com/FLASHICON/programmable-timer-and-interrupt-controller/actions/runs/52321669252)) |
| Icarus gate-level comparison, mapped SKY130 netlist (WIDTH=3) | PASS — directed 159,423 and random 101,314 cycles, 0 errors (same run) |
| SKY130A timing, DRC, LVS, antenna (WIDTH=8 and 32) | No setup/hold violations; DRC, LVS and antenna clean |
| SKY130A implementation and gate-level re-simulation (WIDTH=1 and 3) | PASS in optional branch workflow #30; DRC/LVS/antenna and setup/hold violations: 0 |
| SKY130A electrical rules (WIDTH=8 and 32) | No slew, capacitance or fanout violations |
| FPGA implementation | Not applicable — no target board is part of this project |
| EDA Playground saved run | Not published — no verified public run URL is available |

The gate-level check (`tb/tb_gate_top.sv`, `scripts/run_gate_trace.sh`) compares only top-level outputs against the Python reference model, using zero-delay functional cell models. It is not a timing (SDF) simulation or a formal equivalence proof. LibreLane also generated nine corner-specific SDF files for each of WIDTH=1 and WIDTH=3 in workflow run #30; these are retained in the [WIDTH=1 artifact](https://github.com/FLASHICON/programmable-timer-and-interrupt-controller/actions/runs/52321669252/artifacts/18060468239) and [WIDTH=3 artifact](https://github.com/FLASHICON/programmable-timer-and-interrupt-controller/actions/runs/52321669252/artifacts/18060362990). The SDF files have not yet been simulated, so SDF-annotated gate-level verification remains NOT RUN. WIDTH=1 and WIDTH=3 were added as an optional implementation experiment on branch `p2-gate-width1-3` (workflow run #30); this does not change the main-branch baseline. The WIDTH=1 and WIDTH=3 timing reports each contain 35 unannotated nets per reported corner, so their slack values are not fully annotated timing results. A previously reported WIDTH=8 gate-level run had 4,128 mismatches; that historical netlist and harness are not tracked, its cause has not been established, and the exact result has not been reproduced. The current tracked-flow WIDTH=8 run passed, but this does not retroactively explain the historical discrepancy.

**Verification evidence**

| Evidence | File |
|:--|:--|
| GTKWave waveform (WIDTH=32 signals) | [screenshots/waveform.png](screenshots/waveform.png) |
| Directed simulation results | [screenshots/simulation.png](screenshots/simulation.png) |
| Compressed four-width VCD waveform | [evidence/waveforms/p2_wave.vcd.gz](evidence/waveforms/p2_wave.vcd.gz) |

To inspect the saved VCD: `gzip -dc evidence/waveforms/p2_wave.vcd.gz > /tmp/p2_wave.vcd && gtkwave /tmp/p2_wave.vcd`.


#### Waveform analysis checklist

| Signal | What to confirm |
|:--|:--|
| Clock and reset | Reset clears state, then the clock drives counting |
| Control writes | ENABLE, RUN, LOAD command and ONESHOT writes follow the defined CTRL behavior |
| Counter | Advances while running, holds when stopped, reloads on overflow |
| Overflow event | Appears when the counter reaches its limit |
| Interrupt request | Reflects enabled pending overflow and compare sources |

---

## Synthesis

The RTL is synthesized with **Yosys** for all supported parameter values: WIDTH=1, 3, 8 and 32. This is a **generic technology-independent synthesis** flow. It checks the RTL hierarchy, processes and optimizes the logic, runs the generic synthesis passes, checks the resulting netlist, reports cell statistics and exports a Verilog netlist.

Run the complete synthesis flow from the repository root:

```bash
bash synthesis/run_synthesis.sh
```

The script performs the following sequence independently for each width:

```text
read_verilog -sv rtl/programmable_timer.sv
chparam -set WIDTH <1|3|8|32> programmable_timer
hierarchy -check -top programmable_timer
proc
opt
check -assert
synth -top programmable_timer -flatten
check -assert
stat
write_verilog -noattr synthesis/reports/netlist_w<WIDTH>.v
```

#### Synthesis flow

```mermaid
flowchart LR
    A["Read SystemVerilog RTL"] --> B["Set WIDTH and check hierarchy"]
    B --> C["Process and optimize"]
    C --> D["Generic synthesis"]
    D --> E["Check netlist"]
    E --> F["Cell statistics"]
    F --> G["Export Verilog netlist"]

    classDef step fill:#0f172a,stroke:#fbbf24,color:#e2e8f0,stroke-width:1.5px;
    class A,B,C,D,E,F,G step;
```

| Stage | Yosys operation | Purpose |
|:--|:--|:--|
| Read RTL | `read_verilog -sv` | Reads the SystemVerilog design |
| Parameterize | `chparam` | Elaborates the selected WIDTH |
| Hierarchy | `hierarchy -check` | Checks the top module and hierarchy |
| Process | `proc` | Converts procedural RTL into logic |
| Optimize | `opt` | Removes redundant logic and optimizes the design |
| Pre-synthesis check | `check -assert` | Fails on detected structural problems |
| Synthesize | `synth -flatten` | Maps the RTL to generic logic cells |
| Post-synthesis check | `check -assert` | Checks the synthesized netlist |
| Statistics | `stat` | Reports generic cells and wires |
| Netlist export | `write_verilog -noattr` | Writes the synthesized Verilog netlist |

#### Results

All four supported widths completed the generic Yosys synthesis flow. The recorded acceptance checks reported **zero inferred latches and zero Yosys warnings**.

| WIDTH | Generic cells | DFFE cells | DFF cells | Total flip-flops | Latches | Warnings |
|:-:|:-:|:-:|:-:|:-:|:-:|:-:|
| 1 | 332 | 41 | 4 | 45 | 0 | 0 |
| 3 | 368 | 49 | 4 | 53 | 0 | 0 |
| 8 | 465 | 69 | 4 | 73 | 0 | 0 |
| 32 | 956 | 165 | 4 | 169 | 0 | 0 |

WIDTH=32 detailed generic cell statistics:

| Metric | Value |
|:--|--:|
| Total generic cells | 956 |
| DFFE cells | 165 |
| DFF cells | 4 |
| Total flip-flops | 169 |
| Wires | 729 |
| Wire bits | 1,256 |
| Memories | 0 |
| Latches | 0 |
| Yosys warnings | 0 |

The cell totals are **generic Yosys cell counts**, not standard-cell area. DFFE and DFF are generic sequential-cell types; they are not mapped to a particular foundry library.

#### Generated synthesis files

The script creates the following files under `synthesis/reports/`:

| File pattern | Contents |
|:--|:--|
| `stat_w<WIDTH>.txt` | Cell and wire statistics for each width; the four statistics files are checked in |
| `yosys_w<WIDTH>.log` | Yosys execution log |
| `err_w<WIDTH>.txt` | Standard-error output captured for the run |
| `netlist_w<WIDTH>.v` | Synthesized generic Verilog netlist |

The generated logs and netlists are local build outputs and are ignored by Git; the four checked-in statistics reports preserve the measured cell counts. The synthesis result screenshot is available at [screenshots/synthesis.png](screenshots/synthesis.png).

#### Generate a synthesized schematic

For a WIDTH=8 generic schematic, run:

```bash
mkdir -p synthesis/reports
yosys -Q -p '
read_verilog -sv rtl/programmable_timer.sv
chparam -set WIDTH 8 programmable_timer
hierarchy -check -top programmable_timer
proc
opt
synth -top programmable_timer -flatten
check -assert
show -format dot -prefix synthesis/reports/programmable_timer_w8
'
dot -Tsvg synthesis/reports/programmable_timer_w8.dot -o synthesis/reports/programmable_timer_w8.svg
```

This produces a Graphviz DOT file and an SVG schematic of the generic synthesized logic.

#### Synthesis scope and sign-off

- **Generic RTL synthesis:** PASS for WIDTH=1, 3, 8 and 32.
- **Latch check:** PASS; zero latches reported for all four widths.
- **Warning check:** PASS; zero Yosys warnings reported for all four widths.
- **Generic netlist export:** performed by the synthesis script for all four widths.
- **Gate-level re-simulation:** the generic netlists are not re-simulated. The SKY130A-mapped netlists pass with zero errors for WIDTH=8 and 32 (see [ASIC Implementation](#asic-implementation)).
- **Technology mapping, physical area and timing:** outside this generic flow; see the SKY130A flow below.

The result of this section is **generic synthesis PASS** only.

---

## ASIC Implementation

An automated **SKY130A open-PDK implementation flow** is configured separately from the generic Yosys synthesis flow.

| Item | Configuration |
|:--|:--|
| Flow | LibreLane Classic |
| PDK | SkyWater SKY130A |
| Standard-cell library | sky130_fd_sc_hd (HD) |
| RTL top | programmable_timer |
| Parameter | WIDTH=32 and WIDTH=8 (baseline); WIDTH=1 and WIDTH=3 (optional branch experiment) |
| Clock port | clk |
| Initial clock period | 100 ns (10 MHz, provisional assumption) |
| Automation | GitHub Actions: `.github/workflows/sky130-asic.yml` |

The 100 ns period is an initial engineering assumption to exercise the flow; it is **not** a measured maximum frequency or a timing-closure claim. System-level input/output delays, clock uncertainty, loads, reset recovery/removal assumptions and the operating corner require review before timing sign-off.

#### Measured results

Source: [CI run 52304739575](https://github.com/FLASHICON/programmable-timer-and-interrupt-controller/actions/runs/52304739575).

| Metric | WIDTH=8 | WIDTH=32 |
|:--|--:|--:|
| Standard cells (excluding fill cells) | 910 | 2,059 |
| Flip-flops | 73 | 169 |
| Standard-cell area (µm²) | 7,547 | 16,844 |
| Die area (µm²) | 16,646 | 35,135 |
| Utilization | 60.0% | 58.4% |
| Worst setup slack at 100 ns clock (ns) | +84.85 | +83.86 |
| Worst hold slack (ns) | +0.127 | +0.104 |
| DRC (Magic, KLayout, routing) / LVS / antenna | 0 / 0 / 0 | 0 / 0 / 0 |
| Max slew / capacitance violations | 0 / 0 | 0 / 0 |
| Max fanout violations (limit 8) | 0 | 0 |

**Current sign-off status:** the flow completes and the mapped netlists match the reference model in simulation. It is **not** foundry or product sign-off: the clock period, I/O delays, loads and fanout limit are provisional. This open-PDK educational flow is not proprietary NVIDIA, Intel, AMD or foundry sign-off.

Detailed assumptions and acceptance criteria: [physical_design/SKY130A_IMPLEMENTATION.md](physical_design/SKY130A_IMPLEMENTATION.md). Overall evidence and limitations: [REVIEW_REPORT.md](REVIEW_REPORT.md).

---

## Design Considerations

| Aspect | Approach |
|:--|:--|
| **Logic style** | Sequential design with clocked registers and a counter |
| **Control** | Register-mapped, so the timer behaves like a real SoC peripheral |
| **Periodic operation** | Reload register restarts the count automatically on overflow |
| **Interrupt handling** | Overflow and compare events set pending flags; IRQ_EN masks each source and overflow has priority |
| **Synthesis** | Synthesizable RTL structure, targeting a Yosys flow |
| **Verification** | Simulation-based, with directed tests and waveform inspection |

#### Current limitations
- Single timer channel
- One prescaler is shared by the single timer channel
- Verification is simulation-based (including simulated assertions); no formal proof or physical-design sign-off is claimed

---

## Applications

- Periodic tick generation for operating systems and schedulers
- Delay generation and time-out detection
- Interval measurement in embedded systems
- Interrupt-driven task triggering in microcontrollers and SoCs
- Reusable timer peripheral in ASIC and FPGA designs
- Teaching and reference design for sequential RTL and interrupt logic

---

## Customization

#### Change the timing period

The time between interrupts depends on the reload value and the clock frequency. Program a different reload value through its register to change the period.

#### Add a new control function

1. Add a new bit or register to the register-mapped control block.
2. Implement the new behavior in the matching block of the timer.
3. Update the register map table in this README.
4. Add test scenarios for it in the testbench and re-run the simulation.

---

## Troubleshooting

| Problem | Likely cause | Fix |
|:--|:--|:--|
| `--binary` option not recognized | Verilator version is older than 5.x | Upgrade Verilator to 5.x or later |
| `waves.vcd` is not generated | Tracing is not enabled | Build with `--trace` and make sure the testbench calls `$dumpfile` and `$dumpvars` |
| Counter never changes | Timer is not enabled or not started | Write enable and start before expecting the counter to advance |
| No interrupt request | No enabled pending source is active | Check IRQ_EN and IRQ_PENDING for both overflow and compare sources |
| Interrupt request fires only once | Reload value or enable state is wrong | Check the reload value and that the timer stays enabled |
| Yosys cannot find the top module | `-top` name does not match the module name | Use the exact module name from `rtl/programmable_timer.sv` |

---

## FAQ

**Why is the design register-mapped?**
Real peripherals are controlled by software through registers. A register-mapped interface keeps this timer reusable in a bus-based SoC.

**What does the reload register do?**
After each overflow the counter is reloaded with the configured value, so the timer produces a repeating event on its own.

**Can the interrupt be turned off?**
Yes. Overflow and compare events can still set IRQ_PENDING while their corresponding IRQ_EN bit is clear; the masked source does not assert IRQ.

**Why Verilator, GTKWave and Yosys?**
They are free, open-source tools that cover simulation, waveform viewing and synthesis, so the whole project can be reproduced without licenses.

---

## Learning Outcomes

- Designing a register-mapped peripheral in SystemVerilog
- Writing sequential, synthesizable RTL with a counter and reload logic
- Detecting events and generating maskable interrupt requests
- Building a testbench that drives a register interface
- Debugging timing behavior through waveform analysis
- Running RTL synthesis and reading the resulting reports

---

## Design Flow

```mermaid
flowchart LR
    S1["Specification"] --> S2["RTL Architecture"]
    S2 --> S3["SystemVerilog Coding"]
    S3 --> S4["Testbench"]
    S4 --> S5["Simulation"]
    S5 --> S6["Waveform Analysis"]
    S6 --> S7["Functional Verification"]
    S7 --> S8["Synthesis"]
    S8 --> S9["Netlist and Report"]
    S9 --> S10["Documentation"]

    classDef step fill:#0f172a,stroke:#fbbf24,color:#e2e8f0,stroke-width:1.5px;
    class S1,S2,S3,S4,S5,S6,S7,S8,S9,S10 step;
```

<div align="center">

`CONFIGURE` | `COUNT` | `OVERFLOW` | `INTERRUPT` | `VERIFY`

</div>

---

## Future Work


- Add multiple timer channels

- Add a standard bus wrapper such as APB or AXI-Lite

- Review the timing constraints at system level and add delay-annotated (SDF) simulation

---

## Contributing

Suggestions and improvements are welcome. Open an issue to discuss a change, or submit a pull request with a clear description of what it does and the simulation results that support it.

---

## References

- [Verilator](https://www.veripool.org/verilator/): open-source SystemVerilog simulator
- [GTKWave](https://gtkwave.sourceforge.net/): waveform viewer
- [Yosys Open SYnthesis Suite](https://yosyshq.net/yosys/): open-source RTL synthesis framework
- IEEE Std 1800: SystemVerilog language standard

---

## License

This project is licensed under the **MIT License**. See the [LICENSE](LICENSE) file for details.

---

## Author

<div align="center">

**Dhruval Mistry**

[![GitHub](https://img.shields.io/badge/GitHub-dhruvalmistry07-fbbf24?style=for-the-badge&logo=github&labelColor=0a0e17)](https://github.com/dhruvalmistry07)

<br/>

<img src="https://capsule-render.vercel.app/api?type=waving&color=0:0a0e17,60:78350f,100:fbbf24&height=110&section=footer" alt="footer" width="100%"/>

</div>
