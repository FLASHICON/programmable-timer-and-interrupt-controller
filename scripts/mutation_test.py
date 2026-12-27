#!/usr/bin/env python3
"""RTL mutation test. usage: mutation_test.py <workdir> [--jobs 2]   (needs verilator on PATH, python3)
For every mutant in scripts/mutants.py: apply the single edit, build the trace-compare testbench with assertions enabled,
run directed + random traces on W=1,3,8,32 and record whether the trace compare and/or an SVA assertion detected it.
Result: <workdir>/mutation_results.json and mutation_report.md.  N mutants must all be killed; E mutants must survive and be justified."""
import argparse, sys, os, re, json, subprocess, shutil, difflib, concurrent.futures as cf
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
from mutants import M, JUST
parser = argparse.ArgumentParser(description="Run RTL mutation testing.")
parser.add_argument("workdir", help="directory for mutation builds, traces and reports")
parser.add_argument("--jobs", type=int, default=2, help="parallel mutant builds (default: 2)")
args = parser.parse_args()
if args.jobs < 1:
    parser.error("--jobs must be a positive integer")
work = os.path.abspath(args.workdir)
jobs = args.jobs
os.makedirs(work, exist_ok=True)
rtl = open(os.path.join(ROOT, "rtl/programmable_timer.sv")).read()
VFLAGS = ["--binary", "--timing", "--assert", "-Wno-fatal", "-Wno-WIDTH", "-Wno-UNUSEDSIGNAL", "-Wno-DECLFILENAME", "-O1", "--top-module", "tb_top"]
TB = [os.path.join(ROOT, "tb", f) for f in ("timer_sva.sv", "timer_cov.sv", "timer_bind.sv", "tb_top.sv")]

def gen_traces():
    tr = os.path.join(work, "traces"); os.makedirs(tr, exist_ok=True)
    if not os.path.exists(tr + "/d_w32.stim"):
        subprocess.run([sys.executable, os.path.join(HERE, "gen_trace.py"), "--kind", "directed", "--prefix", tr + "/d", "--cycles", "1:0,3:0,8:0,32:0"], check=True, stdout=subprocess.DEVNULL)
        subprocess.run([sys.executable, os.path.join(HERE, "gen_trace.py"), "--kind", "random", "--seed", "7", "--prefix", tr + "/r", "--cycles", "1:20000,3:20000,8:60000,32:60000"], check=True, stdout=subprocess.DEVNULL)
    return tr

def run_one(m, tr):
    mid, kind, desc, old, new = m
    d = os.path.join(work, mid); shutil.rmtree(d, ignore_errors=True); os.makedirs(d)
    assert rtl.count(old) == 1, mid
    mut = rtl.replace(old, new)
    open(d + "/programmable_timer.sv", "w").write(mut)
    diff = "".join(difflib.unified_diff(rtl.splitlines(1), mut.splitlines(1), "rtl/programmable_timer.sv", "mutant/" + mid, n=0))
    open(d + "/mutant.diff", "w").write(diff)
    b = subprocess.run(["verilator"] + VFLAGS + ["-Mdir", d + "/obj", "-o", "sim", d + "/programmable_timer.sv"] + TB, capture_output=True, text=True)
    if b.returncode != 0:
        return dict(id=mid, kind=kind, desc=desc, killed=False, by="BUILD ERROR (invalid mutant, not a kill)", detail=(b.stderr or b.stdout)[-300:])
    trace_fail = sva_fail = False; first = ""
    for tag in ("d", "r"):
        r = subprocess.run([d + "/obj/sim", "+TRACE=%s/%s" % (tr, tag), "+TAG=" + tag, "+verilator+error+limit+100000"], capture_output=True, text=True, timeout=600)
        out = r.stdout + r.stderr
        open(d + "/run_%s.log" % tag, "w").write(out)
        if re.search(r"RESULT \w+_total FAIL|MISMATCH", out): trace_fail = True
        if re.search(r"Assertion failed|%Error:.*assert", out): sva_fail = True
        if not first:
            mm = re.search(r"(MISMATCH[^\n]*|[^\n]*Assertion failed[^\n]*)", out)
            first = mm.group(1)[:200] if mm else ""
    by = "+".join(x for x, f in (("trace-compare", trace_fail), ("SVA", sva_fail)) if f) or "none"
    return dict(id=mid, kind=kind, desc=desc, killed=trace_fail or sva_fail, by=by, detail=first)

def main():
    tr = gen_traces()
    resf = os.path.join(work, "mutation_results.json")
    done = {r["id"]: r for r in json.load(open(resf))} if os.path.exists(resf) and os.environ.get("RESUME") else {}
    todo = [m for m in M if m[0] not in done]
    with cf.ThreadPoolExecutor(jobs) as ex:
        for res in ex.map(lambda m: run_one(m, tr), todo):
            done[res["id"]] = res; print(res["id"], res["kind"], "KILLED" if res["killed"] else "SURVIVED", res["by"], flush=True)
            json.dump([done[m[0]] for m in M if m[0] in done], open(resf, "w"), indent=1)
    rs = [done[m[0]] for m in M]
    n = [r for r in rs if r["kind"] == "N"]; e = [r for r in rs if r["kind"] == "E"]
    L = ["# RTL mutation report (generated from mutation_results.json)", "",
         "Non-equivalent mutants killed: %d / %d" % (sum(r["killed"] for r in n), len(n)),
         "Equivalent mutants (expected to survive): %d, survived: %d" % (len(e), sum(not r["killed"] for r in e)), "",
         "| ID | Kind | Mutation | Result | Detected by | First evidence |", "|---|---|---|---|---|---|"]
    for r in rs:
        L.append("| %s | %s | %s | %s | %s | %s |" % (r["id"], "non-equivalent" if r["kind"] == "N" else "equivalent", r["desc"], "KILLED" if r["killed"] else "SURVIVED", r["by"], r["detail"].replace("|", "/")))
    L += ["", "## Equivalent mutants: technical justification", ""] + ["- **%s**: %s" % (k, v) for k, v in JUST.items()]
    open(os.path.join(work, "mutation_report.md"), "w").write("\n".join(L) + "\n")
    print("MUTATION SCORE non-equivalent %d/%d; equivalent survivors %d/%d" % (sum(r["killed"] for r in n), len(n), sum(not r["killed"] for r in e), len(e)))
    bad = [r["id"] for r in n if not r["killed"]] + [r["id"] for r in e if r["killed"]]
    sys.exit(1 if bad else 0)
main()
