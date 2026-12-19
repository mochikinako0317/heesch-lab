"""Prereg 7 H9a / H9b (docs/PREREG.md, T-0052) on results/carve/corona2_rep_hex_prereg7_n{12,13,14}.jsonl.
H9a: shapes with both E3 and not-E3 patches; per-shape mean rep (E3 - notE3) > 0, one-sided Wilcoxon signed-rank
     p < 0.05; undecidable with < 6 such shapes; refuted if the median difference <= 0.
H9b: conditional logit within shape, E3 ~ rep + tiles (2-patch size) + l1 (1st corona size), each standardized
     over the pooled patches; rep coefficient > 0 with p < 0.05 (two-sided p from statsmodels, sign checked).
usage: prereg7_eval.py -> results/carve/prereg7_eval.json"""
import json
import os

import numpy as np
from scipy import stats

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
NS = (12, 13, 14)


def main():
    rows = [json.loads(l) for n in NS for l in open(os.path.join(ROOT, "results/carve/corona2_rep_hex_prereg7_n%d.jsonl" % n))]
    res = {"shapes": len(rows), "patches": sum(len(r["patches"]) for r in rows),
           "E3": sum(p["ext"] for r in rows for p in r["patches"])}
    diffs, both = [], []
    for r in rows:
        e = [p["rep"] for p in r["patches"] if p["ext"]]
        ne = [p["rep"] for p in r["patches"] if not p["ext"]]
        if e and ne:
            diffs.append(float(np.mean(e) - np.mean(ne)))
            both.append({"s": r["s"], "n": r["n"], "hc": r["hc"], "E3": len(e), "notE3": len(ne),
                         "rep_E3": float(np.mean(e)), "rep_notE3": float(np.mean(ne))})
    h = {"shapes_both": len(diffs), "diffs": diffs, "positive": sum(d > 0 for d in diffs),
         "median_diff": float(np.median(diffs)) if diffs else None, "detail": both}
    if len(diffs) < 6:
        h["verdict"] = "undecidable (fewer than 6 shapes with both)"
    else:
        h["wilcoxon_p_greater"] = float(stats.wilcoxon(diffs, alternative="greater").pvalue)
        h["verdict"] = ("refuted" if h["median_diff"] <= 0 else
                        "supported" if h["wilcoxon_p_greater"] < 0.05 else "not supported")
    res["H9a"] = h

    from statsmodels.discrete.conditional_models import ConditionalLogit
    y, X, g = [], [], []
    for i, r in enumerate(rows):
        ext = [p["ext"] for p in r["patches"]]
        if any(ext) and not all(ext):  # only informative strata
            for p in r["patches"]:
                y.append(int(p["ext"]))
                X.append([p["rep"], p["tiles"], p["l1"]])
                g.append(i)
    X = np.array(X, float)
    sd = X.std(axis=0)
    X = (X - X.mean(axis=0)) / np.where(sd > 0, sd, 1)
    hb = {"patches": len(y), "strata": len(set(g)), "terms": ["rep", "tiles", "l1"]}
    try:
        f = ConditionalLogit(np.array(y), X, groups=np.array(g)).fit(disp=0)
        hb.update({"beta": f.params.tolist(), "se": f.bse.tolist(), "p": f.pvalues.tolist(),
                   "zero_sd": [bool(s == 0) for s in sd]})
        hb["verdict"] = "supported" if f.params[0] > 0 and f.pvalues[0] < 0.05 else "not supported"
    except Exception as ex:  # e.g. separation
        hb["error"] = repr(ex)
        hb["verdict"] = "not estimable"
    res["H9b"] = hb
    json.dump(res, open(os.path.join(ROOT, "results/carve/prereg7_eval.json"), "w"), indent=1)
    print(json.dumps({k: (v if k != "H9a" else {kk: vv for kk, vv in v.items() if kk != "detail"}) for k, v in res.items()},
                     indent=1))


if __name__ == "__main__":
    main()
