#!/usr/bin/env python3
"""Self-test of the validation: inject one bug at a time into ref_model.py and confirm test_ref_model.py fails.
Run: python3 model/mutate_model.py   (exit 0 only if every mutant is detected)"""
import os, subprocess, sys, tempfile, shutil
H = os.path.dirname(os.path.abspath(__file__)); SRC = open(H + '/ref_model.py').read()
M = [("tick uses == instead of >=", "tick = counting and self.pre_cnt >= self.prescale", "tick = counting and self.pre_cnt == self.prescale"),
     ("overflow reloads 0 instead of RELOAD", "self.reload if ovf else", "0 if ovf else"),
     ("LOAD does not clear the prescaler counter", "n_count, n_pre = self.load_val, 0", "n_count, n_pre = self.load_val, self.pre_cnt"),
     ("LOAD does not suppress overflow", "ovf = bool(tick and self.count == self.M) and not load_cmd", "ovf = bool(tick and self.count == self.M)"),
     ("LOAD does not suppress compare", "cmp_ = bool(tick and self.count == self.compare) and not load_cmd", "cmp_ = bool(tick and self.count == self.compare)"),
     ("software RUN write beats hardware clear", "n_run = 0                       ", "pass                          "),
     ("ONESHOT uses the post-write value", "if ovf and oneshot_pre:", "if ovf and n_os:"),
     ("software clear beats hardware set", "n_pend = (self.pending & ~clr) | (1 if ovf else 0) | (2 if cmp_ else 0)", "n_pend = (self.pending | (1 if ovf else 0) | (2 if cmp_ else 0)) & ~clr"),
     ("overflow pending not set", "| (1 if ovf else 0) |", "| 0 |"),
     ("IRQ_ID priority reversed", "return 1 if act & 1 else (2 if act & 2 else 0)", "return 2 if act & 2 else (1 if act & 1 else 0)"),
     ("irq ignores IRQ_EN", "return 1 if (self.pending & self.irq_en) else 0", "return 1 if self.pending else 0"),
     ("read returns data when re=0", "if not re or (addr & 3) or addr not in MAPPED:", "if (addr & 3) or addr not in MAPPED:"),
     ("unaligned reads decode to the word below", "if not re or (addr & 3) or addr not in MAPPED:", "if not re or (addr & ~3) not in MAPPED:"),
     ("read-during-write bypass", "rdata = self.read(addr, re)  ", "rdata = (wdata if (we and re) else self.read(addr, re))"),
     ("LOAD bit is stored", "n_en, n_run, n_os = wdata & 1, (wdata >> 1) & 1, (wdata >> 3) & 1", "n_en, n_run, n_os = wdata & 1, (wdata >> 1) & 1, (wdata >> 2) & 1"),
     ("COUNT is writable", "# COUNT and IRQ_ID are read only: nothing happens", "if wa == OFS['COUNT']: n_count = wdata & self.M"),
     ("PRESCALE not masked to 16 bits", "n_ps = wdata & 0xFFFF", "n_ps = wdata"),
     ("event pulses not cleared on idle edges", "self.ovf_pulse, self.cmp_pulse = int(ovf), int(cmp_)", "self.ovf_pulse, self.cmp_pulse = int(ovf) or self.ovf_pulse, int(cmp_) or self.cmp_pulse"),
     ("compare uses the post-increment value", "cmp_ = bool(tick and self.count == self.compare)", "cmp_ = bool(tick and ((self.count + 1) & self.M) == self.compare)"),
     ("counter counts while only ENABLE is set", "counting = self.enable & self.run", "counting = self.enable | self.run"),
     ("W1C clears on write 0", "clr = wdata & 3", "clr = ~wdata & 3"),
     ("reset leaves pending set", "self.pending = 0\n        self.ovf_pulse", "self.pending = self.pending\n        self.ovf_pulse")]
tmp = tempfile.mkdtemp(); killed = 0
for i, (why, old, new) in enumerate(M):
    assert SRC.count(old) == 1, "pattern not unique: " + old
    d = '%s/m%d' % (tmp, i); os.makedirs(d); shutil.copy(H + '/test_ref_model.py', d)
    open(d + '/ref_model.py', 'w').write(SRC.replace(old, new))
    r = subprocess.run([sys.executable, d + '/test_ref_model.py'], capture_output=True, text=True)
    k = r.returncode != 0; killed += k
    print("%-8s %s" % ("killed" if k else "SURVIVED", why))
print("MODEL MUTATION SCORE %d/%d" % (killed, len(M))); shutil.rmtree(tmp); sys.exit(0 if killed == len(M) else 1)
