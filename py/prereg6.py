"""Prereg 6 (+ addenda) on polyhexes n = 11. usage (HEESCH_GRID=hex):
  prereg6.py run workers   -> g1 (results/carve/prereg6_g1_hex_n11.jsonl), random 2-patch repetition
                              (local_rep_rand_hex_p6.jsonl) and corona-level repetition (corona2_rep_hex_p6.jsonl)
  prereg6.py eval          -> results/carve/prereg6_eval.json"""
import json
import os
import random
import sys
from multiprocessing import Pool

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import corona2_rep
import local_rep
import prereg5
from summarize import load_census

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
N = 11


def sample():
    rows = [r for r in load_census(N) if r["tiles"] is False]
    unres = [r for r in rows if r.get("hc") is None]
    hi = [r for r in rows if (r.get("hc") or 0) >= 3]
    two = sorted((r for r in rows if r.get("hc") == 2), key=lambda r: r["s"])
    one = sorted((r for r in rows if r.get("hc") == 1), key=lambda r: r["s"])
    two_s = random.Random(N).sample(two, 150)
    hh3 = [r for r in two if r.get("hh") == 3]
    one_s = random.Random(1011).sample(one, 100)
    return {"hi": hi, "two": two_s, "hh3": hh3, "one": one_s, "unresolved": len(unres)}


def run(workers):
    S = sample()
    print({k: (len(v) if isinstance(v, list) else v) for k, v in S.items()}, flush=True)
    seen, g1rows = set(), []
    for k in ("hi", "two", "hh3", "one"):
        for r in S[k]:
            if r["s"] not in seen:
                seen.add(r["s"])
                g1rows.append(r)
    jobs = [("g1", "prereg6_g1_hex_n11.jsonl", prereg5.work, g1rows),
            ("rep", "local_rep_rand_hex_p6.jsonl", local_rep.rand_rep, S["hi"] + S["two"]),
            ("c2", "corona2_rep_hex_p6.jsonl", corona2_rep.work, S["hi"])]
    for name, fn, fun, rows in jobs:
        outp = os.path.join(ROOT, "results/carve", fn)
        done = {json.loads(l)["s"] for l in open(outp)} if os.path.exists(outp) else set()
        todo = [r for r in rows if r["s"] not in done]
        print(name, "todo", len(todo), flush=True)
        with Pool(workers) as p, open(outp, "a") as f:
            for o in p.imap_unordered(fun, todo, chunksize=1):
                f.write(json.dumps(o) + "\n")
                f.flush()
        print("DONE", name, flush=True)


def evaluate():
    import numpy as np
    from scipy import stats
    inf = float("inf")
    v = lambda x: inf if x is None else x
    S = sample()
    G = {json.loads(l)["s"]: json.loads(l) for l in open(os.path.join(ROOT, "results/carve/prereg6_g1_hex_n11.jsonl"))}
    res = {"sizes": {k: (len(x) if isinstance(x, list) else x) for k, x in S.items()},
           "timeouts_g1": sum(o["g1_unknown"] for o in G.values())}
    hi = [v(G[r["s"]]["g1"]) for r in S["hi"]]
    two = [v(G[r["s"]]["g1"]) for r in S["two"]]
    one = [v(G[r["s"]]["g1"]) for r in S["one"]]
    U = stats.mannwhitneyu(hi, two, alternative="less")
    res["H6b'"] = {"p": U.pvalue, "auc": 1 - U.statistic / (len(hi) * len(two)), "median_hi": float(np.median(hi)),
                   "median_two": float(np.median(two)), "pass": bool(U.pvalue < 0.05)}
    a = [v(G[r["s"]]["g1"]) for r in S["hh3"]]
    b = [v(G[r["s"]]["g1"]) for r in S["two"] if r.get("hh") == 2]
    U = stats.mannwhitneyu(a, b, alternative="less")
    res["H6e"] = {"p": U.pvalue, "auc": 1 - U.statistic / (len(a) * len(b)), "n_hh3": len(a), "n_hh2": len(b),
                  "pass": bool(U.pvalue < 0.05)}
    U = stats.mannwhitneyu(hi + two, one, alternative="less")
    auc = 1 - U.statistic / ((len(hi) + len(two)) * len(one))
    res["H6a'"] = {"auc": auc, "p": U.pvalue, "pass": bool(auc >= 0.8)}
    hc4 = [r for r in S["hi"] if r["hc"] == 4]
    if hc4:
        g4 = v(G[hc4[0]["s"]]["g1"])
        g3 = sorted(v(G[r["s"]]["g1"]) for r in S["hi"] if r["hc"] == 3)
        res["hc4_note"] = {"g1": g4, "rank_among_hc3": int(sum(x < g4 for x in g3)), "n_hc3": len(g3)}
    R = {json.loads(l)["s"]: json.loads(l) for l in open(os.path.join(ROOT, "results/carve/local_rep_rand_hex_p6.jsonl"))}
    m = lambda s: float(np.mean(R[s]["rep"])) if R[s]["rep"] else None
    a = [m(r["s"]) for r in S["hi"] if m(r["s"]) is not None]
    b = [m(r["s"]) for r in S["two"] if m(r["s"]) is not None]
    U = stats.mannwhitneyu(a, b, alternative="greater")
    res["H7a"] = {"p": U.pvalue, "mean_hi": float(np.mean(a)), "mean_two": float(np.mean(b)), "pass": bool(U.pvalue < 0.05)}
    xs = [(m(r["s"]), v(G[r["s"]]["g1"])) for r in S["two"] if m(r["s"]) is not None]
    rho = stats.spearmanr([x for x, _ in xs], [y for _, y in xs])
    p1 = rho.pvalue / 2 if rho.correlation < 0 else 1 - rho.pvalue / 2
    res["H7b"] = {"rho": rho.correlation, "p_one_sided": p1, "pass": bool(p1 < 0.05)}
    C = [json.loads(l) for l in open(os.path.join(ROOT, "results/carve/corona2_rep_hex_p6.jsonl"))]
    diffs, E, NE = [], [], []
    for o in C:
        e = [p["rep"] for p in o["patches"] if p["ext"] is True]
        ne = [p["rep"] for p in o["patches"] if p["ext"] is False]
        E += e
        NE += ne
        if e and ne:
            diffs.append(float(np.mean(e) - np.mean(ne)))
    if len(diffs) >= 6:
        w = stats.wilcoxon(diffs, alternative="greater")
        res["H7c"] = {"shapes": len(diffs), "mean_diff": float(np.mean(diffs)), "p": w.pvalue, "pass": bool(w.pvalue < 0.05)}
    else:
        res["H7c"] = {"shapes": len(diffs), "mean_diff": float(np.mean(diffs)) if diffs else None,
                      "verdict": "undecidable (< 6 shapes with both E3 and not E3)"}
    res["H7c_pooled_note"] = {"E3": len(E), "notE3": len(NE), "mean_rep_E3": float(np.mean(E)) if E else None,
                              "mean_rep_notE3": float(np.mean(NE)) if NE else None,
                              "p_MW_greater": stats.mannwhitneyu(E, NE, alternative="greater").pvalue if E and NE else None}
    json.dump(res, open(os.path.join(ROOT, "results/carve/prereg6_eval.json"), "w"), indent=1, default=float)
    print(json.dumps(res, indent=1, default=float))


if __name__ == "__main__":
    if sys.argv[1] == "run":
        run(int(sys.argv[2]))
    else:
        evaluate()
