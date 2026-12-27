#!/usr/bin/env python3
"""Validation of ref_model.py against the frozen cycle semantics (SPEC_FROZEN.md).
Every expected value below was derived BY HAND from the specification, not by running the model.
Run:  python3 model/test_ref_model.py        (exit code 0 only if every test passes)
"""
import os, platform, random, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ref_model import TimerModel, OFS

CHECKS = 0
def eq(got, exp, what):
    global CHECKS
    CHECKS += 1
    if got != exp:
        raise AssertionError("%s: got %r expected %r" % (what, got, exp))

def wr(m, reg, val):                      # one write cycle
    return m.cycle(we=1, addr=OFS[reg] if isinstance(reg, str) else reg, wdata=val)
def rd(m, reg):                           # one read cycle, returns rdata
    return m.cycle(re=1, addr=OFS[reg] if isinstance(reg, str) else reg).rdata
def idle(m, n=1):
    return [m.cycle() for _ in range(n)]
def counts(m, n):
    out = []
    for _ in range(n):
        m.cycle(); out.append(m.count)
    return out
EN, RUN, LD, OS = 1, 2, 4, 8
TESTS = []
def test(f): TESTS.append(f); return f

@test
def t01_reset_values():
    m = TimerModel(32)
    for r in OFS: eq(rd(m, r), 0, "reset value " + r)
    o = m.cycle(); eq((o.ovf_pulse, o.cmp_pulse, o.irq, o.irq_id), (0, 0, 0, 0), "outputs after reset")

@test
def t02_readback_and_masks():
    m = TimerModel(8)
    wr(m, 'LOAD_VAL', 0x123456AB); eq(rd(m, 'LOAD_VAL'), 0xAB, "LOAD_VAL masked to WIDTH")
    wr(m, 'PRESCALE', 0xABCDE);    eq(rd(m, 'PRESCALE'), 0xBCDE, "PRESCALE is 16 bits")
    wr(m, 'RELOAD', 0x1FF);        eq(rd(m, 'RELOAD'), 0xFF, "RELOAD masked")
    wr(m, 'COMPARE', 0x101);       eq(rd(m, 'COMPARE'), 0x01, "COMPARE masked")
    wr(m, 'IRQ_EN', 7);            eq(rd(m, 'IRQ_EN'), 3, "IRQ_EN has 2 bits")
    wr(m, 'CTRL', 0xF);            eq(rd(m, 'CTRL'), 0xB, "LOAD bit never stored, reads 0")
    wr(m, 'CTRL', 0xFFFFFFFF);     eq(rd(m, 'CTRL'), 0xB, "only bits 0,1,3 stored")

@test
def t03_read_only_writes_ignored():
    m = TimerModel(8)
    wr(m, 'LOAD_VAL', 9); wr(m, 'CTRL', LD)                                  # COUNT = 9, timer not running
    wr(m, 'COUNT', 0xFF);  eq(rd(m, 'COUNT'), 9, "write to COUNT ignored")
    wr(m, 'IRQ_ID', 3);    eq(rd(m, 'IRQ_ID'), 0, "write to IRQ_ID ignored")

@test
def t04_unaligned_and_unmapped():
    m = TimerModel(8)
    wr(m, 'LOAD_VAL', 5)
    wr(m, 0x05, 0x77);  eq(rd(m, 'LOAD_VAL'), 5, "unaligned write ignored")
    eq(rd(m, 0x05), 0, "unaligned read returns 0")
    for a in (0x24, 0x28, 0x3C): wr(m, a, 0x55); eq(rd(m, a), 0, "unmapped read 0 at %#x" % a)
    for r in OFS:
        if r != 'LOAD_VAL': eq(rd(m, r), 0, "no side effect on " + r)

@test
def t05_re_gating_and_read_during_write():
    m = TimerModel(8)
    wr(m, 'LOAD_VAL', 5)
    eq(m.cycle(re=0, addr=OFS['LOAD_VAL']).rdata, 0, "re=0 gives rdata 0")
    o = m.cycle(we=1, re=1, addr=OFS['LOAD_VAL'], wdata=9)
    eq(o.rdata, 5, "read during write returns the OLD value")
    eq(rd(m, 'LOAD_VAL'), 9, "write took effect after the edge")

