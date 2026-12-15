"""Heesch numbers of unmarked polyominoes with CP-SAT, following the encoding of Kaplan 2022 (arXiv:2105.09438).

k-corona problem: copies T of S (any of the 8 symmetries, any translation) are assigned levels 1..k.
- no two used copies (or S) overlap;
- every halo cell (8-neighbourhood) of S and of every copy at level < k is covered by a copy at level <= its level + 1;
- a copy at level i >= 2 is adjacent to some copy at level i-1, and to none at level <= i-2;
- Hc: the patch of levels <= j has no holes for every j <= k; Hh: holes allowed in the outermost patch only.
Holes are excluded lazily: solve, flood-fill, add a clause, repeat.

Tiling is proved separately (tiler.py, periodic tilings on a torus); this module never decides "tiles".
"""
import sys
import time
from ortools.sat.python import cp_model
from poly import orientations, halo, holes, N4, GRID


SMALL = [((0, 0),), ((0, 0), (1, 0)), ((0, 0), (0, 1)), ((0, 0), (1, 0), (2, 0)), ((0, 0), (0, 1), (0, 2)),
         ((0, 0), (1, 0), (0, 1)), ((0, 0), (1, 0), (1, 1)), ((0, 0), (0, 1), (1, 1)), ((1, 0), (0, 1), (1, 1))]
if GRID == "hex":  # the patterns above are square-grid shapes; on hexagons use all fixed polyhexes of <= 4 cells
    def _fixed_hex(k):
        from poly import enumerate_free, SYMS, norm
        out = set()
        for _, shapes in enumerate_free(k, keep_holes=True):
            for sh in shapes:
                for f in SYMS:
                    out.add(norm([f(x, y) for x, y in sh]))
        return sorted(out, key=len)
    SMALL = _fixed_hex(4)


