"""The heesch.py k-corona encoding as plain CNF, so that any SAT solver can be used and compared.

Same constraints as heesch.Corona.solve (levels, halo coverage, adjacency rules, eager small-hole clauses, lazy hole
cuts). Backends:
  pysat:<name>   incremental through python-sat (cadical195, cadical153, glucose4, cryptosat, kissat404 ...);
                 hole cuts are added and the same solver object is re-solved
  ext:<path>     an external DIMACS solver binary (kissat, AE-Kissat-MAB, cadical); every lazy-cut round writes the
                 whole CNF and solves from scratch (Kissat has no incremental interface)
solve(...) returns (status, witness, info) with status True / False / None (time out) like heesch.Corona.solve and
info = {"rounds": lazy-cut rounds, "vars", "clauses", "sec"}."""
import os
import subprocess
import sys
import tempfile
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from pysat.card import CardEnc, EncType
from pysat.formula import IDPool

import heesch
from poly import holes, N4

SAT_DIR = os.path.expanduser("~/.local/opt/sat")


class CnfCorona(heesch.Corona):
    def build(self, k, mode="hc", small=None, inner_holes=False, pair_holes=False):
        small = heesch.SMALL if small is None else small
        holes_outer = mode == "hh"
        pool = IDPool()
        cls = []
        X, cover = {}, {}
        for i in range(1, k + 1):
            for T in self.candidates(i):
                v = pool.id(("x", T, i))
                X[(T, i)] = v
                for c in self.cells(T):
                    cover.setdefault((c, i), []).append(v)
        bycell = {}
        for (c, i), ls in cover.items():
            bycell.setdefault(c, []).extend(ls)
        for ls in bycell.values():
            if len(ls) > 1:
                enc = EncType.pairwise if len(ls) <= 6 else EncType.seqcounter
                cls += CardEnc.atmost(ls, 1, vpool=pool, encoding=enc).clauses
        E, U = {}, {}

        def e(c, i):
            if (c, i) not in cover:
                return None
            if (c, i) not in E:
                ls = cover[(c, i)]
                if len(ls) == 1:
                    E[(c, i)] = ls[0]
                else:
                    v = pool.id(("e", c, i))
                    cls.append([-v] + ls)
                    cls.extend([[-l, v] for l in ls])
                    E[(c, i)] = v
            return E[(c, i)]

        def u(c, j):
            if (c, j) not in U:
                ls = [y for y in (e(c, l) for l in range(1, j + 1)) if y is not None]
                if not ls:
                    U[(c, j)] = None
                elif len(ls) == 1:
                    U[(c, j)] = ls[0]
                else:
                    v = pool.id(("u", c, j))
                    cls.append([-v] + ls)
                    cls.extend([[-l, v] for l in ls])
                    U[(c, j)] = v
            return U[(c, j)]
        for h in self.H0:
            ls = cover.get((h, 1), [])
            if not ls:
                return None
            cls.append(list(ls))
        for (T, i), x in X.items():
            hal = self.halo_of(T)
            if i < k:
                for h in hal:
                    if h in self.S:
                        continue
                    ls = [e(h, l) for l in (i - 1, i, i + 1) if l >= 1]
                    cls.append([-x] + [y for y in ls if y is not None])
            if i >= 2:
                ls = [e(h, i - 1) for h in hal]
                cls.append([-x] + [y for y in ls if y is not None])
            if i >= 3:
                for h in hal:
                    y = u(h, i - 2)
                    if y is not None:
                        cls.append([-x, -y])
        jmax = k if not holes_outer else k - 1
        jlist = [] if mode == "free" else [j for j in range(1, jmax + 1) if not inner_holes or j == k]
        for j in jlist:
            region = {c for (c, l) in cover if l <= j}
            region |= {(x + dx, y + dy) for x, y in region for dx, dy in N4}
            region -= self.S
            for c in region:
                for pat in small:
                    hole = [(c[0] + px, c[1] + py) for px, py in pat]
                    if any(h in self.S for h in hole):
                        continue
                    hs = set(hole)
                    bnd = {(x + dx, y + dy) for x, y in hole for dx, dy in N4} - hs
                    lits, ok = [], True
                    for b in bnd:
                        if b in self.S:
                            continue
                        y = u(b, j)
                        if y is None:
                            ok = False
                            break
                        lits.append(-y)
                    if not ok:
                        continue
                    lits += [y for y in (u(h, j) for h in hole) if y is not None]
                    cls.append(lits)
        if pair_holes and jlist:
            cls += self.pair_hole_clauses(X, u, set(jlist))
        self._X, self._cover, self._u, self._jlist = X, cover, u, jlist
        return cls, pool

    def pair_hole_clauses(self, X, u, jset):
        """Eager version of the lazy hole cut for holes enclosed by two copies alone (cf. the pairwise hole clauses
        of Kaplan's heesch-sat): if copies T1 (level i1) and T2 (level i2), |i1 - i2| <= 1, together enclose a region
        E outside S, the patch of level m = max(i1, i2) has a hole unless a copy of level <= m covers a cell of E:
        (-x1 v -x2 v OR_{c in E} u(c, m)). Sound: it only restates the hole rule for patch m."""
        cache, out = {}, []
        bycell = {}
        for (T, i) in X:
            for c in self.cells(T):
                bycell.setdefault(c, []).append((T, i))
        for (T1, i1), x1 in X.items():
            o1, a1, b1 = T1
            near = {t for h in self.halo_of(T1) for t in bycell.get(h, ())}
            for (T2, i2) in near:
                if (T2, i2) <= (T1, i1) or abs(i1 - i2) > 1:
                    continue
                m = max(i1, i2)
                if m not in jset:
                    continue
                o2, a2, b2 = T2
                key = (o1, o2, a2 - a1, b2 - b1)
                if key not in cache:
                    c1 = self.ors[o1][0]
                    c2 = [(x + a2 - a1, y + b2 - b1) for x, y in self.ors[o2][0]]
                    cache[key] = None if set(c1) & set(c2) else holes(list(c1) + c2)
                hs = cache[key]
                if not hs:
                    continue
                E = [(x + a1, y + b1) for x, y in hs]
                if any(c in self.S for c in E):
                    continue
                fill = [v for v in (u(c, m) for c in E) if v is not None]
                out.append([-x1, -X[(T2, i2)]] + fill)
        return out

    def cut(self, used):
        """Lazy hole cut for a candidate solution (list of (T, i)), or None if every patch j in jlist is a disk."""
        X, cover = self._X, self._cover
        for j in self._jlist:
            patch, owner = set(self.S), {c: None for c in self.S}
            for T, i in used:
                if i <= j:
                    for c in self.cells(T):
                        patch.add(c)
                        owner[c] = (T, i)
            hs = holes(patch)
            if hs:
                bnd = {owner[(x + dx, y + dy)] for x, y in hs for dx, dy in N4 if (x + dx, y + dy) in patch}
                bnd.discard(None)
                fill = [v for c in hs for l in range(1, j + 1) for v in cover.get((c, l), [])]
                return [-X[b] for b in bnd] + fill
        return None

    def solve_cnf(self, k, backend="pysat:cadical195", mode="hc", time_limit=600.0, small=None, inner_holes=False,
                  pair_holes=False):
        t0 = time.time()
        built = self.build(k, mode, small, inner_holes, pair_holes)
        if built is None:
            return False, None, {"rounds": 0, "sec": 0.0}
        cls, pool = built
        info = {"vars": pool.top, "clauses": len(cls), "rounds": 0, "build_sec": time.time() - t0}
        X = self._X
        inv = {v: key for key, v in X.items()}
        if backend.startswith("pysat:"):
            from pysat.solvers import Solver
            with Solver(name=backend[6:], bootstrap_with=cls) as s:
                while True:
                    info["rounds"] += 1
                    left = time_limit - (time.time() - t0)
                    if left <= 0:
                        info["sec"] = time.time() - t0
                        return None, None, info
                    st = solve_with_timeout(s, left)
                    if st is None:
                        info["sec"] = time.time() - t0
                        return None, None, info
                    if not st:
                        info["sec"] = time.time() - t0
                        return False, None, info
                    model = s.get_model()
                    used = [inv[v] for v in model if v > 0 and v in inv]
                    c = self.cut(used)
                    if c is None:
                        info["sec"] = time.time() - t0
                        return True, used, info
                    s.add_clause(c)
        binary = backend[4:]
        while True:
            info["rounds"] += 1
            left = time_limit - (time.time() - t0)
            if left <= 0:
                info["sec"] = time.time() - t0
                return None, None, info
            st, model = run_external(binary, pool.top, cls, left)
            if st is None or st is False:
                info["sec"] = time.time() - t0
                return st, None, info
            used = [inv[v] for v in model if v > 0 and v in inv]
            c = self.cut(used)
            if c is None:
                info["sec"] = time.time() - t0
                return True, used, info
            cls.append(c)


