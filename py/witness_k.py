"""Corona-level test of "the next corona only grows around periodic-compatible patches", at any depth P.

For a shape with Hc >= P + 1:
  - wit: the census witness patch cut to levels <= P (it extends, by construction, to a hole-free (P+1)-corona);
  - rand: up to R distinct random hole-free P-patches (levels 1..P, Hc rules), drawn by re-solving the CNF encoding
    with random initial phases (python-sat Glucose 4);
  - for every patch: gw = least gap h/m (m <= 8, h/m <= 2) of a periodic packing containing the centre and every
    patch tile at its position (witness_periodic.fixed_fits); ext = does a hole-free (P+1)-corona exist whose levels
    1..P are exactly this patch (CNF, unit clauses on the patch tiles, nothing else allowed at levels <= P).
Prediction (prereg 5): within a shape, patches that extend are periodic-compatible (finite gw) more often.
usage: HEESCH_GRID=hex witness_k.py P n workers [R]  -> results/carve/witk<P>_<grid>_n<n>.jsonl (resumable)"""
import json
import os
import random
import sys
import time
from multiprocessing import Pool

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import cnf
import poly
from poly import dec, orientations
from summarize import load_census
from witness_periodic import fixed_fits
from tiler import lattices, red


def gw(shape, patch_tiles, mmax=8, gmax=2.0):
    """witness_periodic.gw with a cheap pre-check per lattice: the fixed tiles, reduced mod the lattice, must be
    pairwise identical or disjoint, and at most m distinct ones (same result, far fewer CP-SAT models)."""
    n = len(shape)
    ors = orientations(shape)
    fixed = [(0, 0, 0)] + [tuple(T) for T in patch_tiles]
    unknown = False
    for g, m, h in sorted({(h / m, m, h) for m in range(1, mmax + 1) for h in range(1, int(gmax * m) + 1)}):
        for a, b, c in lattices(m * n + h):
            sets = {frozenset(red(x + dx, y + dy, a, b, c) for x, y in ors[oi]) for oi, dx, dy in fixed}
            if len(sets) > m or any(len(z) < n for z in sets) or sum(len(z) for z in sets) != len(set().union(*sets)):
                continue
            r = fixed_fits(ors, n, m, a, b, c, fixed)
            if r:
                return g, unknown
            if r is None:
                unknown = True
    return None, unknown
from pysat.solvers import Solver

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
P, R = 1, 20
SOLVE_LIMIT = 120.0


def sample_patches(shape, p, r, seed, tries=None):
    """Distinct random hole-free p-patches: list of sorted lists of (T, level)."""
    C = cnf.CnfCorona(shape)
    cls, pool = C.build(p, "hc", pair_holes=True)
    X = C._X
    inv = {v: key for key, v in X.items()}
    xs = list(X.values())
    rnd = random.Random(seed)
    got, seen = [], set()
    tries = tries or 4 * r
    with Solver(name="glucose4", bootstrap_with=cls) as s:
        for _ in range(tries):
            s.set_phases([v if rnd.random() < 0.5 else -v for v in xs])
            while True:
                st = cnf.solve_with_timeout(s, SOLVE_LIMIT)
                if not st:
                    return got
                used = [inv[v] for v in s.get_model() if v > 0 and v in inv]
                c = C.cut(used)
                if c is None:
                    break
                s.add_clause(c)
            key = tuple(sorted(used))
            if key not in seen:
                seen.add(key)
                got.append(list(key))
                if len(got) >= r:
                    break
    return got


def extends(shape, patch, p):
    """Hole-free (p+1)-corona whose levels 1..p are exactly `patch` (CNF + Glucose, time-limited)."""
    C = cnf.CnfCorona(shape)
    allowed = {(tuple(T), i) for T, i in patch}
    base = cnf.CnfCorona.candidates

    def cand(i):
        b = base(C, i)
        return [T for T in b if (T, i) in allowed] if i <= p else b
    C.candidates = cand
    built = C.build(p + 1, "hc", pair_holes=True)
    if built is None:
        return False
    cls, pool = built
    for key in allowed:
        if key in C._X:
            cls.append([C._X[key]])
        else:
            return False
    inv = {v: key for key, v in C._X.items()}
    t0 = time.time()
    with Solver(name="glucose4", bootstrap_with=cls) as s:
        while True:
            left = SOLVE_LIMIT - (time.time() - t0)
            if left <= 0:
                return None
            st = cnf.solve_with_timeout(s, left)
            if st is None or not st:
                return st
            used = [inv[v] for v in s.get_model() if v > 0 and v in inv]
            c = C.cut(used)
            if c is None:
                return True
            s.add_clause(c)


def work(r):
    t = time.time()
    sh = dec(r["s"])
    assert tuple(sorted(sh)) == tuple(sorted(orientations(sh)[0]))
    wit = sorted((tuple(T), lv) for T, lv in r["wit"] if lv <= P)
    gwit, uw = gw(sh, [T for T, _ in wit])
    pats = sample_patches(sh, P, R, 1)
    rows = []
    for pt in pats:
        g, u = gw(sh, [T for T, _ in pt])
        rows.append({"g": g, "unk": u, "ext": extends(sh, pt, P), "is_wit": pt == wit, "tiles": len(pt)})
    return {"s": r["s"], "n": len(sh), "hc": r["hc"], "P": P, "g_wit": gwit, "unk_wit": uw, "wit_tiles": len(wit),
            "rand": rows, "sec": round(time.time() - t, 1)}


if __name__ == "__main__":
    P, n, workers = int(sys.argv[1]), int(sys.argv[2]), int(sys.argv[3])
    if len(sys.argv) > 4:
        R = int(sys.argv[4])
    rows = [r for r in load_census(n) if r["tiles"] is False and (r.get("hc") or 0) >= P + 1 and r.get("wit")]
    out = os.path.join(ROOT, "results/carve/witk%d_%s_n%d.jsonl" % (P, poly.GRID, n))
    os.makedirs(os.path.dirname(out), exist_ok=True)
    done = {json.loads(l)["s"] for l in open(out)} if os.path.exists(out) else set()
    todo = [r for r in rows if r["s"] not in done]
    print("P=%d n=%d todo=%d" % (P, n, len(todo)), flush=True)
    with Pool(workers) as p, open(out, "a") as f:
        for o in p.imap_unordered(work, todo, chunksize=1):
            f.write(json.dumps(o) + "\n")
            f.flush()
    print("DONE", flush=True)
