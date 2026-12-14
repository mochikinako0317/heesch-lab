"""Preregistration 4 on n = 13: 'g1' runs the H4 replication sample, 'h5' the corona-level test, 'eval' evaluates both.
usage: prereg4.py g1 workers | prereg4.py h5 workers | prereg4.py eval"""
import json
import os
import random
import sys
from multiprocessing import Pool

import numpy as np
from scipy import stats

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from summarize import load_census

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
G1 = os.path.join(ROOT, "results/carve/g1_n13_prereg4.jsonl")
H5 = os.path.join(ROOT, "results/carve/witness_n13_prereg4.jsonl")


def sample():
    nt = sorted([r for r in load_census(13) if r["tiles"] is False], key=lambda r: r["s"])
    # deviation (recorded in PREREG.md before sampling): 2 proven non-tilers with hfree = 1 keep an unresolved Hc (0 or 1);
    # they cannot be Hc >= 2 and are left out of the Hc = 0 / Hc = 1 sampling frame.
    unres = [r["s"] for r in nt if r.get("hc") is None]
    assert len(unres) == 2 and all(r["hfree"] == 1 for r in nt if r.get("hc") is None), unres
    nt = [r for r in nt if r.get("hc") is not None]
    rng = random.Random(13)
    pick = [r for r in nt if r["hc"] >= 2]
    pick += rng.sample([r for r in nt if r["hc"] == 1], 150)
    pick += rng.sample([r for r in nt if r["hc"] == 0], 20)
    return pick


def run(func, rows, path, workers):
    done = {json.loads(l)["s"] for l in open(path)} if os.path.exists(path) else set()
    todo = [r for r in rows if r["s"] not in done]
    print("todo", len(todo), flush=True)
    with Pool(workers) as p, open(path, "a") as f:
        for o in p.imap_unordered(func, todo, chunksize=1):
            f.write(json.dumps(o) + "\n")
            f.flush()
    print("DONE", flush=True)


def evaluate():
    g = [json.loads(l) for l in open(G1)]
    o = {"control_hc0_finite": [r["s"] for r in g if r["hc"] == 0 and r["g1"] is not None],
         "unknown": sum(r["unknown"] for r in g)}
    a = np.array([np.inf if r["g1"] is None else r["g1"] for r in g if r["hc"] >= 2])
    b = np.array([np.inf if r["g1"] is None else r["g1"] for r in g if r["hc"] == 1])
    mw = stats.mannwhitneyu(a, b, alternative="less")
    o["H4"] = {"hc2": len(a), "hc1": len(b), "finite_share": [float(np.isfinite(a).mean()), float(np.isfinite(b).mean())],
               "median": [float(np.median(a)), float(np.median(b))], "MW_p": float(mw.pvalue),
               "AUC": 1 - float(mw.statistic) / (len(a) * len(b))}
    o["H4"]["pass"] = o["H4"]["MW_p"] < 0.01 and o["H4"]["median"][0] <= o["H4"]["median"][1]
    w = [json.loads(l) for l in open(H5)]
    t = {"EP": 0, "EN": 0, "NP": 0, "NN": 0, "timeout": 0}
    diffs = []
    for r in w:
        ep, np_ = [], []
        for e, gg in zip(r["ext_rand"], r["g_rand"]):
            if e is None:
                t["timeout"] += 1
                continue
            t[("E" if e else "N") + ("P" if gg is not None else "N")] += 1
            (ep if e else np_).append(gg is not None)
        if ep and np_:
            diffs.append(float(np.mean(ep) - np.mean(np_)))
    fe = stats.fisher_exact([[t["EP"], t["EN"]], [t["NP"], t["NN"]]], alternative="greater")
    o["H5"] = {"table": t, "fisher_OR": float(fe.statistic), "H5a_p": float(fe.pvalue), "shapes_with_both": len(diffs),
               "mean_diff": float(np.mean(diffs)) if diffs else None}
    o["H5"]["H5b_p"] = float(stats.wilcoxon(diffs, alternative="greater").pvalue) if len(diffs) >= 6 else None
    o["H5"]["H5a_pass"] = fe.pvalue < 0.01 and t["EP"] * t["NN"] > t["EN"] * t["NP"]
    o["H5"]["H5b_pass"] = None if o["H5"]["H5b_p"] is None else o["H5"]["H5b_p"] < 0.05
    o["H5"]["witness_P_share"] = float(np.mean([r["g_wit"] is not None for r in w]))
    o["H5"]["random_P_share"] = float(np.mean([gg is not None for r in w for gg in r["g_rand"]]))
    o["H5"]["unknown"] = sum(r["unk_wit"] for r in w) + sum(r["unk_rand"] for r in w)
    json.dump(o, open(os.path.join(ROOT, "results/carve/prereg4_eval.json"), "w"), indent=1)
    print(json.dumps(o, indent=1))


if __name__ == "__main__":
    if sys.argv[1] == "g1":
        import surround_run
        run(surround_run.work, sample(), G1, int(sys.argv[2]))
    elif sys.argv[1] == "h5":
        import witness_periodic
        run(witness_periodic.work, [r for r in load_census(13) if r["tiles"] is False and (r.get("hc") or 0) >= 2], H5,
            int(sys.argv[2]))
    else:
        evaluate()
