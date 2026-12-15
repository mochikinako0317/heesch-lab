"""Exploratory 'why' test: do Hc >= 2 witnesses repeat local neighbourhoods (cf. the local theorem of Delone/Dolbilin:
a point set is a regular system iff its local neighbourhoods repeat), and does repetition go with small g1?

In a hole-free k-corona with k >= 2 every level-1 tile is completely surrounded inside the patch. For the centre and
each level-1 tile we take its neighbourhood = the tiles of the patch meeting its halo, moved into the tile's own frame
(every symmetry that maps the tile onto the reference shape, take the lexicographically least image). types = number of
distinct neighbourhoods among centre + level-1 tiles; rep = 1 - (types - 1) / (#level-1 tiles); same_as_centre =
share of level-1 tiles whose neighbourhood equals the centre's.
usage: HEESCH_GRID=hex local_rep.py  -> results/carve/local_rep_hex.jsonl + printed summary"""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import poly
from poly import dec, orientations, SYMS, norm, halo
from summarize import load_census

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def frames(shape, cells):
    """Maps f, t such that f(cells) + t == shape (as sets)."""
    ref = set(shape)
    out = []
    for f in SYMS:
        im = [f(x, y) for x, y in cells]
        mx, my = min(c[0] for c in im), min(c[1] for c in im)
        if set((x - mx, y - my) for x, y in im) == ref:  # shape is normalized (min 0,0)
            out.append((f, -mx, -my))
    return out


def nbhd_type(shape, tile_cells, patch_tiles):
    hz = set(halo(tile_cells))
    nb = [cs for cs in patch_tiles if cs is not tile_cells and hz & set(cs)]
    best = None
    for f, tx, ty in frames(shape, tile_cells):
        img = tuple(sorted(tuple(sorted((f(x, y)[0] + tx, f(x, y)[1] + ty) for x, y in cs)) for cs in nb))
        if best is None or img < best:
            best = img
    return best


def analyse(r):
    sh = dec(r["s"])
    ors = orientations(sh)
    tiles = {0: [list(sh)]}
    for T, lv in r["wit"]:
        o, dx, dy = T
        tiles.setdefault(lv, []).append([(x + dx, y + dy) for x, y in ors[o]])
    patch = [cs for lv in sorted(tiles) for cs in tiles[lv]]
    cen = nbhd_type(sh, tiles[0][0], patch)
    l1 = [nbhd_type(sh, cs, patch) for cs in tiles[1]]
    types = len(set([cen] + l1))
    return {"s": r["s"], "hc": r["hc"], "hh": r.get("hh"), "l1": len(l1), "types": types,
            "rep": 1 - (types - 1) / len(l1), "same_as_centre": sum(t == cen for t in l1) / len(l1)}


def rand_rep(r, k=10):
    """rep / types averaged over up to k random hole-free 2-patches (witness_k.sample_patches, seed 1), all solved at
    depth 2 for every shape, so Hc >= 3 shapes are not favoured by a deeper solve."""
    import witness_k
    sh = dec(r["s"])
    pats = witness_k.sample_patches(sh, 2, k, 1)
    res = []
    for pt in pats:
        rr = dict(r, wit=[[list(T), lv] for T, lv in pt])
        a = analyse(rr)
        res.append((a["rep"], a["types"], a["l1"], a["same_as_centre"]))
    return {"s": r["s"], "hc": r["hc"], "hh": r.get("hh"), "k": len(res),
            "rep": [x[0] for x in res], "types": [x[1] for x in res], "l1": [x[2] for x in res],
            "same": [x[3] for x in res]}


def run_rand(ns, workers, tag):
    from multiprocessing import Pool
    rows = [r for n in ns for r in load_census(n) if r["tiles"] is False and (r.get("hc") or 0) >= 2]
    outp = os.path.join(ROOT, "results/carve/local_rep_rand_%s_%s.jsonl" % (poly.GRID, tag))
    done = {json.loads(l)["s"] for l in open(outp)} if os.path.exists(outp) else set()
    todo = [r for r in rows if r["s"] not in done]
    print("todo", len(todo), flush=True)
    with Pool(workers) as p, open(outp, "a") as f:
        for o in p.imap_unordered(rand_rep, todo, chunksize=1):
            f.write(json.dumps(o) + "\n")
            f.flush()
    print("DONE rand", tag, flush=True)


if __name__ == "__main__" and len(sys.argv) > 1 and sys.argv[1] == "rand":
    run_rand([int(x) for x in sys.argv[3].split(",")], int(sys.argv[2]), sys.argv[4])
    sys.exit(0)

if __name__ == "__main__":
    import numpy as np
    from scipy import stats
    g1 = {}
    for n in (8, 9, 10):
        for l in open(os.path.join(ROOT, "results/carve/prereg5_g1_hex_n%d.jsonl" % n)):
            o = json.loads(l)
            g1[o["s"]] = o["g1"]
    out = []
    for n in (8, 9, 10):
        for r in load_census(n):
            if r["tiles"] is False and (r.get("hc") or 0) >= 2 and r.get("wit"):
                o = analyse(r)
                o["n"], o["g1"] = n, g1.get(r["s"])
                out.append(o)
    with open(os.path.join(ROOT, "results/carve/local_rep_%s.jsonl" % poly.GRID), "w") as f:
        for o in out:
            f.write(json.dumps(o) + "\n")
    inf = float("inf")
    v = lambda x: inf if x is None else x
    for key in ("rep", "same_as_centre", "types", "l1"):
        a = [o[key] for o in out if o["hc"] >= 3]
        b = [o[key] for o in out if o["hc"] == 2]
        U = stats.mannwhitneyu(a, b)
        rho = stats.spearmanr([o[key] for o in out], [v(o["g1"]) for o in out])
        print("%-15s Hc3 mean %.3f  Hc2 mean %.3f  MW p %.3g | Spearman with g1 rho %.3f p %.3g" %
              (key, np.mean(a), np.mean(b), U.pvalue, rho.correlation, rho.pvalue))
    # partial: rep vs g1 controlling for l1 (rank regression)
    import statsmodels.api as sm
    y = stats.rankdata([v(o["g1"]) for o in out])
    X = sm.add_constant(np.column_stack([stats.rankdata([o["rep"] for o in out]), stats.rankdata([o["l1"] for o in out])]))
    fit = sm.OLS(y, X).fit()
    print("rank(g1) ~ rank(rep) + rank(l1): coef rep %.3f p %.3g, coef l1 %.3f p %.3g" %
          (fit.params[1], fit.pvalues[1], fit.params[2], fit.pvalues[2]))
