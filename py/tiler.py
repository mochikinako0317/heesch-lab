"""Prove that a polyomino tiles the plane by finding a periodic tiling: an exact cover of the torus Z^2/L
by copies (any of the 8 symmetries) for a lattice L = <(a,0),(b,c)> (Hermite normal form, 0 <= b < a)
with area a*c = m*n. m = number of copies in the fundamental domain. Finding one is a proof; failing is not."""
import sys
from ortools.sat.python import cp_model
from poly import orientations


def lattices(area):
    for a in range(1, area + 1):
        if area % a:
            continue
        c = area // a
        for b in range(a):
            yield a, b, c


def red(x, y, a, b, c):
    q, yy = divmod(y, c)
    return ((x - q * b) % a) + a * yy


def lattice_tiles(shape):
    """m = 1: S tiles by translations of a lattice iff its cells are distinct mod L."""
    n = len(shape)
    for a, b, c in lattices(n):
        if len({red(x, y, a, b, c) for x, y in shape}) == n:
            return (a, b, c)
    return None


def torus_tiles(shape, m, time_limit=60.0):
    n = len(shape)
    ors = orientations(shape)
    for a, b, c in lattices(m * n):
        A = a * c
        md = cp_model.CpModel()
        cov = [[] for _ in range(A)]
        pl = []
        for oi, o in enumerate(ors):
            for t in range(A):
                tx, ty = t % a, t // a
                cs = {red(x + tx, y + ty, a, b, c) for x, y in o}
                if len(cs) < n:
                    continue
                key = frozenset(cs)
                v = md.NewBoolVar("")
                pl.append((oi, tx, ty, v))
                for z in cs:
                    cov[z].append(v)
        if any(not l for l in cov):
            continue
        for l in cov:
            md.AddExactlyOne(l)
        s = cp_model.CpSolver()
        s.parameters.num_workers = 1
        s.parameters.max_time_in_seconds = time_limit
        st = s.Solve(md)
        if st in (cp_model.OPTIMAL, cp_model.FEASIBLE):
            return {"lattice": (a, b, c), "m": m,
                    "tiles": [(oi, tx, ty) for oi, tx, ty, v in pl if s.BooleanValue(v)]}
    return None


def tiles(shape, mmax=4):
    L = lattice_tiles(shape)
    if L:
        return {"lattice": L, "m": 1}
    for m in range(2, mmax + 1):
        r = torus_tiles(shape, m)
        if r:
            return r
    return None


if __name__ == "__main__":
    from poly import dec
    print(tiles(dec(sys.argv[1]), int(sys.argv[2]) if len(sys.argv) > 2 else 4))
