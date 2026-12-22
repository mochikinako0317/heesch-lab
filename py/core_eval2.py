"""T-0053: exploratory 8a (shuffles), prereg 9 (amended, Ganak N = #(k-1)-coronas), exploratory 9a (N1, N2)
-> results/core/eval2.json"""
import itertools, json, math, os, collections
import numpy as np
from scipy.stats import spearmanr, binomtest
import statsmodels.api as sm
D = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "results/core")
rows = json.load(open(os.path.join(D, "eval.json")))["rows"]


def cnt(f):
    return {json.loads(l)["s"]: json.loads(l)["count"] for l in open(os.path.join(D, f)) if json.loads(l).get("complete")}


def dirn(L):
    a = [math.atan2(y, x) for x, y in L["pts"]]; c = sum(map(math.cos, a)); s = sum(map(math.sin, a))
    return math.atan2(s, c), math.hypot(c, s) / len(a)


def ad(a, b):
    d = abs(a - b) % (2 * math.pi); return math.degrees(min(d, 2 * math.pi - d))


out = {}
# 8a
g = collections.defaultdict(list)
for l in open(os.path.join(D, "core_shuf.jsonl")):
    r = json.loads(l); g[(r["s"], r["k"])].append(r)
diffs, cv, lm = [], [], []
for (s, k), rs in g.items():
    d = [dirn(r["levels"][str(k)]) for r in rs]
    diffs += [ad(a[0], b[0]) for a, b in itertools.combinations(d, 2) if a[1] >= 0.1 and b[1] >= 0.1]
    c = np.array([r["core_clauses"] for r in rs], float); cv.append(c.std() / c.mean()); lm.append(np.log(c.mean()))
diffs = np.array(diffs)
out["E8a"] = {"instances": len(g), "runs": sum(map(len, g.values())), "pairs": len(diffs),
              "rate_lt45": float(np.mean(diffs < 45)), "p_vs_025": binomtest(int((diffs < 45).sum()), len(diffs), 0.25, alternative="greater").pvalue,
              "median_diff_deg": float(np.median(diffs)), "core_cv_median": float(np.median(cv)), "between_sd_logcore": float(np.std(lm))}
# 9 / 9a
N = {"N1": cnt("count_n1.jsonl"), "N2": cnt("count_n2.jsonl"), "N3": cnt("count.jsonl")}
for name, C in N.items():
    b = [r for r in rows if r["s"] in C]
    x = np.array([C[r["s"]] for r in b], float)
    cc = np.array([r["cad_core"] for r in b]); t = np.array([r["kis_sec"] for r in b]); cl = np.array([r["clauses"] for r in b])
    m = sm.OLS(np.log(t), sm.add_constant(np.column_stack([np.log(cl), np.log(x)]))).fit()
    out[name] = {"n": len(b), "min": int(x.min()), "max": int(x.max()), "median": float(np.median(x)),
                 "rho_time": float(spearmanr(x, t)[0]), "rho_cadcore": float(spearmanr(x, cc)[0]),
                 "rho_time_clauses_same_set": float(spearmanr(cl, t)[0]),
                 "coef_logN_given_clauses": float(m.params[2]), "p_logN_given_clauses": float(m.pvalues[2]),
                 "elasticity_core": float(np.polyfit(np.log(x), np.log(cc), 1)[0]),
                 "by_n": {str(gp): float(spearmanr(x[[i for i, r in enumerate(b) if r["n"] in gp]],
                                                   cc[[i for i, r in enumerate(b) if r["n"] in gp]])[0]) for gp in ((9, 10), (13, 14))}}
both = [r for r in rows if r["s"] in N["N2"] and r["s"] in N["N3"]]
m = sm.OLS(np.log([r["cad_core"] for r in both]), sm.add_constant(np.column_stack(
    [np.log([N["N2"][r["s"]] for r in both]), np.log([N["N3"][r["s"]] for r in both])]))).fit()
out["core_on_N2_N3"] = {"coef_N2": float(m.params[1]), "p_N2": float(m.pvalues[1]), "coef_N3": float(m.params[2]), "p_N3": float(m.pvalues[2])}
json.dump(out, open(os.path.join(D, "eval2.json"), "w"), indent=1)
print(json.dumps(out, indent=1))
