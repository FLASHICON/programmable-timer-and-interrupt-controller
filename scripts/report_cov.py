#!/usr/bin/env python3
"""Parse Verilator coverage.dat (genuine simulator output) into a report.
usage: report_cov.py coverage.dat [--out report.txt] [--json out.json] [--require-all]
 * user covers (assertion antecedents "*_ante" and functional covers "c_*") per width instance
 * native covergroup bins per width instance
 * code coverage of rtl/programmable_timer.sv (line, branch, expression, toggle)
Exit code 1 with --require-all when a user cover or a legal covergroup bin has count 0.
"""
import sys, re, json, collections
args = sys.argv[1:]
dat = args[0]
out = args[args.index("--out") + 1] if "--out" in args else None
js = args[args.index("--json") + 1] if "--json" in args else None
req = "--require-all" in args
user = collections.defaultdict(dict)      # name -> {inst: count}
cgb = collections.defaultdict(dict)       # bin -> {inst: count}
code = collections.defaultdict(lambda: [0, 0])   # type -> [hit, total]  (RTL only, all instances)
for raw in open(dat, "rb"):
    ln = raw.decode("latin1")
    if not ln.startswith("C '"): continue
    key, _, cnt = ln[3:].rpartition("' ")
    cnt = int(cnt)
    f = {}
    for part in key.split("\x01"):
        if "\x02" in part:
            k, v = part.split("\x02", 1); f[k] = v
    inst = re.search(r"tb_top\.r(\d+)\.dut", f.get("h", ""))
    w = inst.group(1) if inst else "-"
    t = f.get("t", "")
    if t == "user":
        user[f["o"]][w] = user[f["o"]].get(w, 0) + cnt
    elif t == "covergroup":
        m = re.match(r"timer_cov#\((\d+)\)\.cg\.(.*)", f["h"])
        cgb[m.group(2)][m.group(1)] = cnt
    elif f.get("f", "").endswith("programmable_timer.sv") and t in ("line", "branch", "expr", "toggle"):
        code[t][1] += 1; code[t][0] += 1 if cnt > 0 else 0
L = []
widths = ["1", "3", "8", "32"]
L.append("USER COVERS AND ASSERTION-ANTECEDENT COVERS (simulator counts per instance; columns W1 W3 W8 W32)")
zero = []
for name in sorted(user):
    row = [user[name].get(w, None) for w in widths]
    L.append("  %-28s %s" % (name, "  ".join("%9s" % ("-" if v is None else v) for v in row)))
    if any(v == 0 for v in row if v is not None): zero.append(name)
L.append("  user covers total=%d  with a zero count in some width=%d %s" % (len(user), len(zero), zero))
L.append("")
L.append("NATIVE COVERGROUP BINS (simulator counts; columns W1 W3 W8 W32)")
czero = []
for name in sorted(cgb):
    row = [cgb[name].get(w, None) for w in widths]
    L.append("  %-60s %s" % (name, "  ".join("%9s" % ("-" if v is None else v) for v in row)))
    if any(v == 0 for v in row if v is not None): czero.append(name)
L.append("  covergroup bins=%d  with a zero count in some width=%d" % (len(cgb), len(czero)))
if czero: L.append("  zero bins: " + ", ".join(czero))
L.append("")
L.append("RTL CODE COVERAGE (rtl/programmable_timer.sv, all four width instances merged point by point counts)")
for t in ("line", "branch", "expr", "toggle"):
    h, n = code[t]
    L.append("  %-7s %d / %d points hit = %.1f%%" % (t, h, n, 100.0 * h / n if n else 0))
txt = "\n".join(L)
print(txt)
if out: open(out, "w").write(txt + "\n")
if js: json.dump(dict(user={k: v for k, v in user.items()}, covergroup=cgb, code=code), open(js, "w"), indent=1)
if req and (zero or czero): sys.exit(1)
