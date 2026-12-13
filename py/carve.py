"""Packing-carved Heesch number Hp: the largest k such that some periodic packing P of the shape (m <= MMAX copies per
period, gap h/m <= GTHR empty cells per copy) contains, around one of its tiles, a valid hole-free k-corona made only
of tiles of P. Computed exactly by the Heesch solver with candidate placements restricted to the lifted packing.
Hp <= Hc always (a carved patch is a witness). Hp = Hc means "the best patch is a piece of a near-tiling".
usage: carve.py n per seed workers tag   (same sampling as pack_run.py)"""
import json
import math
import os
import random
import sys
import time
from multiprocessing import Pool

from ortools.sat.python import cp_model

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import heesch
from poly import dec, orientations
from tiler import lattices, red

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MMAX = int(os.environ.get("CARVE_MMAX", "4"))
GTHR = float(os.environ.get("CARVE_GTHR", "1.0"))
CAP = int(os.environ.get("CARVE_CAP", "40"))


class _Collect(cp_model.CpSolverSolutionCallback):
    def __init__(self, vs, cap):
        super().__init__()
        self.vs, self.cap, self.sols = vs, cap, []

    def on_solution_callback(self):
        self.sols.append([T for v, T in self.vs if self.Value(v)])
        if len(self.sols) >= self.cap:
            self.StopSearch()


def packings(ors, n, m, a, b, c, cap=CAP, time_limit=20.0):
    """Up to cap packings of m copies on the torus Z^2 / <(a,0),(b,c)>, cell 0 covered (kills most translates).
    Each packing: list of (orientation, tx, ty) with 0 <= tx < a, 0 <= ty < c."""
    A = a * c
    md = cp_model.CpModel()
    cov = [[] for _ in range(A)]
    vs, seen = [], set()
    for oi, o in enumerate(ors):
        for t in range(A):
            tx, ty = t % a, t // a
            cs = frozenset(red(x + tx, y + ty, a, b, c) for x, y in o)
            if len(cs) < n or cs in seen:
                continue
            seen.add(cs)
            v = md.NewBoolVar("")
            vs.append((v, (oi, tx, ty)))
            for z in cs:
                cov[z].append(v)
    for l in cov:
        if len(l) > 1:
            md.AddAtMostOne(l)
    md.Add(sum(v for v, _ in vs) == m)
    md.Add(sum(cov[0]) == 1)
    s = cp_model.CpSolver()
    s.parameters.num_workers = 1
    s.parameters.enumerate_all_solutions = True
    s.parameters.max_time_in_seconds = time_limit
    cb = _Collect(vs, cap)
    s.Solve(md, cb)
    return cb.sols


