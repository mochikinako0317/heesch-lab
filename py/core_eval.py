"""Prereg 8 (T-0053) evaluation: H11a (solver invariance of the core direction), H11b (hardness vs cross-solver core
size), H11c (core direction vs local blockage direction) + descriptive tables. -> results/core/eval.json"""
import json
import math
import os
import sys

import numpy as np
from scipy.stats import binomtest, spearmanr
import statsmodels.api as sm

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
D = os.path.join(ROOT, "results/core")


def direction(pts):
    if not pts:
        return None, 0.0
    a = np.array([math.atan2(y, x) for x, y in pts])
    c, s = np.cos(a).sum(), np.sin(a).sum()
    return math.atan2(s, c), math.hypot(c, s) / len(a)


def adiff(a, b):
    d = abs(a - b) % (2 * math.pi)
    return math.degrees(min(d, 2 * math.pi - d))


def main():
    core = {}
    for l in open(os.path.join(D, "core.jsonl")):
        r = json.loads(l)
        core[(r["n"], r["s"], r["k"], r["solver"])] = r
    block = {}
    for l in open(os.path.join(D, "block.jsonl")):
        r = json.loads(l)
        block[(r["n"], r["s"], r["k"])] = r
    keys = sorted({(n, s, k) for n, s, k, _ in core})
    rows = []
    for key in keys:
        K, Cd = core.get(key + ("kissat",)), core.get(key + ("cadical",))
        row = {"n": key[0], "s": key[1], "k": key[2]}
        for tag, r in (("kis", K), ("cad", Cd)):
            ok = r is not None and r.get("verified")
            row[tag + "_ok"] = bool(ok)
            if r is not None:
                row[tag + "_sec"] = r["solve_sec"]; row["clauses"] = r["clauses"]
            if ok:
                L = r["levels"][str(key[2])]
                row[tag + "_ang"], row[tag + "_R"] = direction(L["pts"])
                row[tag + "_core"] = r["core_clauses"]; row[tag + "_lemmas"] = r["core_lemmas"]
                row[tag + "_frac"] = {i: v["core"] / v["all"] for i, v in r["levels"].items()}
        b = block.get(key)
        if b and b.get("blocked_angle") is not None:
            row["blk_ang"], row["blk_R"] = b["blocked_angle"], b["blocked_R"]
        rows.append(row)
    out = {"n_instances": len(rows), "n_both_verified": sum(r["kis_ok"] and r["cad_ok"] for r in rows)}
    # H11a
    a = [r for r in rows if r["kis_ok"] and r["cad_ok"] and r["kis_R"] >= 0.1 and r["cad_R"] >= 0.1]
    hits = sum(adiff(r["kis_ang"], r["cad_ang"]) < 45 for r in a)
    out["H11a"] = {"n": len(a), "hits_lt45": hits, "rate": hits / len(a) if a else None,
                   "p": binomtest(hits, len(a), 0.25, alternative="greater").pvalue if a else None,
                   "median_diff_deg": float(np.median([adiff(r["kis_ang"], r["cad_ang"]) for r in a])) if a else None}
    # H11b
    b = [r for r in rows if r.get("kis_ok") and r.get("cad_ok")]
    if len(b) > 5:
        y = np.log([r["kis_sec"] for r in b])
        X = sm.add_constant(np.column_stack([np.log([r["clauses"] for r in b]), np.log([r["cad_core"] for r in b])]))
        m = sm.OLS(y, X).fit()
        out["H11b"] = {"n": len(b), "coef_log_clauses": float(m.params[1]), "p_clauses": float(m.pvalues[1]),
                       "coef_log_cadcore": float(m.params[2]), "p_cadcore": float(m.pvalues[2]), "r2": float(m.rsquared),
                       "spearman_time_clauses": float(spearmanr(y, [r["clauses"] for r in b])[0]),
                       "spearman_time_cadcore": float(spearmanr(y, [r["cad_core"] for r in b])[0])}
    # H11c
    c = [r for r in rows if r["kis_ok"] and "blk_ang" in r]
    hits = sum(adiff(r["kis_ang"], r["blk_ang"]) < 60 for r in c)
    out["H11c"] = {"n": len(c), "hits_lt60": hits, "rate": hits / len(c) if c else None,
                   "p": binomtest(hits, len(c), 1 / 3, alternative="greater").pvalue if c else None,
                   "median_diff_deg": float(np.median([adiff(r["kis_ang"], r["blk_ang"]) for r in c])) if c else None}
    # descriptive
    out["desc"] = {
        "kis_R_median": float(np.median([r["kis_R"] for r in rows if r["kis_ok"]])),
        "cad_R_median": float(np.median([r["cad_R"] for r in rows if r["cad_ok"]])),
        "core_clause_share_kis_median": float(np.median([r["kis_core"] / r["clauses"] for r in rows if r["kis_ok"]])),
        "frac_by_level_kis_median": {i: float(np.median([r["kis_frac"][i] for r in rows if r["kis_ok"] and i in r["kis_frac"]]))
                                     for i in ("1", "2", "3", "4", "5")
                                     if any(r["kis_ok"] and i in r["kis_frac"] for r in rows)},
        "lemmas_median": {"kissat": float(np.median([r["kis_lemmas"] for r in rows if r["kis_ok"]])),
                          "cadical": float(np.median([r["cad_lemmas"] for r in rows if r["cad_ok"]]))},
        "timeouts_or_unverified": {"kissat": sum(not r["kis_ok"] for r in rows), "cadical": sum(not r["cad_ok"] for r in rows)},
    }
    json.dump({"summary": out, "rows": rows}, open(os.path.join(D, "eval.json"), "w"), indent=1, default=float)
    print(json.dumps(out, indent=1, default=float))


if __name__ == "__main__":
    main()
