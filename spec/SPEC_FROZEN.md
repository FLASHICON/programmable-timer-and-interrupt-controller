# Programmable Timer and Interrupt Controller - Frozen Specification v1.0 (Option A+)

Status: approved by ChatGPT review (2026-12-27) with six clarifications, all incorporated below (marked [C1]..[C6]).
Scope: one timer channel with prescaler, reload and compare, and a two-source interrupt block. Out of scope: APB/AXI, multiple channels,
programmable priority, byte strobes, error responses.

## 1. Parameters and ports
- `WIDTH` integer 1..32, default 32. Sets COUNT, LOAD_VAL, RELOAD and COMPARE. PRESCALE is always 16 bits.
  An elaboration check rejects WIDTH outside 1..32 (to be demonstrated for 0 and 33).
- Ports: `clk`, `rst_n` (in); `we`, `re` (in); `addr[5:0]` byte address (in); `wdata[31:0]` (in); `rdata[31:0]` (out);
  `overflow_event`, `compare_event` (out, registered pulses); `irq` (out, level).
- One clock, rising edge. `rst_n` active low, asserted asynchronously, released synchronously by the system.

## 2. Registers (byte offsets; unused bits read 0 and ignore writes)
| Offset | Name | Access | Reset | Bits |
|:-:|:--|:-:|:-:|:--|
| 0x00 | CTRL | RW | 0 | [0] ENABLE, [1] RUN, [2] LOAD (write-1 command, self-clearing, never stored, reads 0), [3] ONESHOT |
| 0x04 | LOAD_VAL | RW | 0 | [WIDTH-1:0] |
| 0x08 | RELOAD | RW | 0 | [WIDTH-1:0] |
| 0x0C | COMPARE | RW | 0 | [WIDTH-1:0] |
| 0x10 | PRESCALE | RW | 0 | [15:0] |
| 0x14 | COUNT | RO | 0 | [WIDTH-1:0], writes ignored |
| 0x18 | IRQ_EN | RW | 0 | [0] overflow enable, [1] compare enable |
| 0x1C | IRQ_PENDING | W1C | 0 | [0] overflow, [1] compare. Read = flags. Write 1 clears that bit, write 0 changes nothing |
| 0x20 | IRQ_ID | RO | 0 | [1:0] highest-priority pending AND enabled source: 0 none, 1 overflow, 2 compare (overflow first) |

Hidden state: prescaler counter `pre_cnt[15:0]`, reset 0. Event pulse outputs reset to 0.
[C3] Every CTRL write updates ENABLE, RUN and ONESHOT from wdata[0], wdata[1], wdata[3]. LOAD (wdata[2]) is a command and is never stored.

## 3. Bus
- Write: performed at the rising edge where `we=1`; new value visible after the edge.
- Read: `rdata` is combinational from `addr` and registered state, valid in the cycle where `re=1`; `re=0` gives 0. No read side effects.
- `we` and `re` may be 1 together, also to the same address; the read returns the value BEFORE the edge (no bypass).
- Mapped addresses: the nine offsets above with `addr[1:0]=0`. Unaligned or out-of-range addresses: writes ignored, reads 0.
- Writes to COUNT and IRQ_ID are ignored. No wait states, no error response.

## 4. Cycle semantics (all rules use register values BEFORE the edge)
```
counting = ENABLE & RUN
load_cmd = we & (addr==0x00) & wdata[2]
tick     = counting & (pre_cnt >= PRESCALE)          # PRESCALE=0: tick on every counting clock
ovf      = tick & (COUNT == all ones in WIDTH bits) & ~load_cmd
cmp      = tick & (COUNT == COMPARE)                 & ~load_cmd
```
1. LOAD: `COUNT <= LOAD_VAL`, `pre_cnt <= 0`, works with ENABLE or RUN clear; ovf and cmp are suppressed (no pulse, no pending, no ONESHOT stop).
2. Counting without LOAD: on a tick `pre_cnt <= 0` and `COUNT <= ovf ? RELOAD : COUNT+1`; without a tick `pre_cnt <= pre_cnt+1`.
3. Not counting: COUNT and pre_cnt hold.
4. [C1] `overflow_event` and `compare_event` are registered and re-evaluated at EVERY rising edge: high for exactly the one cycle after an edge with
   an event, zero after any edge without an event. Consecutive events give consecutive pulses. They coincide with the PENDING set.
5. [C2] ONESHOT uses its PRE-edge value. If ovf occurs while the pre-edge ONESHOT is 1, RUN is cleared at that edge; this hardware clear beats a
   simultaneous software write to RUN. ENABLE and ONESHOT still take the values of that CTRL write.
6. A CTRL write that changes ENABLE or RUN acts from the next edge (counting uses pre-edge values).
7. PENDING: `pending <= (pending & ~clear_mask) | set`. Hardware set beats a simultaneous software clear.
8. PRESCALE change while counting: the new value is used from the next edge's tick test; no restart. Lowering below `pre_cnt` gives a tick on the next edge
   (the `>=` test cannot deadlock). Raising only delays the next tick.
9. COMPARE change while counting: used from the next edge. The match is tested only on ticks, so one pass through a value gives one match.
   COMPARE equal to the current COUNT matches at the next tick. RELOAD equal to COMPARE matches on the tick after the reload.
10. Simultaneous ovf and cmp (COMPARE = all ones): both pulses and both pending bits are set, IRQ_ID reads 1.
11. Combinational from registers only: `irq = |(PENDING & IRQ_EN)`, `IRQ_ID`. There is no input-to-output path.

## 5. Verification acceptance criteria
1. [C4] An independent reference model (model/ref_model.py) is compared with the DUT EVERY cycle on: all nine register read values (not only the
   addressed one), `rdata`, both pulses, `irq` and `IRQ_ID`.
2. Directed tests for every rule in section 4 and every access type in section 2/3 (including reset mid-operation, unaligned/unmapped, RO writes).
3. Random traffic: at least 1,000,000 compared cycles at WIDTH=8 and at WIDTH=32, plus short runs at WIDTH=1 and 3; two seeds; seeds printed.
4. [C6] SVA assertions with covers (irq equation, W1C, set-beats-clear, hold, LOAD-beats-event, ONESHOT stop, pulse width, reset values).
   The simulator's real assertion/cover report is used; a run that evaluates an assertion zero times fails. No count is quoted unless a tool printed it.
5. Tool-generated coverage of every register, bit, event combination, prescaler class and mode.
6. [C5] Mutation testing with at least 20 distinct mutants; each mutant is listed individually with its result; all non-equivalent mutants must be detected;
   each equivalent mutant needs a written technical justification.
7. WIDTH elaboration check demonstrated for 0 and 33.
8. Generic Yosys synthesis (mandatory): stat table, no latches. sky130 mapping and OpenSTA only if tools and liberty exist on the user's machine.
9. README: all 17 TBD cells (register map 8, coverage matrix 4, synthesis table 5) filled from the user's own run logs; username `dhruvalmistry07`.
10. `scripts/run_all.sh` exits 0 on the user's machine with the same pass counts. Sandbox numbers are never presented as the user's results.
