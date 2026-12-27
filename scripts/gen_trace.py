#!/usr/bin/env python3
"""Generate stimulus + expected-result traces for the trace-compare testbench.

The expected values come ONLY from model/ref_model.py (independent Python reference model).
Files per width W:  <prefix>_w<W>.stim  one line per clock cycle:  rst_we_re_addr_wdata packed as one hex word
                    <prefix>_w<W>.exp   rdata, nine post-edge register values, flags(ovf,cmp,irq)   (all hex)
usage: gen_trace.py --kind directed|random --seed S --cycles 1:300000,3:300000,8:1000000,32:1000000 --prefix /tmp/t
"""
import argparse, os, random, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "model"))
from ref_model import TimerModel, OFS

REGNAMES = ["CTRL", "LOAD_VAL", "RELOAD", "COMPARE", "PRESCALE", "COUNT", "IRQ_EN", "IRQ_PENDING", "IRQ_ID"]
CTRL, LV, RL, CP, PS, CNT, IE, PEND, IDR = (OFS[n] for n in REGNAMES)
EN, RUN, LOAD, ONE = 1, 2, 4, 8


class Trace:
    def __init__(s, W):
        s.W, s.M = W, (1 << W) - 1
        s.m = TimerModel(W)
        s.stim, s.exp = [], []
        s.stats = dict(cycles=0, ovf=0, cmp=0, both=0, oneshot_stop=0, loads=0, resets=0, set_beats_clear=0, reads=0, writes=0, irq_cycles=0)

    def step(s, rst=0, we=0, re=0, addr=0, wdata=0):
        addr &= 0x3F; wdata &= 0xFFFFFFFF
        s.stim.append("%011x" % ((rst << 40) | (we << 39) | (re << 38) | (addr << 32) | wdata))
        st = s.stats; st["cycles"] += 1
        if rst:
            s.m.reset(); st["resets"] += 1
            regs = s.m.regs(); rdata = 0; fl = 0
        else:
            pre = s.m
            lc = we and addr == CTRL and (wdata >> 2) & 1
            os_pre = pre.oneshot
            o = s.m.cycle(we, re, addr, wdata)
            regs, rdata = o.post_regs, o.rdata
            fl = (o.ovf_pulse << 2) | (o.cmp_pulse << 1) | o.irq
            st["ovf"] += o.ovf_pulse; st["cmp"] += o.cmp_pulse; st["both"] += o.ovf_pulse & o.cmp_pulse
            st["oneshot_stop"] += o.ovf_pulse & os_pre; st["loads"] += 1 if lc else 0
            st["set_beats_clear"] += 1 if (we and addr == PEND and o.ovf_pulse and wdata & 1) or (we and addr == PEND and o.cmp_pulse and wdata & 2) else 0
            st["reads"] += re; st["writes"] += we; st["irq_cycles"] += o.irq
        s.exp.append("%x %s %x" % (rdata, " ".join("%x" % regs[n] for n in REGNAMES), fl))

    def wr(s, a, v, **k): s.step(we=1, addr=a, wdata=v, **k)
    def rd(s, a): s.step(re=1, addr=a)
    def idle(s, n=1):
        for _ in range(n): s.step()
    def rdall(s):
        for a in (CTRL, LV, RL, CP, PS, CNT, IE, PEND, IDR): s.rd(a)
    def reset(s, n=2):
        for _ in range(n): s.step(rst=1)
    def save(s, prefix):
        open("%s_w%d.stim" % (prefix, s.W), "w").write("\n".join(s.stim) + "\n")
        open("%s_w%d.exp" % (prefix, s.W), "w").write("\n".join(s.exp) + "\n")