def solve_with_timeout(s, seconds):
    """pysat solve with a wall-clock limit (interrupt from a timer thread). Solvers without interrupt support
    (CaDiCaL in python-sat) solve without a limit; callers enforce limits per process (bench.py)."""
    if "Cadical" in type(s.solver).__name__ or "Kissat" in type(s.solver).__name__:
        return s.solve()
    import threading
    timer = threading.Timer(seconds, s.interrupt)
    timer.start()
    try:
        st = s.solve_limited(expect_interrupt=True)
    finally:
        timer.cancel()
    s.clear_interrupt()
    return st


def run_external(binary, nvars, cls, seconds):
    with tempfile.NamedTemporaryFile("w", suffix=".cnf", delete=False) as f:
        f.write("p cnf %d %d\n" % (nvars, len(cls)))
        for c in cls:
            f.write(" ".join(map(str, c)) + " 0\n")
        path = f.name
    try:
        if "cryptominisat" in binary:
            args = [binary, "--verb", "0", path]
        elif "kissat" in binary:  # competition builds (--competition) accept no options
            args = [binary, path]
        else:
            args = [binary, "-q", path]
        p = subprocess.run(args, capture_output=True, text=True, timeout=seconds)
    except subprocess.TimeoutExpired:
        return None, None
    finally:
        os.unlink(path)
    if p.returncode == 20:
        return False, None
    if p.returncode != 10:
        return None, None
    model = []
    for line in p.stdout.splitlines():
        if line.startswith("v "):
            model += [int(t) for t in line[2:].split() if t != "0"]
    return True, model


class Corona(CnfCorona):
    """Drop-in for heesch.Corona in census.py (HEESCH_ENGINE=cnf): same solve() signature, CNF backend
    (HEESCH_SAT, default pysat:glucose4, which honours the time limit; python-sat's CaDiCaL cannot be interrupted)."""
    backend = os.environ.get("HEESCH_SAT", "pysat:glucose4")

    def solve(self, k, holes_outer=False, time_limit=600.0, inner_holes=False, mode=None):
        mode = mode or ("hh" if holes_outer else "hc")
        st, used, _ = self.solve_cnf(k, self.backend, mode, time_limit=time_limit, inner_holes=inner_holes,
                                     pair_holes=os.environ.get("HEESCH_PH") == "1")
        return st, used
