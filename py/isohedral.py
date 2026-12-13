"""Does a polyomino tile isohedrally? Enumerate all exact covers of tori Z^2/L with m copies, m in {1,2,4,8}
(an isohedral tiling by a polyomino has a translation lattice whose fundamental domain holds m tiles, m dividing
the order of a square-lattice point group: 1, 2, 4 or 8), unfold each, and test whether its symmetry group is
transitive on tiles (symmetries = the 8 square-grid isometries composed with integer translations, tested on a window).
usage: python3 py/isohedral.py "<shape>"
"""
import sys
from ortools.sat.python import cp_model
from poly import orientations, dec, SYMS
from tiler import lattices, red


class Collect(cp_model.CpSolverSolutionCallback):
    def __init__(self, pl, cap):
        super().__init__()
        self.pl, self.cap, self.sols = pl, cap, []

    def on_solution_callback(self):
        self.sols.append([(oi, tx, ty) for oi, tx, ty, v in self.pl if self.Value(v)])
        if len(self.sols) >= self.cap:
            self.StopSearch()


def all_tilings(shape, m, cap=20000):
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
        s.parameters.enumerate_all_solutions = True
        cb = Collect(pl, cap)
        s.Solve(md, cb)
        for sol in cb.sols:
            yield (a, b, c), sol, len(cb.sols) >= cap


def unfold(ors, lat, sol, R):
    a, b, c = lat
    tiles = set()
    for oi, tx, ty in sol:
        for i in range(-R, R + 1):
            for j in range(-R, R + 1):
                dx, dy = tx + i * a + j * b, ty + j * c
                tiles.add(frozenset((x + dx, y + dy) for x, y in ors[oi]))
    return tiles


def in_lattice(x, y, lat):
    a, b, c = lat
    return y % c == 0 and (x - (y // c) * b) % a == 0


def isohedral_tiling(ors, lat, sol):
    """Rigorous for this periodic tiling: g = (A, t) is a symmetry if A L = L and g maps each of the m
    fundamental tiles onto a tile (tiles compared modulo L). Isohedral iff such g send tile 0 to every tile."""
    a, b, c = lat
    key = lambda cells: frozenset(red(x, y, a, b, c) for x, y in cells)
    tiles = [[(x + tx, y + ty) for x, y in ors[oi]] for oi, tx, ty in sol]
    tkeys = {key(T) for T in tiles}
    T0 = tiles[0]
    for Tj in tiles:
        found = False
        for f in SYMS:
            if not (in_lattice(*f(a, 0), lat) and in_lattice(*f(b, c), lat)):
                continue
            img = [f(x, y) for x, y in T0]
            # translation t with img + t == Tj modulo L: try aligning the min cell of img to each cell of Tj
            m0 = min(img)
            for q in Tj:
                dx, dy = q[0] - m0[0], q[1] - m0[1]
                if key([(x + dx, y + dy) for x, y in img]) != key(Tj):
                    continue
                if all(key([(f(x, y)[0] + dx, f(x, y)[1] + dy) for x, y in T]) in tkeys for T in tiles):
                    found = True
                    break
            if found:
                break
        if not found:
            return False
    return True


def is_isohedral(shape):
    ors = orientations(shape)
    stats = {}
    for m in (1, 2, 4, 8):
        k = 0
        for lat, sol, capped in all_tilings(shape, m):
            k += 1
            if isohedral_tiling(ors, lat, sol):
                return True, {"m": m, "lattice": lat, "tiles": sol, "checked": stats}
        stats[m] = k
    return False, stats


if __name__ == "__main__":
    print(is_isohedral(dec(sys.argv[1])))