# ------------------------------------------------------------------ directed scenarios
def directed(W):
    t = Trace(W); M = t.M
    pats = [0, M, 1, M >> 1, (0x55555555 & M), (0xAAAAAAAA & M)] + [1 << i for i in range(W)]
    t.reset(3)
    # d01 reset values + unmapped/unaligned sweep
    t.rdall()
    for a in range(64):
        t.rd(a)
    for a in range(64):                       # writes everywhere with all-ones, then read all: only mapped RW regs change
        t.wr(a, 0xFFFFFFFF)
    t.rdall(); t.reset(1); t.rdall()
    # d02 register read/write patterns, including upper wdata bits that must be ignored
    for a in (LV, RL, CP):
        for p in pats:
            t.wr(a, p | (0xFFFF0000 if W < 32 else 0)); t.rd(a)
    for p in (0, 1, 0xFFFF, 0x5555, 0xAAAA, 0xFFFFFFFF, 0x12345678):
        t.wr(PS, p); t.rd(PS)
    for p in range(4):
        t.wr(IE, p | 0xFFFFFFFC); t.rd(IE)
    for p in range(16):
        t.wr(CTRL, p); t.rd(CTRL)            # LOAD bit must read 0
    # d03 read-only registers ignore writes; IRQ_ID write ignored
    t.wr(CNT, 0xFFFFFFFF); t.rd(CNT); t.wr(IDR, 3); t.rd(IDR)
    # d04 plain counting, prescale 0
    t.reset(1); t.wr(LV, 0); t.wr(CTRL, LOAD); t.wr(CTRL, EN | RUN)
    for _ in range(8): t.rd(CNT)
    t.wr(CTRL, EN); t.idle(3); t.rd(CNT); t.wr(CTRL, RUN); t.idle(3); t.rd(CNT)        # ENABLE-only / RUN-only do not count
    # d05 prescale classes
    for ps in (1, 2, 3, 7):
        t.reset(1); t.wr(PS, ps); t.wr(CTRL, LOAD | EN | RUN)
        for _ in range(3 * (ps + 1) + 2): t.rd(CNT)
    # d06 LOAD while stopped / running / ENABLE off, LOAD bits combined with other bits
    t.reset(1); t.wr(LV, 5 & M); t.wr(CTRL, LOAD); t.rd(CNT); t.wr(CTRL, LOAD | EN | RUN); t.idle(3); t.wr(LV, 1 & M)
    t.wr(CTRL, LOAD | EN | RUN); t.rd(CNT); t.wr(CTRL, LOAD); t.idle(2); t.rd(CNT); t.rd(CTRL)
    # d07/d09/d15 event aligned write sweeps: a single write at offset k around an overflow / compare event
    def setup(ctrl, ps=0, lv=None, rl=0, cp=None, ie=3):
        t.reset(1)
        t.wr(PS, ps); t.wr(RL, rl); t.wr(LV, (M - 3 if lv is None else lv) & M)
        t.wr(CP, ((M - 1) if cp is None else cp) & M); t.wr(IE, ie); t.wr(CTRL, LOAD)
        t.wr(CTRL, ctrl)
    for ctrl in (EN | RUN, EN | RUN | ONE):
        for ps in (0, 1, 2):
            for k in range(0, 8 + 4 * ps):
                for (a, v) in ((PEND, 3), (PEND, 1), (PEND, 2), (CTRL, EN | RUN), (CTRL, EN), (CTRL, 0), (CTRL, EN | RUN | ONE),
                               (CTRL, LOAD | EN | RUN), (LV, 0), (RL, M), (CP, M), (PS, 0), (IE, 0)):
                    setup(ctrl, ps)
                    t.idle(k); t.wr(a, v); t.idle(3 + 2 * ps); t.rdall()
    # d08 compare == all ones (both events), priority and W1C
    setup(EN | RUN, 0, lv=M - 2, cp=M); t.idle(6); t.rdall(); t.wr(PEND, 1); t.rdall(); t.wr(PEND, 2); t.rdall()
    setup(EN | RUN, 0, lv=M - 2, cp=M, ie=2); t.idle(6); t.rdall(); t.wr(IE, 1); t.rdall(); t.wr(IE, 0); t.rdall()
    # d10 prescale changed on the fly
    t.reset(1); t.wr(PS, 20); t.wr(CTRL, LOAD | EN | RUN); t.idle(10); t.wr(PS, 3); t.idle(6); t.wr(PS, 40); t.idle(30); t.wr(PS, 0); t.idle(5); t.rdall()
    # d11 compare changed on the fly, compare equal to current count, reload equal to compare
    t.reset(1); t.wr(IE, 2); t.wr(LV, 2 & M); t.wr(CP, 0); t.wr(CTRL, LOAD | EN | RUN); t.wr(CP, 5 & M); t.idle(8); t.wr(CP, M); t.idle(3); t.rdall()
    t.reset(1); t.wr(IE, 3); t.wr(RL, 1 & M); t.wr(CP, 1 & M); t.wr(LV, M - 1); t.wr(CTRL, LOAD | EN | RUN); t.idle(8); t.rdall()
    # d12 read during write to the same address (re and we together): old value must be returned
    t.reset(1)
    for a, v in ((LV, 7), (RL, 3), (CP, 4), (PS, 9), (IE, 3), (CTRL, EN), (PEND, 3), (CNT, 9), (IDR, 3)):
        t.step(we=1, re=1, addr=a, wdata=v); t.rd(a)
    # d13 reset in the middle of activity, also with we active
    t.reset(1); t.wr(IE, 3); t.wr(LV, M - 1); t.wr(CTRL, LOAD | EN | RUN); t.idle(2); t.step(rst=1, we=1, addr=CTRL, wdata=EN | RUN); t.rdall(); t.idle(3); t.rdall()
    # d14 IRQ_EN behaviour: pending persists while disabled
    setup(EN | RUN, 0, ie=0); t.idle(5); t.rdall(); t.wr(IE, 1); t.rdall(); t.wr(IE, 2); t.rdall(); t.wr(IE, 3); t.rdall(); t.wr(PEND, 3); t.rdall()
    # d16 back-to-back events: RELOAD all ones -> overflow every tick, consecutive pulses
    for ps in (0, 1):
        t.reset(1); t.wr(PS, ps); t.wr(RL, M); t.wr(IE, 3); t.wr(LV, M); t.wr(CTRL, LOAD | EN | RUN); t.idle(10); t.rdall()
        t.wr(PEND, 3); t.idle(3); t.wr(CTRL, 0); t.idle(3); t.rdall()
    # d17 ONESHOT behaviour: stops on overflow, restart by software, ENABLE/ONESHOT follow the write
    setup(EN | RUN | ONE); t.idle(6); t.rd(CTRL); t.wr(CTRL, EN | RUN); t.idle(3); t.rd(CTRL)
    setup(EN | RUN | ONE); t.idle(4); t.wr(CTRL, RUN); t.idle(4); t.rd(CTRL)
    # d18 maximum prescale: the prescaler counts all the way to 0xFFFF, ticks once, restarts
    t.reset(1); t.wr(PS, 0xFFFF); t.wr(IE, 3); t.wr(LV, M - 1); t.wr(CP, M); t.wr(CTRL, LOAD | EN | RUN)
    t.idle(65536 + 3); t.rdall(); t.idle(65536 + 3); t.rdall()
    return t


