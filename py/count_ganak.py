"""T-0053: exact number of hole-free (k-1)-coronas by projected model counting (Ganak via pyganak), projected on
the placement variables x(T, i) of the (k-1) CNF (the same CNF as count_inner.py, so an uncapped count_inner and this
must agree). usage: HEESCH_GRID=hex count_ganak.py OUT.jsonl n s k"""
import json, os, sys, time
import pyganak  # exact projected model counter (pip: pyganak)
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import cnf
from poly import dec


def main(out, n, s, k):
    t0 = time.time()
    C = cnf.CnfCorona(dec(s))
    cls, pool = C.build(k - 1, "hc", pair_holes=True)
    X = [v for obj, v in pool.obj2id.items() if isinstance(obj, tuple) and obj and obj[0] == "x"]
    g = pyganak.Counter(seed=1)
    g.new_vars(pool.top)
    g.add_clauses(cls)
    g.set_sampling_set(X)
    del cls
    t1 = time.time()
    import signal
    signal.alarm(int(os.environ.get("GANAK_LIMIT", 3600)))     # 1 h per instance (prereg 9 amendment)
    N = g.count()
    signal.alarm(0)
    row = {"n": n, "s": s, "k": k, "j": k - 1, "count": N, "complete": True, "method": "ganak",
           "build_sec": round(t1 - t0, 1), "sec": round(time.time() - t1, 1)}
    open(out, "a").write(json.dumps(row) + "\n"); print(json.dumps(row), flush=True)


if __name__ == "__main__":
    a = sys.argv
    main(a[1], int(a[2]), a[3], int(a[4]))
