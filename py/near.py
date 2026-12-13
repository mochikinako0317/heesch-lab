"""Prereg 1: near-tiler hypothesis (H1) and peaks (H2). usage: python3 py/near.py 11 12"""
import json
import os
import sys
from collections import Counter

import numpy as np
from scipy import stats

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from poly import canon, holes, enc, dec, N4

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def connected(cells):
    s = set(cells)
    st = [cells[0]]
    seen = {cells[0]}
    while st:
        x, y = st.pop()
        for dx, dy in N4:
            p = (x + dx, y + dy)
            if p in s and p not in seen:
                seen.add(p)
                st.append(p)
    return len(seen) == len(s)


def moves(shape):
    """Free canonical holeless shapes reachable by moving one cell."""
    s = set(shape)
    me = canon(shape)
    out = set()
    for c in shape:
        rest = [x for x in shape if x != c]
        if not connected(rest):
            continue
        rs = set(rest)
        adds = {(x + dx, y + dy) for x, y in rest for dx, dy in N4} - rs
        for d in adds:
            if d == c:
                continue
            t = canon(rest + [d])
            if t != me and not holes(t):
                out.add(t)
    return out


def perimeter(shape):
    s = set(shape)
    return sum(1 for x, y in shape for dx, dy in N4 if (x + dx, y + dy) not in s)


def peaks(shape):
    s = set(shape)
    return sum(1 for x, y in shape if sum((x + dx, y + dy) in s for dx, dy in N4) == 1)


def logit(X, y, iters=50):
    """Logistic regression by Newton; returns beta, se, two-sided Wald p."""
    X = np.column_stack([np.ones(len(y)), X])
    b = np.zeros(X.shape[1])
    for _ in range(iters):
        p = 1 / (1 + np.exp(-X @ b))
        W = p * (1 - p)
        H = X.T @ (X * W[:, None])
        g = X.T @ (y - p)
        step = np.linalg.solve(H, g)
        b += step
        if np.abs(step).max() < 1e-10:
            break
    se = np.sqrt(np.diag(np.linalg.inv(H)))
    z = b / se
    return b, se, 2 * stats.norm.sf(np.abs(z))


def main(ns):
    rows = []
    for n in ns:
        cen = {}
        for l in open(os.path.join(ROOT, "results/census/omino_n%d.jsonl" % n)):
            r = json.loads(l)
            cen[r["s"]] = r
        for s, r in cen.items():
            if r["tiles"] is not False:
                continue
            sh = dec(s)
            nb = [enc(t) for t in moves(sh)]
            st = [cen[t]["tiles"] for t in nb]
            assert all(t in cen for t in nb)
            rows.append({"n": n, "s": s, "hc": r["hc"], "hh": r["hh"], "deg": len(nb),
                         "tau": sum(1 for v in st if v is True) / len(nb) if nb else 0.0,
                         "ntiler": sum(1 for v in st if v is True), "unk": sum(1 for v in st if v is None),
                         "perim": perimeter(sh), "peaks": peaks(sh)})
    out = {"ns": ns, "N": len(rows)}
    tau = {h: np.array([r["tau"] for r in rows if (r["hc"] >= 2 if h == 2 else r["hc"] == h)]) for h in (0, 1, 2)}
    out["tau_by_hc"] = {h: {"count": len(v), "mean": float(v.mean()), "median": float(np.median(v))} for h, v in tau.items()}
    out["main_MW_hc2_vs_hc1"] = float(stats.mannwhitneyu(tau[2], tau[1], alternative="greater").pvalue)
    t1 = np.concatenate([tau[1], tau[2]])
    out["sub_MW_hc1plus_vs_hc0"] = float(stats.mannwhitneyu(t1, tau[0], alternative="greater").pvalue)
    X = np.array([[r["tau"], r["perim"], r["n"]] for r in rows], float)
    y = np.array([1.0 if r["hc"] >= 1 else 0.0 for r in rows])
    b, se, p = logit(X, y)
    out["C1_logit"] = {"terms": ["const", "tau", "perim", "n"], "beta": b.tolist(), "se": se.tolist(), "p": p.tolist()}
    pk = {h: Counter(min(r["peaks"], 2) for r in rows if (r["hc"] >= 2 if h == 2 else r["hc"] == h)) for h in (0, 1, 2)}
    out["peaks_ge2_share"] = {h: c[2] / sum(c.values()) for h, c in pk.items()}
    out["H2_counterexamples"] = [r["s"] for r in rows if r["hc"] >= 2 and r["peaks"] < 2]
    out["unknown_neighbors"] = sum(r["unk"] for r in rows)
    os.makedirs(os.path.join(ROOT, "results/near"), exist_ok=True)
    json.dump(rows, open(os.path.join(ROOT, "results/near/rows_%s.json" % "_".join(map(str, ns))), "w"))
    print(json.dumps(out, indent=1))
    return out


if __name__ == "__main__":
    o = main([int(a) for a in sys.argv[1:]])
    json.dump(o, open(os.path.join(ROOT, "results/near/prereg1_%s.json" % "_".join(sys.argv[1:])), "w"), indent=1)