@test
def t06_load_works_when_stopped():
    m = TimerModel(8)
    wr(m, 'LOAD_VAL', 5); wr(m, 'CTRL', LD)
    eq(m.count, 5, "LOAD with ENABLE=0 RUN=0 loads COUNT")
    eq(counts(m, 3), [5, 5, 5], "stopped timer holds")
    eq(rd(m, 'CTRL'), 0, "LOAD reads back 0")

@test
def t07_basic_counting():
    m = TimerModel(4)
    wr(m, 'LOAD_VAL', 3); wr(m, 'CTRL', EN | RUN | LD)
    eq(m.count, 3, "count after the LOAD edge")
    eq(counts(m, 5), [4, 5, 6, 7, 8], "count +1 per clock")

@test
def t08_overflow_loads_reload():
    m = TimerModel(3)
    wr(m, 'RELOAD', 2); wr(m, 'LOAD_VAL', 6); wr(m, 'IRQ_EN', 1); wr(m, 'CTRL', EN | RUN | LD)
    o1 = m.cycle(); eq((m.count, o1.ovf_pulse, o1.irq), (7, 0, 0), "edge 1")
    o2 = m.cycle(); eq((m.count, o2.ovf_pulse, m.pending, o2.irq, o2.irq_id), (2, 1, 1, 1, 1), "overflow edge")
    o3 = m.cycle(); eq((m.count, o3.ovf_pulse, m.pending, o3.irq), (3, 0, 1, 1), "pulse is one cycle, pending stays")
    eq(counts(m, 5), [4, 5, 6, 7, 2], "second overflow reloads again")

@test
def t09_prescaler():
    m = TimerModel(8)
    wr(m, 'PRESCALE', 2); wr(m, 'LOAD_VAL', 0); wr(m, 'CTRL', EN | RUN | LD)
    eq(counts(m, 9), [0, 0, 1, 1, 1, 2, 2, 2, 3], "one tick every PRESCALE+1 = 3 clocks")

@test
def t10_prescale_lowered_during_count():
    m = TimerModel(8)
    wr(m, 'PRESCALE', 10); wr(m, 'LOAD_VAL', 0); wr(m, 'CTRL', EN | RUN | LD)
    eq(counts(m, 5), [0] * 5, "no tick yet")
    eq(m.pre_cnt, 5, "prescaler counter is 5")
    wr(m, 'PRESCALE', 1)
    eq((m.count, m.pre_cnt), (0, 6), "write edge still uses the old PRESCALE (no tick)")
    m.cycle(); eq(m.count, 1, ">= test: tick right after PRESCALE falls below pre_cnt")
    eq(m.pre_cnt, 0, "prescaler counter restarts after the tick")

@test
def t11_compare_once_per_pass_with_prescaler():
    m = TimerModel(8)
    wr(m, 'COMPARE', 2); wr(m, 'PRESCALE', 3); wr(m, 'IRQ_EN', 2); wr(m, 'LOAD_VAL', 0); wr(m, 'CTRL', EN | RUN | LD)
    pulses = []
    for e in range(1, 17):
        o = m.cycle(); pulses.append(o.cmp_pulse)
    eq(pulses, [1 if e == 12 else 0 for e in range(1, 17)], "exactly one compare pulse, on the tick that leaves COUNT==COMPARE")
    eq((m.pending, m.count), (2, 4), "pending[1] set, count 4 after 16 edges")

@test
def t12_simultaneous_overflow_and_compare():
    m = TimerModel(2)
    wr(m, 'COMPARE', 3); wr(m, 'RELOAD', 0); wr(m, 'LOAD_VAL', 2); wr(m, 'IRQ_EN', 3); wr(m, 'CTRL', EN | RUN | LD)
    m.cycle()
    o = m.cycle()
    eq((o.ovf_pulse, o.cmp_pulse, m.pending, o.irq_id, o.irq, m.count), (1, 1, 3, 1, 1, 0), "both events together")
    wr(m, 'IRQ_PENDING', 1)
    eq((m.pending, m.irq_id()), (2, 2), "after clearing overflow, compare is next")

@test
def t13_load_beats_events():
    m = TimerModel(3)
    wr(m, 'LOAD_VAL', 7); wr(m, 'CTRL', EN | RUN | LD)
    eq(m.count, 7, "count at the maximum")
    o = wr(m, 'CTRL', EN | RUN | LD)
    eq((o.ovf_pulse, o.cmp_pulse, m.pending, m.count), (0, 0, 0, 7), "LOAD on the overflow edge suppresses the event")
    o = m.cycle(); eq((o.ovf_pulse, m.pending), (1, 1), "overflow happens on the next edge")

