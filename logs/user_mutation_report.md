# RTL mutation report (generated from mutation_results.json)

Non-equivalent mutants killed: 36 / 36
Equivalent mutants (expected to survive): 2, survived: 2

| ID | Kind | Mutation | Result | Detected by | First evidence |
|---|---|---|---|---|---|
| M01 | non-equivalent | tick uses '>' instead of '>=' (PRESCALE=0 never ticks) | KILLED | trace-compare | MISMATCH W=32 cycle=77 post_reg[5] got=00000000 expected=00000001 |
| M02 | non-equivalent | tick uses '==' instead of '>=' (lowering PRESCALE below the running count deadlocks) | KILLED | trace-compare+SVA | [31795] %Error: timer_sva.sv:78: Assertion failed in tb_top.r1.dut.u_sva.a_pre_bound: 'assert' failed. |
| M03 | non-equivalent | overflow detected one count early (all ones minus one) | KILLED | trace-compare+SVA | [785] %Error: timer_sva.sv:64: Assertion failed in tb_top.r1.dut.u_sva.a_ovf_needs_tick: 'assert' failed. |
| M04 | non-equivalent | LOAD does not suppress the overflow event | KILLED | trace-compare+SVA | MISMATCH W=1 cycle=361 overflow_event[0] got=00000001 expected=00000000 |
| M05 | non-equivalent | LOAD does not suppress the compare event | KILLED | trace-compare+SVA | MISMATCH W=1 cycle=363 compare_event[0] got=00000001 expected=00000000 |
| M06 | non-equivalent | LOAD does not restart the prescaler | KILLED | trace-compare+SVA | [2335] %Error: timer_sva.sv:67: Assertion failed in tb_top.r1.dut.u_sva.a_load: 'assert' failed. |
| M07 | non-equivalent | overflow reloads LOAD_VAL instead of RELOAD | KILLED | trace-compare+SVA | MISMATCH W=3 cycle=84 post_reg[5] got=00000007 expected=00000000 |
| M08 | non-equivalent | overflow wraps to zero and ignores RELOAD | KILLED | trace-compare+SVA | MISMATCH W=1 cycle=566 post_reg[5] got=00000000 expected=00000001 |
| M09 | non-equivalent | counting needs only ENABLE (RUN ignored) | KILLED | trace-compare | MISMATCH W=1 cycle=79 post_reg[5] got=00000001 expected=00000000 |
| M10 | non-equivalent | counting needs ENABLE or RUN | KILLED | trace-compare | MISMATCH W=1 cycle=79 post_reg[5] got=00000001 expected=00000000 |
| M11 | non-equivalent | ONESHOT uses the post-write value instead of the pre-edge value | KILLED | trace-compare+SVA | MISMATCH W=1 cycle=782 post_reg[0] got=00000009 expected=0000000b |
| M12 | non-equivalent | software CTRL write beats the hardware RUN clear | KILLED | trace-compare+SVA | MISMATCH W=1 cycle=14470 post_reg[0] got=00000003 expected=00000001 |
| M13 | non-equivalent | ONESHOT never stops the timer | KILLED | trace-compare+SVA | MISMATCH W=1 cycle=78 post_reg[0] got=0000000b expected=00000009 |
| M14 | non-equivalent | software clear beats hardware set in IRQ_PENDING | KILLED | trace-compare+SVA | MISMATCH W=1 cycle=376 post_reg[7] got=00000000 expected=00000002 |
| M15 | non-equivalent | IRQ_PENDING is write-zero-to-clear instead of write-one-to-clear | KILLED | trace-compare+SVA | MISMATCH W=32 cycle=104 post_reg[7] got=00000002 expected=00000000 |
| M16 | non-equivalent | irq ignores IRQ_EN | KILLED | trace-compare+SVA | MISMATCH W=32 cycle=77 irq[0] got=00000001 expected=00000000 |
| M17 | non-equivalent | IRQ_ID priority swapped (compare before overflow) | KILLED | trace-compare+SVA | MISMATCH W=3 cycle=100 post_reg[8] got=00000002 expected=00000001 |
| M18 | non-equivalent | IRQ_ID ignores IRQ_EN | KILLED | trace-compare+SVA | MISMATCH W=32 cycle=77 post_reg[8] got=00000002 expected=00000000 |
| M19 | non-equivalent | overflow_event is sticky instead of a one-cycle pulse | KILLED | trace-compare+SVA | MISMATCH W=1 cycle=79 overflow_event[0] got=00000001 expected=00000000 |
| M20 | non-equivalent | compare_event suppressed when overflow happens in the same cycle | KILLED | trace-compare+SVA | MISMATCH W=1 cycle=587 compare_event[0] got=00000000 expected=00000001 |
| M21 | non-equivalent | CTRL bit 2 (LOAD) reads back the last write data instead of 0 | KILLED | trace-compare+SVA | MISMATCH W=32 cycle=76 pre_reg[0] got=00000004 expected=00000000 |
| M22 | non-equivalent | CTRL write does not update ONESHOT | KILLED | trace-compare+SVA | MISMATCH W=32 cycle=76 post_reg[0] got=00000003 expected=0000000b |
| M23 | non-equivalent | ENABLE can only be set, never cleared by a CTRL write | KILLED | trace-compare+SVA | MISMATCH W=1 cycle=227 post_reg[0] got=00000003 expected=00000002 |
| M24 | non-equivalent | unaligned writes to COMPARE are accepted (address bits [1:0] ignored) | KILLED | trace-compare+SVA | MISMATCH W=3 cycle=1126 post_reg[3] got=00000007 expected=00000000 |
| M25 | non-equivalent | unaligned reads alias to the word below | KILLED | trace-compare+SVA | MISMATCH W=32 cycle=73 rdata[0] got=00000007 expected=00000000 |
| M26 | non-equivalent | re is ignored (rdata always driven) | KILLED | trace-compare+SVA | MISMATCH W=32 cycle=96 rdata[0] got=00000010 expected=00000000 |
| M27 | non-equivalent | PRESCALE is only 15 bits wide | KILLED | trace-compare | MISMATCH W=32 cycle=92 post_reg[4] got=00007fff expected=0000ffff |
| M28 | non-equivalent | compare event does not require a prescaler tick | KILLED | trace-compare | MISMATCH W=1 cycle=238 post_reg[7] got=00000002 expected=00000000 |
| M29 | non-equivalent | prescaler is not restarted after a tick | KILLED | trace-compare+SVA | [2875] %Error: timer_sva.sv:73: Assertion failed in tb_top.r1.dut.u_sva.a_inc: 'assert' failed. |
| M30 | non-equivalent | counter steps by 2 | KILLED | trace-compare+SVA | MISMATCH W=32 cycle=77 post_reg[5] got=00000002 expected=00000001 |
| M31 | non-equivalent | LOAD only works while counting | KILLED | trace-compare+SVA | MISMATCH W=1 cycle=354 post_reg[5] got=00000000 expected=00000001 |
| M32 | non-equivalent | IRQ_EN bit 1 is not implemented | KILLED | trace-compare | MISMATCH W=32 cycle=100 post_reg[6] got=00000001 expected=00000003 |
| M33 | non-equivalent | asynchronous reset replaced by synchronous reset | KILLED | trace-compare+SVA | MISMATCH W=32 cycle=149 pre_reg[0] got=0000000b expected=00000000 |
| M34 | non-equivalent | IRQ_PENDING is not reset | KILLED | trace-compare+SVA | MISMATCH W=1 cycle=281 pre_reg[7] got=00000003 expected=00000000 |
| M35 | non-equivalent | ONESHOT stop also triggers when LOAD suppressed the overflow | KILLED | trace-compare+SVA | MISMATCH W=1 cycle=14558 post_reg[0] got=00000001 expected=00000003 |
| M36 | non-equivalent | hardware pending set lost for compare when a software clear of bit 1 happens (clear mask also masks the set) | KILLED | trace-compare+SVA | MISMATCH W=1 cycle=376 post_reg[7] got=00000000 expected=00000002 |
| E01 | equivalent | overflow reload selected by a re-computed overflow condition instead of ovf_ev | SURVIVED | none |  |
| E02 | equivalent | redundant ENABLE term added to the tick condition | SURVIVED | none |  |

## Equivalent mutants: technical justification

- **E01**: Inside the 'else if (counting)' branch tick is already 1 and load_cmd is 0 (the branch is the else-part of if (load_cmd)). There ovf_ev reduces to (count_q == ALL_ONES), so both expressions are identical.
- **E02**: counting = enable_q && run_q already contains enable_q, so 'counting && enable_q' equals 'counting'.
