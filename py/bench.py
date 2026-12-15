"""SAT-solver benchmark on Heesch instances (the shapes whose 120 s CP-SAT calls timed out in the n = 12, 13 census).
Each (instance, solver) runs in its own process with a wall-clock limit. Instances use eager hole clauses for all
holes of <= 5 cells (as resolve.py), so every solver sees the same CNF; lazy cuts handle larger holes.
usage: bench.py workers limit_s [solver ...]   -> results/bench/bench.jsonl (resumable)"""
import json
import os
import sys
import time
from multiprocessing import get_context
from multiprocessing.pool import ThreadPool as Pool

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SAT = os.path.expanduser("~/.local/opt/sat")
SOLVERS = ["cpsat", "pysat:cadical195", "pysat:glucose4", "ext:" + SAT + "/cadical", "ext:" + SAT + "/kissat",
           "ext:" + SAT + "/ae-kissat-mab", "ext:" + SAT + "/cryptominisat5"]
OUT = os.path.join(ROOT, "results/bench/bench.jsonl")


def instances():
    out = []
    for n in (12, 13):
        p = os.path.join(ROOT, "results/census/resolved_n%d.jsonl" % n)
        rows = {}
        for l in open(p):  # later rows override earlier ones (as load_census)
            r = json.loads(l)
            rows[r["s"]] = r
        for r in rows.values():
            if r.get("tiles") is not False:
                continue
            hc = r.get("hc")
            if hc is None:
                out.append({"n": n, "s": r["s"], "mode": "hc", "k": 1, "expect": None})
                continue
            out.append({"n": n, "s": r["s"], "mode": "hc", "k": hc + 1, "expect": False})
            if hc >= 1:
                out.append({"n": n, "s": r["s"], "mode": "hc", "k": hc, "expect": True})
    seen, uniq = set(), []
    for i in out:
        key = (i["s"], i["mode"], i["k"])
        if key not in seen:
            seen.add(key)
            uniq.append(i)
    return uniq


def _child(inst, solver, limit, q):
    import heesch
    import cnf
    import resolve
    from poly import dec
    heesch.SMALL = resolve.fixed_upto(5)
    sh = dec(inst["s"])
    t = time.time()
    if solver == "cpsat":
        st, _ = heesch.Corona(sh).solve(inst["k"], time_limit=limit, mode=inst["mode"])
        info = {}
    else:
        ph = solver.endswith("+ph")  # with eager pairwise hole clauses
        st, _, info = cnf.CnfCorona(sh).solve_cnf(inst["k"], solver[:-3] if ph else solver, inst["mode"],
                                                  time_limit=limit, pair_holes=ph)
    q.put({"status": st, "sec": time.time() - t, **info})


def run(job):
    inst, solver, limit = job
    ctx = get_context("fork")
    q = ctx.Queue()
    p = ctx.Process(target=_child, args=(inst, solver, limit, q))
    t = time.time()
    p.start()
    p.join(limit + 30)
    if p.is_alive():
        p.kill()
        p.join()
        res = {"status": None, "sec": time.time() - t, "killed": True}
    else:
        res = q.get() if not q.empty() else {"status": "error", "sec": time.time() - t}
    return {**inst, "solver": solver.split("/")[-1], **res}


if __name__ == "__main__":
    workers, limit = int(sys.argv[1]), float(sys.argv[2])
    solvers = sys.argv[3:] or SOLVERS
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    done = set()
    if os.path.exists(OUT):
        for l in open(OUT):
            r = json.loads(l)
            done.add((r["s"], r["mode"], r["k"], r["solver"]))
    jobs = [(i, s, limit) for s in solvers for i in instances() if (i["s"], i["mode"], i["k"], s.split("/")[-1]) not in done]
    print("jobs", len(jobs), flush=True)
    with Pool(workers) as p, open(OUT, "a") as f:
        for r in p.imap_unordered(run, jobs, chunksize=1):
            f.write(json.dumps(r) + "\n")
            f.flush()
    print("DONE", flush=True)
