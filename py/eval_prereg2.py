"""Evaluate preregistration 2 (H3a/H3b/H3c) on results/pack/gap_n{11,12}_prereg2.jsonl.
tau and perimeter come from results/near/rows_11_12.json (py/near.py 11 12).
g = None (no packing with gap <= GMAX found) is censored at GMAX + 0.25; rank tests are unaffected by the exact value.
g with "unknown" (a timeout somewhere below the found gap) is an upper bound; a sensitivity run drops those rows."""
import json
import os
import sys

import numpy as np
from scipy import stats

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from near import logit
from pack import GMAX

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def load(ns, tag="prereg2"):
    near = {(r["n"], r["s"]): r for r in json.load(open(os.path.join(ROOT, "results/near/rows_11_12.json")))}
    out = []
    for n in ns:
        for l in open(os.path.join(ROOT, "results/pack/gap_n%d_%s.jsonl" % (n, tag))):
            r = json.loads(l)
            nr = near[(n, r["s"])]
            out.append({"n": n, "s": r["s"], "hc": nr["hc"], "g": GMAX + 0.25 if r["g"] is None else r["g"],
                        "censored": r["g"] is None, "unknown": bool(r.get("unknown")),
                        "tau": nr["tau"], "perim": nr["perim"]})
    return out


def evaluate(rows):
    g = {h: np.array([r["g"] for r in rows if (r["hc"] >= 2 if h == 2 else r["hc"] == h)]) for h in (0, 1, 2)}
    o = {"N": len(rows), "censored": sum(r["censored"] for r in rows), "unknown": sum(r["unknown"] for r in rows)}
    o["g_by_hc"] = {h: {"count": len(v), "mean": float(v.mean()), "median": float(np.median(v))} for h, v in g.items()}
    g1 = np.concatenate([g[1], g[2]])
    o["H3a_MW_p"] = float(stats.mannwhitneyu(g1, g[0], alternative="less").pvalue)
    o["H3a_median_hc1plus_vs_hc0"] = [float(np.median(g1)), float(np.median(g[0]))]
    o["H3c_MW_p"] = float(stats.mannwhitneyu(g[2], g[1], alternative="less").pvalue)
    X = np.array([[r["g"], r["perim"], r["tau"], r["n"]] for r in rows], float)
    y = np.array([1.0 if r["hc"] >= 1 else 0.0 for r in rows])
    terms = ["const", "g", "perim", "tau", "n"]
    if len({r["n"] for r in rows}) == 1:  # per-n runs: n is constant
        X, terms = X[:, :3], terms[:4]
    b, se, p = logit(X, y)
    o["H3b_logit"] = {"terms": terms, "beta": b.tolist(), "se": se.tolist(), "p": p.tolist()}
    o["verdict"] = {"H3a": o["H3a_MW_p"] < 0.01 and o["H3a_median_hc1plus_vs_hc0"][0] <= o["H3a_median_hc1plus_vs_hc0"][1],
                    "H3b": b[1] < 0 and p[1] < 0.01, "H3c": o["H3c_MW_p"] < 0.01}
    return o


if __name__ == "__main__":
    rows = load([11, 12])
    res = {"main": evaluate(rows), "sensitivity_drop_unknown": evaluate([r for r in rows if not r["unknown"]])}
    res["per_n"] = {n: evaluate([r for r in rows if r["n"] == n]) for n in (11, 12)}
    json.dump(res, open(os.path.join(ROOT, "results/pack/prereg2_eval.json"), "w"), indent=1, default=lambda x: x.item())
    print(json.dumps(res, indent=1, default=lambda x: x.item()))
