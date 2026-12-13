"""Packing gap g(S): fewest empty cells per copy in a periodic packing of S with m <= MMAX copies per period.
A periodic packing = m non-overlapping copies on a torus Z^2/L of area m*n + h; g = min h/m over feasible (m, h).
g = 0 iff S tiles with <= MMAX copies. Upper bound on the true infimum (larger periods are not searched).
usage: python3 py/pack.py "<shape>"   (or import gap)"""
import sys
from fractions import Fraction
from ortools.sat.python import cp_model
from poly import orientations, dec
from tiler import lattices, red

MMAX = 4
GMAX = Fraction(4)


def fits(ors, n, m, a, b, c, time_limit=20.0):
    A = a * c
    md = cp_model.CpModel()
    cov = [[] for _ in range(A)]
    vs = []
    seen = set()
    for oi, o in enumerate(ors):
        for t in range(A):
            tx, ty = t % a, t // a
            cs = frozenset(red(x + tx, y + ty, a, b, c) for x, y in o)
            if len(cs) < n or cs in seen:
                continue
            seen.add(cs)
            v = md.NewBoolVar("")
            vs.append(v)
            for z in cs:
                cov[z].append(v)
    for l in cov:
        if len(l) > 1:
            md.AddAtMostOne(l)
    md.Add(sum(vs) >= m)
    s = cp_model.CpSolver()
    s.parameters.num_workers = 1
    s.parameters.max_time_in_seconds = time_limit
    st = s.Solve(md)
    if st in (cp_model.OPTIMAL, cp_model.FEASIBLE):
        return True
    if st == cp_model.INFEASIBLE:
        return False
    return None


def gap(shape, mmax=MMAX, gmax=GMAX):
    n = len(shape)
    ors = orientations(shape)
    cands = sorted({(Fraction(h, m), m, h) for m in range(1, mmax + 1) for h in range(1, int(gmax * m) + 1)})
    unknown = False
    for g, m, h in cands:
        for a, b, c in lattices(m * n + h):
            r = fits(ors, n, m, a, b, c)
            if r:
                return {"g": float(g), "g_frac": "%d/%d" % (g.numerator, g.denominator), "m": m, "h": h,
                        "lattice": (a, b, c), "unknown": unknown}
            if r is None:
                unknown = True
    return {"g": None, "unknown": unknown}


if __name__ == "__main__":
    print(gap(dec(sys.argv[1])))
