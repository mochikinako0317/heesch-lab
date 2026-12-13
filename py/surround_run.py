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


def prereg3_pick(n, per1=150, per0=20):
    """Prereg 3 sample: the prereg-2 sample of pack_run.py (seed n), then all Hc >= 2, a Random(n + 1000) subsample of
    per1 of its Hc = 1 shapes and per0 of its Hc = 0 shapes, so g and g1 are measured on the same shapes."""
    nt = sorted([r for r in load_census(n) if r["tiles"] is False], key=lambda r: r["s"])
    rng = random.Random(n)
    grp = {h: [r for r in nt if r["hc"] == h] for h in (0, 1)}
    p2 = {h: (g if len(g) <= 300 else rng.sample(g, 300)) for h, g in grp.items()}
    r2 = random.Random(n + 1000)
    return [r for r in nt if r["hc"] >= 2] + r2.sample(p2[1], per1) + r2.sample(p2[0], per0)


if __name__ == "__main__" and sys.argv[1] == "prereg3":
    n, workers = int(sys.argv[2]), int(sys.argv[3])
    pick = prereg3_pick(n)
    path = os.path.join(ROOT, "results/carve/g1_n%d_prereg3.jsonl" % n)
    done = {json.loads(l)["s"] for l in open(path)} if os.path.exists(path) else set()
    todo = [r for r in pick if r["s"] not in done]
    print("todo", len(todo), flush=True)
    with Pool(workers) as p, open(path, "a") as f:
        for o in p.imap_unordered(work, todo, chunksize=1):
            f.write(json.dumps(o) + "\n")
            f.flush()
    print("DONE", n, flush=True)
elif __name__ == "__main__":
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