def lift(ors, sol, a, b, c, centre, B):
    """Lattice copies of the packing tiles with every cell within B of the centre tile's first cell."""
    oi0, tx0, ty0 = sol[centre]
    x0, y0 = ors[oi0][0][0] + tx0, ors[oi0][0][1] + ty0
    out = set()
    for oi, tx, ty in sol:
        for j in range((y0 - B - ty) // c - 1, (y0 + B - ty) // c + 2):
            dy = ty + j * c
            base = tx + j * b
            for i in range((x0 - B - base) // a - 1, (x0 + B - base) // a + 2):
                dx = base + i * a
                cs = frozenset((x + dx, y + dy) for x, y in ors[oi])
                if all(abs(x - x0) <= B and abs(y - y0) <= B for x, y in cs):
                    out.add(cs)
    shape = sorted((x + tx0, y + ty0) for x, y in ors[oi0])
    return shape, out


def restricted_level(shape, allowed, kmax, time_limit=60.0):
    """Largest k <= kmax with a strict-Hc k-corona using only placements in `allowed`."""
    C = heesch.Corona(shape)
    cache = {}

    def cand(i):
        if i not in cache:
            cache[i] = [T for T in heesch.Corona.candidates(C, i) if frozenset(C.cells(T)) in allowed]
        return cache[i]
    C.candidates = cand
    best = 0
    for k in range(1, kmax + 1):
        st, _ = C.solve(k, time_limit=time_limit, mode="hc")
        if st is not True:
            return best, (st is None)
        best = k
    return best, False


def carve(shape, hc):
    """Hp over all packings with m <= MMAX, gap <= GTHR; stops early once Hp reaches hc (cannot exceed it)."""
    n = len(shape)
    ors = orientations(shape)
    B = (hc + 2) * (n + 1)
    best, info, timeouts, npack = 0, None, 0, 0
    combos = sorted({(h / m, m, h) for m in range(1, MMAX + 1) for h in range(1, int(GTHR * m) + 1)})
    gmin = None
    for g, m, h in combos:
        for a, b, c in lattices(m * n + h):
            for sol in packings(ors, n, m, a, b, c):
                npack += 1
                if gmin is None:
                    gmin = g
                for centre in range(m):
                    sh, allowed = lift(ors, sol, a, b, c, centre, B)
                    k, to = restricted_level(sh, allowed, hc)
                    timeouts += to
                    if k > best:
                        best, info = k, {"g": g, "m": m, "h": h, "lattice": (a, b, c), "centre": centre}
                    if best >= hc:
                        return {"hp": best, "at": info, "gmin_seen": gmin, "npack": npack, "timeouts": timeouts}
    return {"hp": best, "at": info, "gmin_seen": gmin, "npack": npack, "timeouts": timeouts}


def work(r):
    t = time.time()
    out = carve(dec(r["s"]), r["hc"])
    out.update({"s": r["s"], "hc": r["hc"], "sec": round(time.time() - t, 2)})
    return out


if __name__ == "__main__":
    n, per, seed, workers, tag = int(sys.argv[1]), int(sys.argv[2]), int(sys.argv[3]), int(sys.argv[4]), sys.argv[5]
    from summarize import load_census
    rows = sorted((r for r in load_census(n) if r["tiles"] is False and r.get("hc") is not None), key=lambda r: r["s"])
    pick = [r for r in rows if r["hc"] >= 2]
    for h in (1,):
        grp = [r for r in rows if r["hc"] == h]
        pick += random.Random(seed).sample(grp, min(per, len(grp)))
    os.makedirs(os.path.join(ROOT, "results/carve"), exist_ok=True)
    path = os.path.join(ROOT, "results/carve/carve_n%d_%s.jsonl" % (n, tag))
    done = set()
    if os.path.exists(path):
        done = {json.loads(l)["s"] for l in open(path)}
    todo = [r for r in pick if r["s"] not in done]
    print("todo", len(todo), flush=True)
    with Pool(workers) as p, open(path, "a") as f:
        for i, o in enumerate(p.imap_unordered(work, todo, chunksize=1)):
            f.write(json.dumps(o) + "\n")
            f.flush()
            if i % 20 == 0:
                print(i, o, flush=True)
    print("DONE", n)


def surround_packings(ors, n, m, a, b, c, cap=5, time_limit=20.0, depth=1):
    """Packings of m copies on the torus in which the tile at (orientation 0, 0, 0) is present and every halo cell of
    it is covered. Hole-freeness of the 1-corona is checked afterwards with restricted_level."""
    from poly import halo
    A = a * c
    md = cp_model.CpModel()
    cov = [[] for _ in range(A)]
    vs, seen, v0 = [], set(), None
    for oi, o in enumerate(ors):
        for t in range(A):
            tx, ty = t % a, t // a
            cs = frozenset(red(x + tx, y + ty, a, b, c) for x, y in o)
            if len(cs) < n or cs in seen:
                continue
            seen.add(cs)
            v = md.NewBoolVar("")
            vs.append((v, (oi, tx, ty)))
            if oi == 0 and t == 0:
                v0 = v
            for z in cs:
                cov[z].append(v)
    if v0 is None:
        return []
    hz = {red(x, y, a, b, c) for x, y in halo(ors[0])}
    if hz & {red(x, y, a, b, c) for x, y in ors[0]}:
        return []
    for l in cov:
        if len(l) > 1:
            md.AddAtMostOne(l)
    md.Add(sum(v for v, _ in vs) == m)
    md.Add(v0 == 1)
    for z in hz:
        md.AddBoolOr(cov[z])
    if depth >= 2:  # every tile meeting the centre's halo must have its own halo covered too
        for v, (oi, tx, ty) in vs:
            cs = {red(x + tx, y + ty, a, b, c) for x, y in ors[oi]}
            if v is v0 or not (cs & hz):
                continue
            for z in {red(x + tx, y + ty, a, b, c) for x, y in halo(ors[oi])}:
                md.AddBoolOr(cov[z] + [v.Not()])
    s = cp_model.CpSolver()
    s.parameters.num_workers = 1
    s.parameters.enumerate_all_solutions = True
    s.parameters.max_time_in_seconds = time_limit
    cb = _Collect(vs, cap)
    st = s.Solve(md, cb)
    return cb.sols if cb.sols else (None if st == cp_model.UNKNOWN else [])


def surround_gap(shape, mmax=8, gmax=2.0, depth=1):
    """g1 = least h/m (m <= mmax) of a periodic packing containing a tile with a valid hole-free 1-corona made of
    packing tiles. Returns g1 (None if not found up to gmax) and whether any lattice below it timed out."""
    n = len(shape)
    ors = orientations(shape)
    unknown = False
    for g, m, h in sorted({(h / m, m, h) for m in range(1, mmax + 1) for h in range(1, int(gmax * m) + 1)}):
        for a, b, c in lattices(m * n + h):
            sols = surround_packings(ors, n, m, a, b, c, depth=depth)
            if sols is None:
                unknown = True
                continue
            cidx = None
            for sol in sols:
                cidx = sol.index((0, 0, 0))
                sh, allowed = lift(ors, sol, a, b, c, cidx, (depth + 2) * (n + 1))
                if restricted_level(sh, allowed, depth)[0] >= depth:
                    return {"g1": g, "m": m, "h": h, "lattice": (a, b, c), "unknown": unknown}
    return {"g1": None, "unknown": unknown}
