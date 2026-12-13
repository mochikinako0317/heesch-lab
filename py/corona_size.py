"""Exploratory competing explanation for prereg 3: c1 = fewest tiles in a valid hole-free 1-corona (Hc mode).
Runs on the Hc >= 1 shapes of results/carve/g1_n{11,12}_prereg3.jsonl -> results/carve/c1_prereg3.jsonl.
With lazy hole cuts each solve is optimal for a relaxation, so the first hole-free OPTIMAL answer is the true minimum;
A run that used the whole 300 s may have stopped on a merely feasible (non-minimal) solution: treat sec >= 299 as not proven minimal."""
import json
import os
import sys
import time
from multiprocessing import Pool

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import heesch
from poly import dec

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def work(r):
    t = time.time()
    C = heesch.Corona(dec(r["s"]))
    C.minimize_level = 1
    st, used = C.solve(1, time_limit=300.0, mode="hc")
    c1 = sum(1 for T, i in used if i == 1) if used else None
    return {"n": r["n"], "s": r["s"], "hc": r["hc"], "c1": c1, "status": st, "sec": round(time.time() - t, 1)}


if __name__ == "__main__":
    rows = []
    for n in (11, 12):
        for l in open(os.path.join(ROOT, "results/carve/g1_n%d_prereg3.jsonl" % n)):
            r = json.loads(l)
            if r["hc"] >= 1:
                r["n"] = n
                rows.append(r)
    with Pool(int(sys.argv[1])) as p, open(os.path.join(ROOT, "results/carve/c1_prereg3.jsonl"), "w") as f:
        for o in p.imap_unordered(work, rows):
            f.write(json.dumps(o) + "\n")
            f.flush()
    print("DONE", len(rows))
