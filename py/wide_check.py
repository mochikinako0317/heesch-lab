"""Boundary check (exploratory): Hc = 1 shapes with g1 = inf in prereg 5 (m <= 8, gap <= 2): does a wider window
(m <= 12, gap <= 3) find a surrounded tile? 12 shapes, Random(5). -> results/carve/wide_hc1_hex.jsonl"""
import json, os, random, sys, time
from multiprocessing import Pool
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import carve
from poly import dec
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def work(r):
    t = time.time()
    g = carve.surround_gap(dec(r["s"]), mmax=12, gmax=3.0)
    return {"s": r["s"], "n": r["n"], "hc": r["hc"], **g, "sec": round(time.time() - t)}


if __name__ == "__main__":
    import poly
    if poly.GRID == "hex":
        rows = [json.loads(l) for n in (8, 9, 10) for l in open(os.path.join(ROOT, "results/carve/prereg5_g1_hex_n%d.jsonl" % n))]
    else:  # squares: prereg 3 sample (n = 11, 12)
        rows = [dict(json.loads(l), n=n) for n in (11, 12) for l in open(os.path.join(ROOT, "results/carve/g1_n%d_prereg3.jsonl" % n))]
    pool = sorted((r for r in rows if r["hc"] == 1 and r["g1"] is None), key=lambda r: r["s"])
    pick = random.Random(5).sample(pool, 12)
    with Pool(4) as p, open(os.path.join(ROOT, "results/carve/wide_hc1_%s.jsonl" % poly.GRID), "w") as f:
        for o in p.imap_unordered(work, pick):
            f.write(json.dumps(o) + "\n"); f.flush()
    print("DONE")
