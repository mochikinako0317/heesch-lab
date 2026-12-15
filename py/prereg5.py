"""Prereg 5 (docs/PREREG.md, T-0050): polyhexes. usage (HEESCH_GRID=hex):
  prereg5.py g1 n workers   -> results/carve/prereg5_g1_hex_n<n>.jsonl  (g1 and plain packing gap g, resumable)
  prereg5.py eval           -> results/carve/prereg5_eval.json
H5' uses py/witness_k.py 1 n workers (results/carve/witk1_hex_n<n>.jsonl)."""
import json
import os
import random
import sys
import time
from fractions import Fraction
from multiprocessing import Pool

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import carve
import pack
from poly import dec
from summarize import load_census

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
NS = (8, 9, 10)


def sample(n):
    rows = [r for r in load_census(n) if r["tiles"] is False]
    assert all(r.get("hc") is not None for r in rows), "unresolved Hc at n=%d" % n
    hi = [r for r in rows if r["hc"] >= 2]
    one = sorted((r for r in rows if r["hc"] == 1), key=lambda r: r["s"])
    zero = sorted((r for r in rows if r["hc"] == 0), key=lambda r: r["s"])
    return hi + random.Random(n).sample(one, 100) + random.Random(n + 1000).sample(zero, 20)


def work(r):
    t = time.time()
    sh = dec(r["s"])
    g1 = carve.surround_gap(sh, mmax=8, gmax=2.0, depth=1)
    g = pack.gap(sh, mmax=4, gmax=Fraction(2))  # deviation: mmax 4 as in preregs 2-3 (see PREREG)
    return {"s": r["s"], "n": len(sh), "hc": r["hc"], "hh": r.get("hh"), "g1": g1.get("g1"), "g1_unknown": g1["unknown"],
            "g": g.get("g"), "g_unknown": g.get("unknown"), "sec": round(time.time() - t, 1)}


def run_g1(n, workers):
    out = os.path.join(ROOT, "results/carve/prereg5_g1_hex_n%d.jsonl" % n)
    done = {json.loads(l)["s"] for l in open(out)} if os.path.exists(out) else set()
    todo = [r for r in sample(n) if r["s"] not in done]
    print("n=%d todo=%d" % (n, len(todo)), flush=True)
    with Pool(workers) as p, open(out, "a") as f:
        for o in p.imap_unordered(work, todo, chunksize=1):
            f.write(json.dumps(o) + "\n")
            f.flush()
    print("DONE g1 n=%d" % n, flush=True)


def evaluate():
    import numpy as np
    from scipy import stats
    import statsmodels.api as sm
    inf = float("inf")
    rows = []
    for n in NS:
        p = os.path.join(ROOT, "results/carve/prereg5_g1_hex_n%d.jsonl" % n)
        rows += [json.loads(l) for l in open(p)]
    val = lambda x: inf if x is None else x
    res = {"counts": {}, "timeouts": {"g1": sum(r["g1_unknown"] for r in rows), "g": sum(bool(r["g_unknown"]) for r in rows)}}
    for h in (0, 1, 2, 3):
        v = [val(r["g1"]) for r in rows if r["hc"] == h]
        res["counts"]["hc%d" % h] = {"N": len(v), "finite": sum(x < inf for x in v), "median_g1": float(np.median(v)) if v else None}
    hi = [val(r["g1"]) for r in rows if r["hc"] >= 2]
    one = [val(r["g1"]) for r in rows if r["hc"] == 1]
    U = stats.mannwhitneyu(hi, one, alternative="less")
    res["H6a"] = {"p": U.pvalue, "auc": 1 - U.statistic / (len(hi) * len(one)),
                  "pass": bool(U.pvalue < 0.001 and 1 - U.statistic / (len(hi) * len(one)) >= 0.8)}
    three = [val(r["g1"]) for r in rows if r["hc"] == 3]
    two = [val(r["g1"]) for r in rows if r["hc"] == 2]
    U = stats.mannwhitneyu(three, two, alternative="less")
    res["H6b"] = {"p": U.pvalue, "auc": 1 - U.statistic / (len(three) * len(two)), "n3": len(three), "n2": len(two),
                  "pass": bool(U.pvalue < 0.05)}
    sub = [r for r in rows if r["hc"] >= 1]
    y = np.array([1.0 if r["hc"] >= 2 else 0.0 for r in sub])
    r1 = stats.rankdata([val(r["g1"]) for r in sub]) / len(sub)
    r0 = stats.rankdata([val(r["g"]) for r in sub]) / len(sub)
    fit = sm.Logit(y, sm.add_constant(np.column_stack([r1, r0]))).fit(disp=0)
    res["H6c"] = {"coef_g1": fit.params[1], "p_g1": fit.pvalues[1], "coef_g": fit.params[2], "p_g": fit.pvalues[2],
                  "pass": bool(fit.params[1] < 0 and fit.pvalues[1] < 0.01)}
    g_hi = [val(r["g"]) for r in rows if r["hc"] >= 2]
    g_one = [val(r["g"]) for r in rows if r["hc"] == 1]
    U = stats.mannwhitneyu(g_hi, g_one, alternative="less")
    res["g_auc"] = 1 - U.statistic / (len(g_hi) * len(g_one))
    res["per_n"] = {}
    for n in NS:
        a = [val(r["g1"]) for r in rows if r["n"] == n and r["hc"] >= 2]
        b = [val(r["g1"]) for r in rows if r["n"] == n and r["hc"] == 1]
        U = stats.mannwhitneyu(a, b, alternative="less")
        res["per_n"][n] = {"auc": 1 - U.statistic / (len(a) * len(b)), "p": U.pvalue}
    # H5'
    tab = [[0, 0], [0, 0]]
    diffs = []
    for n in (8, 9):
        for l in open(os.path.join(ROOT, "results/carve/witk1_hex_n%d.jsonl" % n)):
            o = json.loads(l)
            E = [x for x in o["rand"] if x["ext"] is True]
            N = [x for x in o["rand"] if x["ext"] is False]
            for grp, i in ((E, 0), (N, 1)):
                tab[i][0] += sum(x["g"] is not None for x in grp)
                tab[i][1] += sum(x["g"] is None for x in grp)
            if E and N:
                diffs.append(np.mean([x["g"] is not None for x in E]) - np.mean([x["g"] is not None for x in N]))
    OR, p = stats.fisher_exact(tab, alternative="greater")
    res["H5a"] = {"table [[E&P, E&notP], [notE&P, notE&notP]]": tab, "OR": OR, "p": p, "pass": bool(p < 0.01)}
    if len(diffs) >= 6:
        w = stats.wilcoxon(diffs, alternative="greater")
        res["H5b"] = {"shapes": len(diffs), "mean_diff": float(np.mean(diffs)), "p": w.pvalue, "pass": bool(w.pvalue < 0.05)}
    else:
        res["H5b"] = {"shapes": len(diffs), "verdict": "undecidable (< 6 shapes)"}
    json.dump(res, open(os.path.join(ROOT, "results/carve/prereg5_eval.json"), "w"), indent=1, default=float)
    print(json.dumps(res, indent=1, default=float))


if __name__ == "__main__":
    if sys.argv[1] == "g1":
        run_g1(int(sys.argv[2]), int(sys.argv[3]))
    elif sys.argv[1] == "eval":
        evaluate()
