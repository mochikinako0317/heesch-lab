"""Evaluate preregistration 3 (H4a/H4b) from results/carve/g1_n{11,12}_prereg3.jsonl, the prereg-2 g files and
results/near/rows_11_12.json."""
import json
import os
import sys

import numpy as np
from scipy import stats

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from near import logit
from pack import GMAX

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def load():
    near = {(r["n"], r["s"]): r for r in json.load(open(os.path.join(ROOT, "results/near/rows_11_12.json")))}
    rows = []
    for n in (11, 12):
        g = {}
        for l in open(os.path.join(ROOT, "results/pack/gap_n%d_prereg2.jsonl" % n)):
            r = json.loads(l)
            g[r["s"]] = GMAX + 0.25 if r["g"] is None else r["g"]
        for l in open(os.path.join(ROOT, "results/carve/g1_n%d_prereg3.jsonl" % n)):
            r = json.loads(l)
            rows.append({"n": n, "s": r["s"], "hc": r["hc"], "g1": np.inf if r["g1"] is None else r["g1"],
                         "unknown": r["unknown"], "g": g[r["s"]], "tau": near[(n, r["s"])]["tau"]})
    return rows


def evaluate(rows):
    o = {"control_hc0_finite": [r["s"] for r in rows if r["hc"] == 0 and np.isfinite(r["g1"])]}
    a = np.array([r["g1"] for r in rows if r["hc"] >= 2])
    b = np.array([r["g1"] for r in rows if r["hc"] == 1])
    o["counts"] = {"hc2": len(a), "hc1": len(b)}
    o["finite_share"] = {"hc2": float(np.isfinite(a).mean()), "hc1": float(np.isfinite(b).mean())}
    o["median"] = {"hc2": float(np.median(a)), "hc1": float(np.median(b))}
    mw = stats.mannwhitneyu(a, b, alternative="less")
    o["H4a_MW_p"] = float(mw.pvalue)
    o["AUC_g1"] = 1 - float(mw.statistic) / (len(a) * len(b))
    pos = [r for r in rows if r["hc"] >= 1]
    gg = np.array([r["g"] for r in pos])
    ga = np.array([r["g"] for r in pos if r["hc"] >= 2])
    gb = np.array([r["g"] for r in pos if r["hc"] == 1])
    o["AUC_g"] = 1 - float(stats.mannwhitneyu(ga, gb).statistic) / (len(ga) * len(gb))
    rk = stats.rankdata([r["g1"] for r in pos])
    X = np.column_stack([rk / len(pos), gg, [r["tau"] for r in pos], [r["n"] for r in pos]])
    y = np.array([1.0 if r["hc"] >= 2 else 0.0 for r in pos])
    beta, se, p = logit(X, y)
    o["H4b_logit"] = {"terms": ["const", "rank_g1/N", "g", "tau", "n"], "beta": beta.tolist(), "se": se.tolist(),
                      "p": p.tolist()}
    o["verdict"] = {"H4a": o["H4a_MW_p"] < 0.01 and o["median"]["hc2"] <= o["median"]["hc1"],
                    "H4b": beta[1] < 0 and p[1] < 0.01}
    return o


if __name__ == "__main__":
    rows = load()
    res = {"main": evaluate(rows), "drop_unknown": evaluate([r for r in rows if not r["unknown"]])}
    json.dump(res, open(os.path.join(ROOT, "results/carve/prereg3_eval.json"), "w"), indent=1, default=lambda x: x.item())
    print(json.dumps(res, indent=1, default=lambda x: x.item()))
