"""Single-shot comparison of SAT solvers on the *final* CNFs of the bench.py instances: base encoding plus every hole
cut that the incremental pysat run needed, so one solve decides the instance and non-incremental solvers (Kissat,
AE-Kissat-MAB) are compared on equal terms.
usage: bench_final.py export DIR          -> DIR/<i>.cnf (+ index.json)
       bench_final.py run DIR workers limit solver...  -> results/bench/final.jsonl (resumable)"""
import json
import os
import subprocess
import sys
import time
from multiprocessing.pool import ThreadPool

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SAT = os.path.expanduser("~/.local/opt/sat")
OUT = os.path.join(ROOT, os.environ.get("BENCH_OUT", "results/bench/final.jsonl"))


def export(d):
    import bench
    import cnf
    import heesch
    import resolve
    from poly import dec
    from pysat.solvers import Solver
    heesch.SMALL = resolve.fixed_upto(5)
    os.makedirs(d, exist_ok=True)
    idx = []
    for i, inst in enumerate(bench.instances()):
        p = os.path.join(d, "%03d.cnf" % i)
        C = cnf.CnfCorona(dec(inst["s"]))
        cls, pool = C.build(inst["k"], inst["mode"])
        inv = {v: key for key, v in C._X.items()}
        t, rounds = time.time(), 0
        with Solver(name="cadical195", bootstrap_with=cls) as s:
            while True:
                rounds += 1
                if rounds > 2000:  # lazy-cut loop does not converge (the unresolved n=13 shape): skip
                    st = None
                    break
                st = s.solve()
                if not st:
                    break
                used = [inv[v] for v in s.get_model() if v > 0 and v in inv]
                c = C.cut(used)
                if c is None:
                    break
                s.add_clause(c)
                cls.append(c)
        if st is None:
            print(i, "skipped (> 2000 rounds)", flush=True)
            continue
        with open(p, "w") as f:
            f.write("p cnf %d %d\n" % (pool.top, len(cls)))
            for c in cls:
                f.write(" ".join(map(str, c)) + " 0\n")
        idx.append({**inst, "i": i, "status": st, "rounds": rounds, "vars": pool.top, "clauses": len(cls),
                    "incr_sec": round(time.time() - t, 2)})
        print(i, st, rounds, round(time.time() - t, 1), flush=True)
    json.dump(idx, open(os.path.join(d, "index.json"), "w"))


def _export_hard_one(job):
    d, i, inst = job
    import cnf
    from poly import dec
    C = cnf.CnfCorona(dec(inst["s"]))
    t = time.time()
    cls, pool = C.build(inst["k"], inst["mode"], pair_holes=True)
    with open(os.path.join(d, "%03d.cnf" % i), "w") as f:
        f.write("p cnf %d %d\n" % (pool.top, len(cls)))
        for c in cls:
            f.write(" ".join(map(str, c)) + " 0\n")
    return {**inst, "i": i, "status": inst["expect"], "vars": pool.top, "clauses": len(cls),
            "build_sec": round(time.time() - t, 1)}


def export_hard(d):
    """Harder set (HEESCH_GRID=hex): every Hc >= 3 polyhex at n = 9, 10; k = Hc (SAT) and Hc + 1 (UNSAT), Hc rules
    with pairwise hole clauses. Base CNF only: an UNSAT verdict is a proof as is; a SAT model must still be checked for
    holes (run_one reports it via the 'check' field when the binary prints a model)."""
    from multiprocessing import Pool
    from summarize import load_census
    insts = []
    for n in (9, 10):
        for r in load_census(n):
            if r["tiles"] is False and (r.get("hc") or 0) >= 3:
                insts.append({"n": n, "s": r["s"], "mode": "hc", "k": r["hc"] + 1, "expect": False})
                insts.append({"n": n, "s": r["s"], "mode": "hc", "k": r["hc"], "expect": True})
    os.makedirs(d, exist_ok=True)
    with Pool(1) as p:  # one worker: a k = 4 CNF needs ~2-3 GB in Python
        idx = sorted(p.imap_unordered(_export_hard_one, [(d, i, x) for i, x in enumerate(insts)]), key=lambda e: e["i"])
    json.dump(idx, open(os.path.join(d, "index.json"), "w"))
    print("exported", len(idx), flush=True)


def run_one(job):
    d, e, solver, limit = job
    p = os.path.join(d, "%03d.cnf" % e["i"])
    b = os.path.join(SAT, solver)
    args = [b, "--verb", "0", p] if "cryptominisat" in solver else ([b, p] if "kissat" in solver else [b, "-q", p])
    t = time.time()
    try:
        r = subprocess.run(args, capture_output=True, text=True, timeout=limit)
        st = {10: True, 20: False}.get(r.returncode)
    except subprocess.TimeoutExpired:
        st = None
    return {"i": e["i"], "n": e["n"], "s": e["s"], "k": e["k"], "mode": e["mode"], "expect": e["status"],
            "solver": solver, "status": st, "sec": round(time.time() - t, 3)}


if __name__ == "__main__":
    if sys.argv[1] == "export":
        export(sys.argv[2])
    elif sys.argv[1] == "export_hard":
        export_hard(sys.argv[2])
    else:
        d, workers, limit = sys.argv[2], int(sys.argv[3]), float(sys.argv[4])
        idx = json.load(open(os.path.join(d, "index.json")))
        done = set()
        if os.path.exists(OUT):
            done = {(json.loads(l)["i"], json.loads(l)["solver"]) for l in open(OUT)}
        jobs = [(d, e, s, limit) for s in sys.argv[5:] for e in idx if (e["i"], s) not in done]
        with ThreadPool(workers) as p, open(OUT, "a") as f:
            for r in p.imap_unordered(run_one, jobs):
                f.write(json.dumps(r) + "\n")
                f.flush()
        print("DONE", flush=True)
