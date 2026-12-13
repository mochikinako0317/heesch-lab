"""g1 (py/carve.surround_gap) for all Hc >= 2 non-tilers plus a seeded sample of `per` Hc = 1 (and `per0` Hc = 0) shapes.
usage: surround_run.py n per per0 seed workers tag   -> results/carve/g1_n{n}_{tag}.jsonl"""
import json
import os
import random
import sys
import time
from multiprocessing import Pool

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import carve
from poly import dec
from summarize import load_census

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MMAX = int(os.environ.get("G1_MMAX", "8"))
GMAX = float(os.environ.get("G1_GMAX", "2.0"))


def work(r):
    t = time.time()
    o = carve.surround_gap(dec(r["s"]), MMAX, GMAX)
    o.update({"s": r["s"], "hc": r["hc"], "hh": r["hh"], "sec": round(time.time() - t, 1)})
    return o


if __name__ == "__main__":
    n, per, per0, seed, workers, tag = [int(a) for a in sys.argv[1:6]] + [sys.argv[6]]
    rows = sorted((r for r in load_census(n) if r["tiles"] is False), key=lambda r: r["s"])
    pick = [r for r in rows if r["hc"] >= 2]
    for h, k in ((1, per), (0, per0)):
        grp = [r for r in rows if r["hc"] == h]
        pick += random.Random(seed).sample(grp, min(k, len(grp)))
    path = os.path.join(ROOT, "results/carve/g1_n%d_%s.jsonl" % (n, tag))
    done = {json.loads(l)["s"] for l in open(path)} if os.path.exists(path) else set()
    todo = [r for r in pick if r["s"] not in done]
    print("todo", len(todo), flush=True)
    with Pool(workers) as p, open(path, "a") as f:
        for o in p.imap_unordered(work, todo, chunksize=1):
            f.write(json.dumps(o) + "\n")
            f.flush()
    print("DONE", n, flush=True)
