"""Prereg 10 (T-0053) evaluation: level 2 vs level k-2 on Hc = 2 shapes at k = 3 -> results/core/eval_hc2.json"""
import json, os, collections
import numpy as np
from scipy.stats import spearmanr
D = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "results/core")
core = collections.defaultdict(dict)
for l in open(os.path.join(D, "core_hc2.jsonl")):
    r = json.loads(l); core[r["s"]][r["solver"]] = r
cnt = {}
for kind in ("n1", "n2"):
    cnt[kind] = {json.loads(l)["s"]: json.loads(l)["count"] for l in open(os.path.join(D, f"count_hc2_{kind}.jsonl"))
                 if json.loads(l).get("complete")}
ok = [s for s, d in core.items() if d.get("cadical", {}).get("verified") and d.get("kissat", {}).get("rc") == 20
      and s in cnt["n1"] and s in cnt["n2"]]
n1 = np.array([cnt["n1"][s] for s in ok], float); n2 = np.array([cnt["n2"][s] for s in ok], float)
cc = np.array([core[s]["cadical"]["core_clauses"] for s in ok], float); t = np.array([core[s]["kissat"]["solve_sec"] for s in ok])
r1, r2 = spearmanr(n1, cc)[0], spearmanr(n2, cc)[0]
rng = np.random.default_rng(0); bs = []
for _ in range(2000):
    i = rng.integers(0, len(ok), len(ok))
    bs.append(spearmanr(n1[i], cc[i])[0] - spearmanr(n2[i], cc[i])[0])
out = {"shapes": len(core), "used": len(ok),
       "answers": collections.Counter(f'{sol}:{d[sol]["rc"]}' for d in core.values() for sol in d),
       "rho_N1_core": r1, "rho_N2_core": r2, "diff": r1 - r2, "ci95": [float(np.percentile(bs, 2.5)), float(np.percentile(bs, 97.5))],
       "rho_N1_time": spearmanr(n1, t)[0], "rho_N2_time": spearmanr(n2, t)[0],
       "verdict": "k-2" if r1 - r2 >= 0.1 else ("level 2" if r1 - r2 <= -0.1 else "undecided"),
       "N1_range": [int(n1.min()), int(n1.max())], "N2_range": [int(n2.min()), int(n2.max())],
       "core_range": [int(cc.min()), int(cc.max())], "time_range": [float(t.min()), float(t.max())],
       "rho_clauses_time": spearmanr([core[s]["kissat"]["clauses"] for s in ok], t)[0],
       "rho_clauses_core": spearmanr([core[s]["kissat"]["clauses"] for s in ok], cc)[0]}
json.dump(out, open(os.path.join(D, "eval_hc2.json"), "w"), indent=1, default=float)
print(json.dumps(out, indent=1, default=float))
