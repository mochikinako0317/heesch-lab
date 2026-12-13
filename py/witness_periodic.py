"""Exploratory mechanism test: is the first corona INSIDE a Hc >= 2 witness periodic-compatible?
gw(C) = least gap h/m (m <= 8, h/m <= 2) of a periodic packing that contains the centre and exactly the tiles of the
1-corona C at their positions. Compared, for the same shape, against random valid hole-free 1-coronas (sampled from the
corona_count enumeration). If the second corona selects periodic-compatible first coronas, the witness's C should be
finite / low far more often than random ones. For each random corona we also test whether it extends to a 2-corona
(ext_rand), so periodic-compatibility can be compared between extendable and non-extendable coronas of the same shape.  -> results/carve/witness_periodic.jsonl"""
import json
import os
import random
import sys
import time
from multiprocessing import Pool

from ortools.sat.python import cp_model

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import corona_count
import heesch
from poly import dec, orientations, holes
from summarize import load_census
from tiler import lattices, red

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def fixed_fits(ors, n, m, a, b, c, fixed, time_limit=20.0):
    A = a * c
    md = cp_model.CpModel()
    cov = [[] for _ in range(A)]
    byset = {}
    for oi, o in enumerate(ors):
        for t in range(A):
            tx, ty = t % a, t // a
            cs = frozenset(red(x + tx, y + ty, a, b, c) for x, y in o)
            if len(cs) < n or cs in byset:
                continue
            v = md.NewBoolVar("")
            byset[cs] = v
            for z in cs:
                cov[z].append(v)
    for (oi, dx, dy) in fixed:
        cs = frozenset(red(x + dx, y + dy, a, b, c) for x, y in ors[oi])
        if cs not in byset:
            return False
        md.Add(byset[cs] == 1)
    for l in cov:
        if len(l) > 1:
            md.AddAtMostOne(l)
    md.Add(sum(byset.values()) == m)
    s = cp_model.CpSolver()
    s.parameters.num_workers = 1
    s.parameters.max_time_in_seconds = time_limit
    st = s.Solve(md)
    if st in (cp_model.OPTIMAL, cp_model.FEASIBLE):
        return True
    return False if st == cp_model.INFEASIBLE else None


def gw(shape, corona, mmax=8, gmax=2.0):
    n = len(shape)
    ors = orientations(shape)
    fixed = [(0, 0, 0)] + [tuple(T) for T in corona]
    unknown = False
    for g, m, h in sorted({(h / m, m, h) for m in range(1, mmax + 1) for h in range(1, int(gmax * m) + 1)}):
        for a, b, c in lattices(m * n + h):
            r = fixed_fits(ors, n, m, a, b, c, fixed)
            if r:
                return g, unknown
            if r is None:
                unknown = True
    return None, unknown


def sample_coronas(shape, k, seed):
    """Up to k random valid hole-free 1-coronas (from up to 2000 enumerated ones), in Corona placement coordinates."""
    C = heesch.Corona(shape)
    got = []

    class CB(corona_count.CB):
        def on_solution_callback(self):
            patch = set(self.C.S)
            used = [T for v, T in self.vs if self.Value(v)]
            for T in used:
                patch.update(self.C.cells(T))
            if not holes(patch):
                got.append(used)
            if len(got) >= 2000:
                self.StopSearch()
    corona_count.CB, orig = CB, corona_count.CB
    try:
        corona_count.count(shape)
    finally:
        corona_count.CB = orig
    rnd = random.Random(seed)
    return rnd.sample(got, min(k, len(got)))


def extends(shape, corona, time_limit=120.0):
    """Does a valid hole-free 2-corona exist whose level-1 tiles are drawn from `corona` (strict Hc mode)?"""
    C = heesch.Corona(shape)
    allowed = {tuple(T) for T in corona}
    cache = {}

    def cand(i):
        if i not in cache:
            base = heesch.Corona.candidates(C, i)
            cache[i] = [T for T in base if T in allowed] if i == 1 else base
        return cache[i]
    C.candidates = cand
    st, _ = C.solve(2, time_limit=time_limit, mode="hc")
    return st


def work(r):
    t = time.time()
    sh = dec(r["s"])
    assert tuple(sorted(sh)) == tuple(sorted(orientations(sh)[0]))
    wit1 = [T for T, lv in r["wit"] if lv == 1]
    gwit, uw = gw(sh, wit1)
    cs = sample_coronas(sh, 20, 1)
    rand = [gw(sh, C) for C in cs]
    ext = [extends(sh, C) for C in cs]
    return {"s": r["s"], "n": len(sh), "hc": r["hc"], "g_wit": gwit, "unk_wit": uw,
            "g_rand": [g for g, _ in rand], "unk_rand": sum(u for _, u in rand), "ext_rand": ext,
            "sec": round(time.time() - t, 1)}


if __name__ == "__main__":
    rows = [r for n in (11, 12) for r in load_census(n) if r["tiles"] is False and r["hc"] >= 2]
    with Pool(int(sys.argv[1])) as p, open(os.path.join(ROOT, "results/carve/witness_periodic.jsonl"), "w") as f:
        for o in p.imap_unordered(work, rows):
            f.write(json.dumps(o) + "\n")
            f.flush()
    print("DONE", len(rows))
