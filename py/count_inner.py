"""T-0053 exploratory: solver-free size of what an UNSAT proof must refute. N_j = number of distinct level-1..j
patches (sets of placements) that extend to a hole-free (k-1)-corona, enumerated on the (k-1) CNF with blocking
clauses on the level <= j placement variables (CaDiCaL), capped at CAP patches or LIMIT seconds.
usage: HEESCH_GRID=hex count_inner.py OUT.jsonl n s k j [cap] [limit]"""
import json, os, sys, time
from pysat.solvers import Solver
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import cnf
from poly import dec


def main(out, n, s, k, j, cap=20000, limit=1800.0):
    C = cnf.CnfCorona(dec(s))
    cls, pool = C.build(k - 1, "hc", pair_holes=True)
    X = [v for obj, v in pool.obj2id.items() if isinstance(obj, tuple) and obj and obj[0] == "x" and obj[2] <= j]
    t0, cnt, done = time.time(), 0, False
    with Solver(name="cadical195", bootstrap_with=cls) as S:
        while cnt < cap and time.time() - t0 < limit:
            if not S.solve():
                done = True
                break
            m = S.get_model()
            S.add_clause([-v for v in X if m[v - 1] > 0])
            cnt += 1
    row = {"n": n, "s": s, "k": k, "j": j, "count": cnt, "complete": done, "sec": round(time.time() - t0, 1)}
    open(out, "a").write(json.dumps(row) + "\n"); print(json.dumps(row), flush=True)


if __name__ == "__main__":
    a = sys.argv
    main(a[1], int(a[2]), a[3], int(a[4]), int(a[5]), *(int(a[6]),) if len(a) > 6 else (), *(float(a[7]),) if len(a) > 7 else ())
