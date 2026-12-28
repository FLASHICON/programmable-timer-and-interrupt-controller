#!/usr/bin/env python3
"""Independent cycle-accurate reference model of the Programmable Timer and Interrupt Controller (spec v1.0, frozen).

One call of cycle() models ONE rising clock edge.  All rules use register values BEFORE the edge.

SAMPLING PHASE of one cycle (clock period T, inputs are driven at the falling edge, T/2 before the rising edge):
  before the edge : rdata and pre_regs (all nine register read values) are combinational from the registered state and the inputs
  at the edge     : registers, event pulses and pending flags update together
  after the edge  : ovf_pulse, cmp_pulse, irq, irq_id and post_regs show the new state
  post_regs of cycle n == pre_regs of cycle n+1.  irq and irq_id are combinational from registers, so they are valid both
  before the edge (old state) and after it (new state); the testbench checks them after the edge.
This file is written from specification/FROZEN_SPECIFICATION.md only and shares no code with the RTL.
"""
OFS = dict(CTRL=0x00, LOAD_VAL=0x04, RELOAD=0x08, COMPARE=0x0C, PRESCALE=0x10, COUNT=0x14, IRQ_EN=0x18, IRQ_PENDING=0x1C, IRQ_ID=0x20)
REGS = list(OFS)                      # the nine readable registers, in offset order
MAPPED = set(OFS.values())


class Out:
    """What the design shows for one cycle."""
    def __init__(s, rdata, pre_regs, post_regs, ovf_pulse, cmp_pulse, irq, irq_id):
        s.rdata = rdata               # combinational read data in this cycle (pre-edge state)
        s.pre_regs = pre_regs         # all nine register values just BEFORE the edge (== post_regs of the previous cycle)
        s.post_regs = post_regs       # all nine register values just AFTER the edge (state the next cycle starts from)
        s.ovf_pulse = ovf_pulse       # overflow_event after the edge
        s.cmp_pulse = cmp_pulse       # compare_event after the edge
        s.irq = irq                   # irq after the edge
        s.irq_id = irq_id             # IRQ_ID after the edge


class TimerModel:
    def __init__(self, width=32):
        if not 1 <= width <= 32:
            raise ValueError("WIDTH must be 1..32")
        self.W = width
        self.M = (1 << width) - 1     # all ones in WIDTH bits, also the register mask
        self.reset()

    def reset(self):
        self.enable = self.run = self.oneshot = 0
        self.load_val = self.reload = self.compare = self.count = 0
        self.prescale = 0
        self.pre_cnt = 0
        self.irq_en = 0
        self.pending = 0
        self.ovf_pulse = self.cmp_pulse = 0

    # ---- combinational views (functions of registered state only) ----
    def irq_id(self):
        act = self.pending & self.irq_en
        return 1 if act & 1 else (2 if act & 2 else 0)

    def irq(self):
        return 1 if (self.pending & self.irq_en) else 0

    def regs(self):
        """The nine register read values, as a read of each offset would return them."""
        return dict(CTRL=(self.oneshot << 3) | (self.run << 1) | self.enable,
                    LOAD_VAL=self.load_val, RELOAD=self.reload, COMPARE=self.compare, PRESCALE=self.prescale,
                    COUNT=self.count, IRQ_EN=self.irq_en, IRQ_PENDING=self.pending, IRQ_ID=self.irq_id())

    def read(self, addr, re):
        if not re or (addr & 3) or addr not in MAPPED:
            return 0
        return self.regs()[REGS[addr // 4]]

    # ---- one rising clock edge ----
    def cycle(self, we=0, re=0, addr=0, wdata=0):
        addr &= 0x3F
        wdata &= 0xFFFFFFFF
        pre_regs = self.regs()
        rdata = self.read(addr, re)                       # read sees the state before the edge
        wr = bool(we) and (addr & 3) == 0 and addr in MAPPED
        wa = addr if wr else -1
        # events, computed from the pre-edge state
        counting = self.enable & self.run
        load_cmd = wr and wa == OFS['CTRL'] and (wdata >> 2) & 1
        tick = counting and self.pre_cnt >= self.prescale
        ovf = bool(tick and self.count == self.M) and not load_cmd
        cmp_ = bool(tick and self.count == self.compare) and not load_cmd
        oneshot_pre = self.oneshot
        # next state
        n_count, n_pre = self.count, self.pre_cnt
        if load_cmd:
            n_count, n_pre = self.load_val, 0
        elif counting:
            if tick:
                n_pre = 0
                n_count = self.reload if ovf else (self.count + 1) & self.M
            else:
                n_pre = self.pre_cnt + 1
        n_en, n_run, n_os = self.enable, self.run, self.oneshot
        n_lv, n_rl, n_cp, n_ps, n_ie = self.load_val, self.reload, self.compare, self.prescale, self.irq_en
        clr = 0
        if wr:
            if wa == OFS['CTRL']:
                n_en, n_run, n_os = wdata & 1, (wdata >> 1) & 1, (wdata >> 3) & 1       # LOAD (bit 2) is never stored
            elif wa == OFS['LOAD_VAL']: n_lv = wdata & self.M
            elif wa == OFS['RELOAD']:   n_rl = wdata & self.M
            elif wa == OFS['COMPARE']:  n_cp = wdata & self.M
            elif wa == OFS['PRESCALE']: n_ps = wdata & 0xFFFF
            elif wa == OFS['IRQ_EN']:   n_ie = wdata & 3
            elif wa == OFS['IRQ_PENDING']: clr = wdata & 3
            # COUNT and IRQ_ID are read only: nothing happens
        if ovf and oneshot_pre:
            n_run = 0                                                                   # hardware clear beats the software write
        n_pend = (self.pending & ~clr) | (1 if ovf else 0) | (2 if cmp_ else 0)       # hardware set beats software clear
        self.count, self.pre_cnt = n_count, n_pre
        self.enable, self.run, self.oneshot = n_en, n_run, n_os
        self.load_val, self.reload, self.compare, self.prescale, self.irq_en = n_lv, n_rl, n_cp, n_ps, n_ie
        self.pending = n_pend
        self.ovf_pulse, self.cmp_pulse = int(ovf), int(cmp_)                           # re-evaluated at every edge
        return Out(rdata, pre_regs, self.regs(), self.ovf_pulse, self.cmp_pulse, self.irq(), self.irq_id())
