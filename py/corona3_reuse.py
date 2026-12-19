"""Exploratory 'why' for H9 (T-0052): when a 2-patch extends to a hole-free 3-corona, are its level-2 tiles surrounded
in the same ways as the inner tiles (centre + level 1) already are? For every E3 patch in results/carve/corona2_mech_*,
draw up to K distinct 3-coronas (random phases) on the fixed 2-patch and report, per corona, the share of level-2 tiles
whose complete neighbourhood type (local_rep.nbhd_type) equals an inner type, and the number of new types.
usage: HEESCH_GRID=hex corona3_reuse.py workers -> results/carve/corona3_reuse_hex.jsonl"""
import glob
import json
import os
import random
import sys
from multiprocessing import Pool

from pysat.solvers import Solver

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import cnf
import local_rep
import witness_k
from poly import dec, orientations

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
K = 10


def coronas3(shape, patch, k, seed):
    C = cnf.CnfCorona(shape)
    allowed = {(tuple(T), i) for T, i in patch}
    base = cnf.CnfCorona.candidates
    C.candidates = lambda i: [T for T in base(C, i) if (T, i) in allowed] if i <= 2 else base(C, i)
    cls, pool = C.build(3, "hc", pair_holes=True)
    for key in allowed:
        cls.append([C._X[key]])
    inv = {v: key for key, v in C._X.items()}
    xs = list(C._X.values())
    rnd, got = random.Random(seed), []
    with Solver(name="glucose4", bootstrap_with=cls) as s:
        for _ in range(3 * k):
            s.set_phases([v if rnd.random() < 0.5 else -v for v in xs])
            while True:
                st = cnf.solve_with_timeout(s, witness_k.SOLVE_LIMIT)
                if not st:
                    return got
                used = [inv[v] for v in s.get_model() if v > 0 and v in inv]
                c = C.cut(used)
                if c is None:
                    break
                s.add_clause(c)
            key = tuple(sorted(used))
            if key not in {tuple(g) for g in got}:
                got.append(list(key))
                s.add_clause([-C._X[t] for t in key if t[1] == 3])  # next one must differ in level 3
                if len(got) >= k:
                    break
    return got


def analyse(shape, used):
    ors = orientations(shape)
    tiles = {0: [list(shape)]}
    for (o, dx, dy), lv in used:
        tiles.setdefault(lv, []).append([(x + dx, y + dy) for x, y in ors[o]])
    patch = [cs for lv in sorted(tiles) for cs in tiles[lv]]
    inner = {local_rep.nbhd_type(shape, cs, patch) for cs in tiles[0] + tiles[1]}
    l2 = [local_rep.nbhd_type(shape, cs, patch) for cs in tiles[2]]
    return {"l2": len(l2), "reuse": sum(t in inner for t in l2) / len(l2), "new_types": len(set(l2) - inner),
            "inner_types": len(inner)}


def work(a):
    s, hc, i, pt = a
    sh = dec(s)
    cs = coronas3(sh, pt, K, i)
    return {"s": s, "hc": hc, "i": i, "k": len(cs), "res": [analyse(sh, u) for u in cs]}


if __name__ == "__main__":
    todo = []
    for f in sorted(glob.glob(os.path.join(ROOT, "results/carve/corona2_mech_*.jsonl"))):
        for l in open(f):
            r = json.loads(l)
            sh = dec(r["s"])
            pats = witness_k.sample_patches(sh, 2, 100, 3 if "prereg7" in f else 2)
            for i, (p, pt) in enumerate(zip(r["patches"], pats)):
                if p["ext"]:
                    assert len(pt) + 1 == p["tiles"], (r["s"], i)  # same patch as in corona2_mech
                    todo.append((r["s"], r["hc"], i, [[list(T), lv] for T, lv in pt]))
    print("todo", len(todo), flush=True)
    with Pool(int(sys.argv[1])) as p, open(os.path.join(ROOT, "results/carve/corona3_reuse_hex.jsonl"), "w") as f:
        for o in p.imap_unordered(work, todo, chunksize=1):
            f.write(json.dumps(o) + "\n")
            f.flush()
    print("DONE", flush=True)
