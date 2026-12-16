"""Resolve the n = 11 polyhex census leftovers (HEESCH_GRID=hex): timeouts -> CNF + python-sat CaDiCaL (no time
limit, pairwise hole clauses, run under an outer `timeout`); inconclusive -> periodic tiling search with m = 9..12.
Appends to results/census/resolved_hex_n11.jsonl."""
import json
import os
import sys
import time
from multiprocessing import Pool

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import cnf
import tiler
from poly import dec

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
B = "pysat:cadical195"


def run(r):
    sh = dec(r["s"])
    t = time.time()
    if r.get("status") == "inconclusive":
        for m in range(9, 13):
            got = tiler.torus_tiles(sh, m, time_limit=600.0)
            if got:
                return {"s": r["s"], "tiles": True, "m": m, "lattice": got.get("lattice"),
                        "method": "torus tiling m=%d (resolve_hex.py)" % m, "sec": round(time.time() - t, 1)}
        return {"s": r["s"], "tiles": None, "status": "inconclusive_m12", "sec": round(time.time() - t, 1)}
    hfree = r.get("hfree")
    if hfree is None:
        k = r.get("hfree_lb", 0) + 1
        while True:
            st, _, _ = cnf.CnfCorona(sh).solve_cnf(k, B, "free")
            if not st:
                hfree = k - 1
                break
            k += 1
    hc, wit = 0, None
    for k in range(1, hfree + 1):
        st, w, _ = cnf.CnfCorona(sh).solve_cnf(k, B, "hc", pair_holes=True)
        if not st:
            break
        hc, wit = k, w
    hh = hc
    if hc + 1 <= hfree:
        st, _, _ = cnf.CnfCorona(sh).solve_cnf(hc + 1, B, "hh", pair_holes=True)
        if st:
            hh = hc + 1
    o = {"s": r["s"], "tiles": False, "hfree": hfree, "hc": hc, "hh": hh, "status": "finite",
         "method": "CNF + CaDiCaL 1.9.5, pairwise hole clauses, no time limit (resolve_hex.py)", "sec": round(time.time() - t, 1)}
    if wit:
        o["wit"] = [[list(T), i] for T, i in wit]
    return o


if __name__ == "__main__":
    R = {}
    for l in open(os.path.join(ROOT, "results/census/hex_n11.jsonl")):
        r = json.loads(l)
        R[r["s"]] = r
    todo = [r for r in R.values() if r["tiles"] is None or (r["tiles"] is False and r.get("hc") is None)]
    print("todo", len(todo), flush=True)
    with Pool(int(sys.argv[1])) as p, open(os.path.join(ROOT, "results/census/resolved_hex_n11.jsonl"), "a") as f:
        for o in p.imap_unordered(run, todo, chunksize=1):
            f.write(json.dumps(o) + "\n")
            f.flush()
            print(o.get("tiles"), o.get("hc"), o.get("hh"), o.get("m"), o.get("status"), o["sec"], flush=True)
    print("DONE", flush=True)
