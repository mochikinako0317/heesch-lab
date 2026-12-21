"""T-0053: an independent geometric direction of 'where the next corona gets stuck'.

Sample hole-free (k-1)-coronas of the shape (SAT with random phases on the k-1 CNF), and for every cell of the
outer halo of each patch count the next-level placements that cover it without overlapping the patch (and without
overlapping the centre). Cells with no such placement are 'blocked'; cells with few are 'tight'. Returns the mean
direction (angle, resultant length) of blocked cells and of tightness-weighted cells, pooled over patches.
usage: HEESCH_GRID=hex block_dir.py OUT.jsonl n s k [samples]
"""
import json
import math
import os
import random
import sys

from pysat.solvers import Solver

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import cnf
from poly import dec
from core_geom import xy


def sample(C, k, m, seed):
    cls, pool = C.build(k - 1, "hc", pair_holes=True)
    X = {v: obj for obj, v in pool.obj2id.items() if isinstance(obj, tuple) and obj and obj[0] == "x"}
    rng = random.Random(seed)
    out, seen = [], set()
    with Solver(name="cadical195", bootstrap_with=cls) as s:
        for t in range(m * 3):
            s.set_phases([v if rng.random() < 0.5 else -v for v in X])
            if not s.solve():
                break
            mdl = s.get_model()
            used = tuple(sorted((X[v][1], X[v][2]) for v in mdl if v > 0 and v in X))
            if used in seen:
                continue
            seen.add(used); out.append(used)
            s.add_clause([-v for v in mdl if v > 0 and v in X])   # force a different patch next time
            if len(out) >= m:
                break
    return out


def main(out, n, s, k, m=30, seed=1):
    C = cnf.CnfCorona(dec(s))
    S = list(C.S)
    cx = sum(xy(c)[0] for c in S) / len(S); cy = sum(xy(c)[1] for c in S) / len(S)
    cand = C.candidates(k)                                # all level-k candidate placements (geometric superset)
    patches = sample(C, k, m, seed)
    vb, vt, nb, nt = [0.0, 0.0], [0.0, 0.0], 0, 0.0
    per = []
    for P in patches:
        occ = set(C.S)
        for T, i in P:
            occ |= set(C.cells(T))
        halo = set()
        for T, i in P:
            if i == k - 1:
                halo |= set(C.halo_of(T))
        halo -= occ
        free = [T for T in cand if not (set(C.cells(T)) & occ)]
        cov = {}
        for T in free:
            for c in C.cells(T):
                if c in halo:
                    cov[c] = cov.get(c, 0) + 1
        blocked = [c for c in halo if cov.get(c, 0) == 0]
        per.append({"halo": len(halo), "blocked": len(blocked), "min_cov": min(cov.get(c, 0) for c in halo)})
        for c in halo:
            px, py = xy(c)[0] - cx, xy(c)[1] - cy
            a = math.atan2(py, px)
            w = 1.0 / (1 + cov.get(c, 0))
            vt[0] += w * math.cos(a); vt[1] += w * math.sin(a); nt += w
            if cov.get(c, 0) == 0:
                vb[0] += math.cos(a); vb[1] += math.sin(a); nb += 1
    row = {"n": n, "s": s, "k": k, "patches": len(patches),
           "blocked_total": nb, "blocked_angle": math.atan2(vb[1], vb[0]) if nb else None,
           "blocked_R": math.hypot(*vb) / nb if nb else None,
           "tight_angle": math.atan2(vt[1], vt[0]), "tight_R": math.hypot(*vt) / nt,
           "per_patch": per}
    open(out, "a").write(json.dumps(row) + "\n")
    print(json.dumps({k_: v for k_, v in row.items() if k_ != "per_patch"}), flush=True)


if __name__ == "__main__":
    a = sys.argv
    main(a[1], int(a[2]), a[3], int(a[4]), int(a[5]) if len(a) > 5 else 30)
