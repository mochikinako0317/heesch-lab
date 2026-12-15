"""g_k for one grid/size: least gap of a periodic packing in which some tile has a valid hole-free k-corona made of
packing tiles (carve.surround_gap with depth = k). usage: HEESCH_GRID=hex gk_run.py n depth workers [mmax] [gmax]
Reads results/census/<grid>_n<n>.jsonl (+resolved), runs every non-tiler with hc >= 1, writes
results/carve/g<depth>_<grid>_n<n>.jsonl (resumable)."""
import json
import os
import sys
import time
from multiprocessing import Pool

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import carve
import poly
from poly import dec
from summarize import load_census

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DEPTH, MMAX, GMAX = 1, 8, 2.0


def work(r):
    t = time.time()
    g = carve.surround_gap(dec(r["s"]), mmax=MMAX, gmax=GMAX, depth=DEPTH)
    return {"s": r["s"], "hc": r.get("hc"), "hh": r.get("hh"), "hfree": r.get("hfree"), "depth": DEPTH, "mmax": MMAX,
            "gmax": GMAX, **g, "sec": round(time.time() - t, 2)}


if __name__ == "__main__":
    n, DEPTH, workers = int(sys.argv[1]), int(sys.argv[2]), int(sys.argv[3])
    if len(sys.argv) > 4:
        MMAX = int(sys.argv[4])
    if len(sys.argv) > 5:
        GMAX = float(sys.argv[5])
    rows = [r for r in load_census(n) if r["tiles"] is False and (r.get("hc") or 0) >= 1]
    out = os.path.join(ROOT, "results/carve/g%d_%s_n%d.jsonl" % (DEPTH, poly.GRID, n))
    os.makedirs(os.path.dirname(out), exist_ok=True)
    done = {json.loads(l)["s"] for l in open(out)} if os.path.exists(out) else set()
    todo = [r for r in rows if r["s"] not in done]
    print("n=%d depth=%d todo=%d" % (n, DEPTH, len(todo)), flush=True)
    with Pool(workers) as p, open(out, "a") as f:
        for r in p.imap_unordered(work, todo, chunksize=1):
            f.write(json.dumps(r) + "\n")
            f.flush()
    print("DONE", flush=True)