# ------------------------------------------------------------------ random traffic
def rand_trace(W, seed, cycles):
    rnd = random.Random(seed * 1000003 + W)
    t = Trace(W); M = t.M
    t.reset(2)
    def small(): return rnd.choice([0, 0, 1, 2, 3, 4, 5, 7])
    def wval(a):
        c = t.m.count
        if a in (LV, RL):
            return rnd.choice([M, (M - small()) & M, small() & M, rnd.getrandbits(32) & M, (M - small() - 1) & M, 0]) | (rnd.getrandbits(32) & ~M & 0xFFFFFFFF if rnd.random() < 0.3 else 0)
        if a == CP:
            return rnd.choice([(c + small()) & M, c, M, 0, rnd.getrandbits(32) & M, (t.m.reload + small()) & M])
        if a == PS:
            return rnd.choice([0, 0, 0, 1, 1, 2, 3, small(), rnd.randrange(0, 24), rnd.getrandbits(16)]) if rnd.random() < 0.97 else rnd.getrandbits(32)
        if a == IE: return rnd.choice([3, 3, 1, 2, 0]) | (rnd.getrandbits(30) << 2 if rnd.random() < 0.2 else 0)
        if a == PEND: return rnd.choice([3, 1, 2, 0, rnd.getrandbits(32)])
        if a == CTRL:
            v = (EN if rnd.random() < 0.85 else 0) | (RUN if rnd.random() < 0.85 else 0) | (LOAD if rnd.random() < 0.25 else 0) | (ONE if rnd.random() < 0.15 else 0)
            return v | (rnd.getrandbits(28) << 4 if rnd.random() < 0.15 else 0)
        return rnd.getrandbits(32)
    addrs = [CTRL, LV, RL, CP, PS, CNT, IE, PEND, IDR]
    wts = [14, 8, 6, 8, 5, 2, 6, 9, 1]
    p_write, p_read, p_rst = 0.30, 0.55, 0.0015
    for i in range(cycles):
        if i % 700 == 0:                       # change traffic profile
            p_write = rnd.choice([0.05, 0.15, 0.3, 0.5]); p_read = rnd.choice([0.2, 0.5, 0.9])
            p_rst = rnd.choice([0.0, 0.001, 0.004])
        if rnd.random() < p_rst:
            t.step(rst=1, we=rnd.getrandbits(1), re=rnd.getrandbits(1), addr=rnd.randrange(64), wdata=rnd.getrandbits(32)); continue
        we = 1 if rnd.random() < p_write else 0
        re = 1 if rnd.random() < p_read else 0
        if rnd.random() < 0.07:                # unmapped / unaligned address
            a = rnd.choice([rnd.randrange(64), CTRL + 1, LV + 2, IDR + 4, 0x3F, 0x24, 0x28])
        else:
            a = rnd.choices(addrs, wts)[0]
        t.step(0, we, re, a, wval(a & ~3 & 0x3F) if (we and rnd.random() < 0.97) else rnd.getrandbits(32))
        if rnd.random() < 0.01 and t.m.count != M:     # drive the counter near the top again to produce overflows at wide widths
            t.wr(LV, (M - small()) & M); t.wr(CTRL, LOAD | EN | RUN)
    return t


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--kind", required=True); ap.add_argument("--seed", type=int, default=1)
    ap.add_argument("--cycles", default="1:1000,3:1000,8:1000,32:1000"); ap.add_argument("--prefix", required=True)
    a = ap.parse_args()
    for item in a.cycles.split(","):
        W, n = (int(x) for x in item.split(":"))
        t = directed(W) if a.kind == "directed" else rand_trace(W, a.seed, n)
        t.save(a.prefix)
        print("GEN kind=%s seed=%d W=%d %s" % (a.kind, a.seed, W, " ".join("%s=%d" % kv for kv in t.stats.items())))

if __name__ == "__main__":
    main()