@test
def t14_oneshot_stops_at_overflow():
    m = TimerModel(3)
    wr(m, 'RELOAD', 5); wr(m, 'LOAD_VAL', 6); wr(m, 'CTRL', EN | RUN | OS | LD)
    eq(rd(m, 'CTRL'), 0xB, "CTRL before")
    m.cycle(); m.cycle()
    eq((m.count, m.pending, rd(m, 'CTRL')), (5, 1, 0x9), "overflow: RUN cleared, ENABLE and ONESHOT stay")
    eq(counts(m, 3), [5, 5, 5], "stays stopped, COUNT keeps RELOAD")

@test
def t15_hardware_run_clear_beats_software_write():
    m = TimerModel(3)
    wr(m, 'RELOAD', 5); wr(m, 'LOAD_VAL', 6); wr(m, 'CTRL', EN | RUN | OS | LD)
    m.cycle()
    wr(m, 'CTRL', EN | RUN | OS)                      # this is the overflow edge; software tries RUN=1
    eq(rd(m, 'CTRL'), 0x9, "hardware clear wins, ENABLE and ONESHOT follow the write")
    m2 = TimerModel(3)
    wr(m2, 'RELOAD', 5); wr(m2, 'LOAD_VAL', 6); wr(m2, 'CTRL', EN | RUN | OS | LD)
    m2.cycle()
    wr(m2, 'CTRL', EN | RUN)                          # overflow edge, software also clears ONESHOT
    eq(rd(m2, 'CTRL'), 0x1, "pre-edge ONESHOT=1 stops the timer even though the write clears ONESHOT")

@test
def t16_hardware_set_beats_software_clear():
    m = TimerModel(2)
    wr(m, 'LOAD_VAL', 3); wr(m, 'RELOAD', 0); wr(m, 'COMPARE', 1); wr(m, 'CTRL', EN | RUN | LD)
    o = wr(m, 'IRQ_PENDING', 3)                       # overflow edge, software clears both
    eq((o.ovf_pulse, m.pending), (1, 1), "overflow set wins over the clear (compare is not set: COUNT was 3)")

@test
def t17_irq_timing():
    m = TimerModel(3)
    wr(m, 'LOAD_VAL', 7); wr(m, 'RELOAD', 0); wr(m, 'COMPARE', 5); wr(m, 'CTRL', EN | RUN | LD)
    o = m.cycle(); eq((m.pending, o.irq), (1, 0), "pending set, IRQ_EN=0 so irq low")
    o = wr(m, 'IRQ_EN', 1); eq(o.irq, 1, "irq rises after the IRQ_EN write edge")
    o = wr(m, 'IRQ_PENDING', 1); eq((m.pending, o.irq), (0, 0), "irq falls after the W1C edge")

@test
def t18_w1c_is_selective():
    m = TimerModel(2)
    wr(m, 'COMPARE', 3); wr(m, 'RELOAD', 0); wr(m, 'LOAD_VAL', 3); wr(m, 'CTRL', EN | RUN | LD)
    m.cycle(); eq(m.pending, 3, "both set")
    wr(m, 'IRQ_PENDING', 1); eq(m.pending, 2, "clear bit 0 only")
    wr(m, 'IRQ_PENDING', 0); eq(m.pending, 2, "writing 0 changes nothing")
    wr(m, 'IRQ_PENDING', 2); eq(m.pending, 0, "clear bit 1")

@test
def t19_irq_id_masking_and_priority():
    m = TimerModel(2)
    wr(m, 'COMPARE', 3); wr(m, 'RELOAD', 0); wr(m, 'LOAD_VAL', 3); wr(m, 'CTRL', EN | RUN | LD); m.cycle()
    eq((rd(m, 'IRQ_ID'), m.irq()), (0, 0), "pending but nothing enabled")
    wr(m, 'IRQ_EN', 2); eq((rd(m, 'IRQ_ID'), m.irq()), (2, 1), "only compare enabled")
    wr(m, 'IRQ_EN', 3); eq(rd(m, 'IRQ_ID'), 1, "overflow has priority")
    wr(m, 'IRQ_EN', 1); eq(rd(m, 'IRQ_ID'), 1, "overflow enabled")