class Corona:
    def __init__(self, shape):
        self.shape = tuple(shape)
        self.ors = []
        for o in orientations(shape):
            self.ors.append((o, halo(o)))
        self.S = set(self.shape)
        self.H0 = halo(self.shape)
        self.H0set = set(self.H0)
        self.cand = {}

    def cells(self, T):
        o, dx, dy = T
        return [(x + dx, y + dy) for x, y in self.ors[o][0]]

    def halo_of(self, T):
        o, dx, dy = T
        return [(x + dx, y + dy) for x, y in self.ors[o][1]]

    def candidates(self, i):
        if i in self.cand:
            return self.cand[i]
        src = self.H0 if i == 1 else sorted({h for T in self.candidates(i - 1) for h in self.halo_of(T)})
        out = set()
        for oi, (o, _) in enumerate(self.ors):
            for hx, hy in src:
                for cx, cy in o:
                    T = (oi, hx - cx, hy - cy)
                    if T in out:
                        continue
                    cs = self.cells(T)
                    if any(c in self.S for c in cs):
                        continue
                    if i >= 2 and any(c in self.H0set for c in cs):
                        continue
                    out.add(T)
        self.cand[i] = sorted(out)
        return self.cand[i]

    def solve(self, k, holes_outer=False, time_limit=600.0, inner_holes=False, mode=None):
        """Return (status, witness). status: True (k-corona exists), False (no), None (timeout).
        witness: list of (T, level).
        mode: 'hc' (every patch j <= k a disk), 'hh' (outermost patch may have holes), 'free' (no hole rule:
        any tiling layered by graph distance satisfies it, so UNSAT proves the shape does not tile)."""
        if mode is None:
            mode = "hh" if holes_outer else "hc"
        holes_outer = mode == "hh"
        m = cp_model.CpModel()
        X = {}
        cover = {}  # (cell, level) -> [lits]
        for i in range(1, k + 1):
            for T in self.candidates(i):
                v = m.NewBoolVar("")
                X[(T, i)] = v
                for c in self.cells(T):
                    cover.setdefault((c, i), []).append(v)
        bycell = {}
        for (c, i), ls in cover.items():
            bycell.setdefault(c, []).extend(ls)
        for c, ls in bycell.items():
            if len(ls) > 1:
                m.AddAtMostOne(ls)
        E = {}

        def e(c, i):
            if (c, i) not in cover:
                return None
            if (c, i) not in E:
                ls = cover[(c, i)]
                if len(ls) == 1:
                    E[(c, i)] = ls[0]
                else:
                    v = m.NewBoolVar("")
                    m.Add(sum(ls) == v)
                    E[(c, i)] = v
            return E[(c, i)]
        U = {}

        def u(c, j):  # covered at some level <= j
            key = (c, j)
            if key not in U:
                ls = [e(c, l) for l in range(1, j + 1)]
                ls = [x for x in ls if x is not None]
                if not ls:
                    U[key] = None
                elif len(ls) == 1:
                    U[key] = ls[0]
                else:
                    v = m.NewBoolVar("")
                    m.Add(sum(ls) == v)
                    U[key] = v
            return U[key]
        for h in self.H0:
            ls = cover.get((h, 1), [])
            if not ls:
                return False, None
            m.AddBoolOr(ls)
        for (T, i), x in X.items():
            hal = self.halo_of(T)
            if i < k:
                for h in hal:
                    if h in self.S:
                        continue
                    ls = [e(h, l) for l in (i - 1, i, i + 1) if l >= 1]
                    m.AddBoolOr([x.Not()] + [y for y in ls if y is not None])
            if i >= 2:
                ls = [e(h, i - 1) for h in hal]
                m.AddBoolOr([x.Not()] + [y for y in ls if y is not None])
            if i >= 3:
                for h in hal:
                    y = u(h, i - 2)
                    if y is not None:
                        m.AddBoolOr([x.Not(), y.Not()])
        # eager: no hole of 1..3 cells in the patch of levels <= j (lazy cuts below catch larger ones)
        jmax = k if not holes_outer else k - 1
        jlist = [] if mode == "free" else [j for j in range(1, jmax + 1) if not inner_holes or j == k]
        for j in jlist:
            region = {c for (c, l) in cover if l <= j}
            region |= {(x + dx, y + dy) for x, y in region for dx, dy in N4}
            region -= self.S
            for c in region:
                for pat in SMALL:
                    hole = [(c[0] + px, c[1] + py) for px, py in pat]
                    if any(h in self.S for h in hole):
                        continue
                    hs = set(hole)
                    bnd = {(x + dx, y + dy) for x, y in hole for dx, dy in N4} - hs
                    lits = []
                    ok = True
                    for b in bnd:
                        if b in self.S:
                            continue
                        y = u(b, j)
                        if y is None:
                            ok = False
                            break
                        lits.append(y.Not())
                    if not ok:
                        continue
                    for h in hole:
                        y = u(h, j)
                        if y is not None:
                            lits.append(y)
                    m.AddBoolOr(lits)
        if getattr(self, "minimize_level", None):  # optional: fewest tiles at that level (exploratory corona-size use)
            m.Minimize(sum(x for (T, i), x in X.items() if i == self.minimize_level))
        s = cp_model.CpSolver()
        s.parameters.num_workers = 1
        t0 = time.time()
        while True:
            left = time_limit - (time.time() - t0)
            if left <= 0:
                return None, None
            s.parameters.max_time_in_seconds = left
            st = s.Solve(m)
            if st == cp_model.INFEASIBLE:
                return False, None
            if st not in (cp_model.OPTIMAL, cp_model.FEASIBLE):
                return None, None
            used = [(T, i) for (T, i), x in X.items() if s.BooleanValue(x)]
            cut = None
            for j in jlist:
                patch = set(self.S)
                owner = {c: None for c in self.S}
                for T, i in used:
                    if i <= j:
                        for c in self.cells(T):
                            patch.add(c)
                            owner[c] = (T, i)
                hs = holes(patch)
                if hs:
                    hset = set(hs)
                    bnd = {owner[(x + dx, y + dy)] for x, y in hs for dx, dy in N4 if (x + dx, y + dy) in patch}
                    bnd.discard(None)
                    fill = [v for c in hs for l in range(1, j + 1) for v in cover.get((c, l), [])]
                    cut = [X[b].Not() for b in bnd] + fill
                    break
            if cut is None:
                return True, used
            m.AddBoolOr(cut)


def heesch(shape, kmax=6, time_limit=600.0, want_hh=True):
    """Return dict: hc (int, or '>=kmax' as kmax with flag), hh, witness of the hc-corona, timings."""
    C = Corona(shape)
    hc = 0
    wit = None
    t0 = time.time()
    status = "finite"
    for k in range(1, kmax + 1):
        ok, w = C.solve(k, holes_outer=False, time_limit=time_limit)
        if ok is None:
            status = "timeout@%d" % k
            break
        if not ok:
            break
        hc, wit = k, w
    else:
        status = "reached_kmax"
    hh = None
    if want_hh and status == "finite":
        ok, _ = C.solve(hc + 1, holes_outer=True, time_limit=time_limit)
        hh = hc + 1 if ok else (hc if ok is False else None)
    return {"hc": hc, "hh": hh, "status": status, "witness": wit, "sec": round(time.time() - t0, 3)}


if __name__ == "__main__":
    from poly import dec
    r = heesch(dec(sys.argv[1]), kmax=int(sys.argv[2]) if len(sys.argv) > 2 else 5)
    print({k: v for k, v in r.items() if k != "witness"})
