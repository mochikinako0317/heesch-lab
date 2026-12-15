"""Re-solve unresolved census shapes with larger budgets: eager hole clauses for all holes up to 5 cells, tori up to
m = 12, 3 h per SAT call. Writes results/census/resolved_n{n}.jsonl. usage: resolve.py n [workers]"""
import json
import os
import sys
from multiprocessing import Pool

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import heesch
import census
import tiler
import poly
from poly import enumerate_free

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def fixed_upto(k):
    out = set()
    for n, shapes in enumerate_free(k, keep_holes=True):
        from poly import SYMS, norm
        for s in shapes:
            for f in SYMS:
                out.add(norm([f(x, y) for x, y in s]))
    return sorted(out, key=len)


def run(s):
    heesch.SMALL = fixed_upto(5)
    lim = 3 * 3600.0
    orig = heesch.Corona.solve

    def solve(self, k, holes_outer=False, time_limit=600.0, inner_holes=False, mode=None):
        return orig(self, k, holes_outer, lim, inner_holes, mode)
    heesch.Corona.solve = solve
    census.Corona = heesch.Corona
    r = census.classify(tuple(tuple(int(v) for v in c.split(",")) for c in s.split(";")))
    if r["tiles"] is None:
        from poly import dec
        for m in range(9, 13):
            t = tiler.torus_tiles(dec(s), m, time_limit=600)
            if t:
                r.update({"tiles": True, "m": m, "lattice": t["lattice"]})
                break
    return r


if __name__ == "__main__":
    n = int(sys.argv[1])
    rows = [json.loads(l) for l in open(os.path.join(ROOT, "results/census/%s_n%d.jsonl" % (poly.GRID, n)))]
    todo = [r["s"] for r in rows if r["tiles"] is None or (r["tiles"] is False and r.get("status") != "finite")]
    print("todo", len(todo), flush=True)
    with Pool(int(sys.argv[2]) if len(sys.argv) > 2 else 2) as p, \
            open(os.path.join(ROOT, "results/census/resolved_%sn%d.jsonl" % (poly.PREFIX, n)), "w") as f:
        for r in p.imap_unordered(run, todo):
            f.write(json.dumps(r) + "\n")
            f.flush()
            print({k: v for k, v in r.items() if not k.startswith("wit")}, flush=True)
    print("RESOLVE_DONE", n)