@test
def t20_width_one():
    m = TimerModel(1)
    wr(m, 'CTRL', EN | RUN | LD)
    ov, cm = [], []
    for _ in range(4):
        o = m.cycle(); ov.append(o.ovf_pulse); cm.append(o.cmp_pulse)
    eq(ov, [0, 1, 0, 1], "WIDTH=1 overflow every second clock")
    eq(cm, [1, 0, 1, 0], "WIDTH=1 compare with COMPARE=0 on the other clocks")

@test
def t21_hold_and_prescaler_state_when_stopped():
    m = TimerModel(8)
    wr(m, 'PRESCALE', 3); wr(m, 'CTRL', EN | RUN | LD)
    m.cycle(); eq((m.count, m.pre_cnt), (0, 1), "one clock of counting")
    wr(m, 'CTRL', EN)                                  # stop, the write edge still counts from pre-edge values
    eq((m.count, m.pre_cnt), (0, 2), "stop edge counted with pre-edge RUN=1")
    eq(counts(m, 5), [0] * 5, "COUNT holds"); eq(m.pre_cnt, 2, "prescaler counter holds")
    wr(m, 'CTRL', EN | RUN); eq(m.pre_cnt, 2, "resume edge does not count")
    m.cycle(); eq((m.count, m.pre_cnt), (0, 3), "first counting edge")
    m.cycle(); eq((m.count, m.pre_cnt), (1, 0), "tick")

@test
def t22_enable_and_run_both_needed():
    m = TimerModel(8)
    wr(m, 'CTRL', EN);  eq(counts(m, 3), [0, 0, 0], "ENABLE alone does not count")
    wr(m, 'CTRL', RUN); eq(counts(m, 3), [0, 0, 0], "RUN alone does not count")
    wr(m, 'CTRL', EN | RUN); eq(counts(m, 2), [1, 2], "both count")   # first edge of this call: pre-edge state counted

@test
def t23_compare_written_equal_to_count():
    m = TimerModel(8)
    wr(m, 'PRESCALE', 5); wr(m, 'LOAD_VAL', 5); wr(m, 'CTRL', EN | RUN | LD)
    wr(m, 'COMPARE', 5)
    seq = [m.cycle().cmp_pulse for _ in range(6)]
    eq(seq, [0, 0, 0, 0, 1, 0], "match at the next tick (the 5th edge after the write edge: pre_cnt 1..5, tick at 5>=5)")
    eq(m.count, 6, "counter advanced after the tick")

@test
def t24_reload_equal_to_compare():
    m = TimerModel(2)
    wr(m, 'RELOAD', 1); wr(m, 'COMPARE', 1); wr(m, 'LOAD_VAL', 3); wr(m, 'CTRL', EN | RUN | LD)
    o1 = m.cycle(); eq((o1.ovf_pulse, o1.cmp_pulse, m.count), (1, 0, 1), "overflow, reload to 1")
    o2 = m.cycle(); eq((o2.ovf_pulse, o2.cmp_pulse, m.count), (0, 1, 2), "match on the tick after the reload")

@test
def t25_pulses_return_to_zero_every_edge():
    m = TimerModel(1)
    wr(m, 'CTRL', EN | RUN | LD)
    wr(m, 'RELOAD', 1)                                # reload value 1 = maximum: overflow on every tick
    seq = [m.cycle().ovf_pulse for _ in range(4)]
    eq(seq[1:], [1, 1, 1], "consecutive events give consecutive pulses")
    wr(m, 'CTRL', 0)
    eq(m.cycle().ovf_pulse, 0, "pulse is cleared on the first edge without an event")

@test
def t26_reset_in_the_middle():
    m = TimerModel(8)
    wr(m, 'COMPARE', 1); wr(m, 'IRQ_EN', 3); wr(m, 'LOAD_VAL', 0xFF); wr(m, 'CTRL', EN | RUN | LD); m.cycle()
    m.reset()
    for r in OFS: eq(rd(m, r), 0, "after reset " + r)
    o = m.cycle(); eq((o.ovf_pulse, o.cmp_pulse, o.irq), (0, 0, 0), "outputs low after reset")

