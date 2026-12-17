"""Prereg 7 H9c (docs/PREREG.md, T-0052): g1 of polyhex non-tilers with Hc >= 3 (all) vs Hc = 2 (random 150 per n,
random.Random(7) on the sorted canonical list), n = 12 and 13. Same g1 as prereg 5 (carve.surround_gap, m <= 8, gap <= 2).
Hc >= 3 rows: results/census/hc3_hex_n<n>.jsonl (our classifier; tiles False, hc >= 3).
Hc = 2 population: heesch-sat "~ 2" records (Hh = 2) plus our classifier's hc = 2 rows (Hh 3, reported "!" by heesch-sat).
usage: HEESCH_GRID=hex prereg7_g1.py g1 n workers -> results/carve/prereg7_g1_hex_n<n>.jsonl (resumable)
       prereg7_g1.py eval                          -> results/carve/prereg7_g1_eval.json"""
import json
import os
import random
import sys
import time
from multiprocessing import Pool

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import carve
from poly import dec

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
NS = (12, 13)


def sample(n):
    from hsat_confirm import records
    rows = [json.loads(l) for l in open(os.path.join(ROOT, "results/census/hc3_hex_n%d.jsonl" % n))]
    hi = [r for r in rows if r["tiles"] is False and (r.get("hc") or 0) >= 3]
    two = {s for s, r in records(n).items() if r[0] == "~" and r[1] == "2"}
    two |= {r["s"] for r in rows if r["tiles"] is False and r.get("hc") == 2}
    two = random.Random(7).sample(sorted(two), 150)
    return [(r["s"], r["hc"]) for r in hi] + [(s, 2) for s in two]


def work(a):
    s, hc = a
    t = time.time()
    g1 = carve.surround_gap(dec(s), mmax=8, gmax=2.0, depth=1)
    return {"s": s, "hc": hc, "g1": g1.get("g1"), "g1_unknown": g1["unknown"], "sec": round(time.time() - t, 1)}


def run_g1(n, workers):
    out = os.path.join(ROOT, "results/carve/prereg7_g1_hex_n%d.jsonl" % n)
    done = {json.loads(l)["s"] for l in open(out)} if os.path.exists(out) else set()
    todo = [a for a in sample(n) if a[0] not in done]
    print("n=%d todo=%d" % (n, len(todo)), flush=True)
    with Pool(workers) as p, open(out, "a") as f:
        for o in p.imap_unordered(work, todo, chunksize=1):
            f.write(json.dumps(o) + "\n")
            f.flush()
    print("DONE g1 n=%d" % n, flush=True)


def evaluate():
    from scipy import stats
    inf = float("inf")
    rows = [json.loads(l) for n in NS for l in open(os.path.join(ROOT, "results/carve/prereg7_g1_hex_n%d.jsonl" % n))]
    val = lambda r: inf if r["g1"] is None else float(r["g1"])
    hi = [val(r) for r in rows if r["hc"] >= 3]
    two = [val(r) for r in rows if r["hc"] == 2]
    big = 1e9  # infinity ranks as the largest value
    mw = stats.mannwhitneyu([min(x, big) for x in hi], [min(x, big) for x in two], alternative="less")
    res = {"n_hi": len(hi), "n_two": len(two), "inf_hi": sum(x == inf for x in hi), "inf_two": sum(x == inf for x in two),
           "unknown": sum(bool(r["g1_unknown"]) for r in rows),
           "median_hi": sorted(hi)[len(hi) // 2], "median_two": sorted(two)[len(two) // 2],
           "mw_U": float(mw.statistic), "mw_p_less": float(mw.pvalue), "H9c": bool(mw.pvalue < 0.05)}
    out = os.path.join(ROOT, "results/carve/prereg7_g1_eval.json")
    json.dump(res, open(out, "w"), indent=1, default=str)
    print(json.dumps(res, indent=1, default=str))


if __name__ == "__main__":
    if sys.argv[1] == "g1":
        run_g1(int(sys.argv[2]), int(sys.argv[3]))
    else:
        evaluate()
