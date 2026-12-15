"""Classify every holeless free n-omino: tiler (proved by a periodic tiling) or non-tiler with Hc/Hh
(proved by UNSAT at level Hc+1), or inconclusive. Output: results/census/omino_n{n}.jsonl (one line per shape).

usage: python3 py/census.py n [workers] [kmax]
"""
import json
import os
import sys
import time
from multiprocessing import Pool

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import poly
from poly import load, enc
from tiler import lattice_tiles, torus_tiles
from heesch import Corona
if os.environ.get("HEESCH_ENGINE") == "cnf":
    from cnf import Corona  # noqa: F811  (same encoding, SAT backend)

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
KMAX = 5
LIMIT = float(os.environ.get("HEESCH_LIMIT", "600"))


def classify(shape):
    """tiles=True: periodic tiling found (m copies per period). tiles=False: proved non-tiler, because the
    k-corona problem with no hole rule ('free') is UNSAT at k = hfree+1. Then hc/hh as in Kaplan 2022.
    tiles=None: neither within budget."""
    t0 = time.time()
    out = {"s": enc(shape)}

    def done(**kw):
        out.update(kw)
        out["sec"] = round(time.time() - t0, 3)
        return out
    L = lattice_tiles(shape)
    if L:
        return done(tiles=True, m=1)
    if torus_tiles(shape, 2):
        return done(tiles=True, m=2)
    C = Corona(shape)
    torus_before = {3: (3, 4), 4: (5, 8)}
    hfree = None
    for k in range(1, KMAX + 1):
        if k in torus_before:
            lo, hi = torus_before[k]
            for m in range(lo, hi + 1):
                r = torus_tiles(shape, m)
                if r:
                    return done(tiles=True, m=m, lattice=r["lattice"], hfree_lb=k - 1)
        ok, _ = C.solve(k, mode="free", time_limit=LIMIT)
        if ok is None:
            return done(tiles=None, status="timeout_free@%d" % k, hfree_lb=k - 1)
        if not ok:
            hfree = k - 1
            break
    if hfree is None:
        return done(tiles=None, status="inconclusive", hfree_lb=KMAX)
    hc, wit = 0, None
    for k in range(1, hfree + 1):
        ok, w = C.solve(k, mode="hc", time_limit=LIMIT)
        if ok is None:
            return done(tiles=False, hfree=hfree, status="timeout_hc@%d" % k, hc_lb=hc)
        if not ok:
            break
        hc, wit = k, w
    hh, wh = hc, None
    if hc + 1 <= hfree:
        ok, w = C.solve(hc + 1, mode="hh", time_limit=LIMIT)
        if ok is None:
            hh = None
        elif ok:
            hh, wh = hc + 1, w
    if wit:
        out["wit"] = [[list(T), i] for T, i in wit]
    if wh:
        out["wit_hh"] = [[list(T), i] for T, i in wh]
    return done(tiles=False, hfree=hfree, hc=hc, hh=hh, status="finite")


def classify_safe(shape):
    try:
        return classify(shape)
    except MemoryError:
        return {"s": enc(shape), "tiles": None, "status": "memory"}


def main():
    n = int(sys.argv[1])
    workers = int(sys.argv[2]) if len(sys.argv) > 2 else 4
    global KMAX
    if len(sys.argv) > 3:
        KMAX = int(sys.argv[3])
    shapes = load(n)
    outp = os.path.join(ROOT, "results/census/%s_n%d.jsonl" % (poly.GRID, n))
    os.makedirs(os.path.dirname(outp), exist_ok=True)
    done = set()
    if os.path.exists(outp):
        done = {json.loads(l)["s"] for l in open(outp)}
    todo = [s for s in shapes if enc(s) not in done]
    print("n=%d shapes=%d todo=%d" % (n, len(shapes), len(todo)), flush=True)
    t0 = time.time()
    with open(outp, "a") as f, Pool(workers) as pool:
        for i, r in enumerate(pool.imap_unordered(classify_safe, todo, chunksize=8)):
            f.write(json.dumps(r) + "\n")
            if i % 500 == 0:
                f.flush()
                print("%d/%d %.0fs" % (i, len(todo), time.time() - t0), flush=True)
    print("DONE n=%d %.0fs" % (n, time.time() - t0), flush=True)


if __name__ == "__main__":
    main()