@test
def t27_all_nine_registers_visible_every_cycle():
    m = TimerModel(8)
    wr(m, 'LOAD_VAL', 4); wr(m, 'RELOAD', 1); wr(m, 'COMPARE', 6); wr(m, 'PRESCALE', 0); wr(m, 'IRQ_EN', 3)
    o = wr(m, 'CTRL', EN | RUN | LD)
    o = m.cycle()
    eq(o.pre_regs['COUNT'], 4, "pre-edge snapshot shows COUNT"); eq(o.pre_regs['CTRL'], 3, "pre-edge CTRL")
    eq(sorted(o.pre_regs), sorted(OFS), "all nine registers present")

@test
def t28_invariants_random_traffic():
    rnd = random.Random(20261227)
    for width in (1, 3, 8, 32):
        m = TimerModel(width); M = (1 << width) - 1
        for _ in range(60000):
            we, re = rnd.random() < .35, rnd.random() < .5
            addr = rnd.choice([0, 4, 8, 12, 16, 20, 24, 28, 32, rnd.randrange(64)])
            wd = rnd.choice([0, 1, 2, 3, 4, 7, 8, 11, 15, M, rnd.getrandbits(32)])
            pc = (m.enable & m.run, m.count, m.pre_cnt, m.pending, m.irq_en)
            ps = (m.load_val, m.reload, m.compare, m.prescale)
            o = m.cycle(we, re, addr, wd)
            hit_w = we and addr % 4 == 0 and addr <= 0x20
            eq(m.irq(), 1 if (m.pending & m.irq_en) else 0, "irq equation")
            if not pc[0] and not (hit_w and addr == 0 and wd & 4):
                eq((m.count, m.pre_cnt), (pc[1], pc[2]), "hold when not counting")
            if not (hit_w and addr == 0x1C):
                eq(m.pending & pc[3], pc[3], "pending bits only fall through W1C")
            if o.ovf_pulse or o.cmp_pulse: eq(m.pending & ((o.ovf_pulse) | (o.cmp_pulse << 1)), (o.ovf_pulse) | (o.cmp_pulse << 1), "pulse implies pending")
            if not (hit_w and addr in (4, 8, 12, 16)):
                eq((m.load_val, m.reload, m.compare, m.prescale), ps, "config registers change only by their own write")
            if hit_w and addr in (0x14, 0x20):
                eq(m.regs()['COUNT'] , m.count, "read only write has no side effect on COUNT view")
            for k in ('LOAD_VAL', 'RELOAD', 'COMPARE', 'COUNT'): assert m.regs()[k] <= M
            assert m.prescale <= 0xFFFF and m.pending <= 3 and m.irq_en <= 3

@test
def t29_load_restarts_the_prescaler():
    m = TimerModel(8)
    wr(m, 'PRESCALE', 5); wr(m, 'LOAD_VAL', 10); wr(m, 'CTRL', EN | RUN | LD)
    counts(m, 3); eq(m.pre_cnt, 3, "prescaler counter at 3")
    wr(m, 'CTRL', EN | RUN | LD)                       # second LOAD
    eq((m.count, m.pre_cnt), (10, 0), "LOAD reloads COUNT and clears the prescaler counter")
    eq(counts(m, 6), [10, 10, 10, 10, 10, 11], "next tick is exactly PRESCALE+1 = 6 clocks after LOAD")

@test
def t30_load_suppresses_compare():
    m = TimerModel(8)
    wr(m, 'COMPARE', 7); wr(m, 'LOAD_VAL', 7); wr(m, 'CTRL', EN | RUN | LD)     # COUNT = 7 = COMPARE, next edge would match
    o = wr(m, 'CTRL', EN | RUN | LD)
    eq((o.cmp_pulse, m.pending, m.count), (0, 0, 7), "LOAD on a compare edge suppresses the match")
    o = m.cycle(); eq((o.cmp_pulse, m.pending), (1, 2), "match happens on the next edge")

if __name__ == '__main__':
    print("Reference model validation  |  python %s  |  %s" % (platform.python_version(), platform.platform()))
    fails = 0
    for t in TESTS:
        try:
            t(); print("PASS  %s" % t.__name__)
        except AssertionError as e:
            fails += 1; print("FAIL  %s : %s" % (t.__name__, e))
    print("RESULT tests=%d passed=%d failed=%d checks=%d" % (len(TESTS), len(TESTS) - fails, fails, CHECKS))
    sys.exit(1 if fails else 0)
