"""Exploratory competing explanation for prereg 3 ("flexibility"): N1 = number of distinct valid hole-free 1-coronas
around a fixed centre (the 1-corona condition is: non-overlapping placements touching the centre's halo that cover the
whole halo; hole-freeness checked afterwards). Enumerated with CP-SAT up to RAW raw solutions or LIMIT seconds;
'complete' is False when either cap stopped the enumeration (N1 is then a lower bound).
Runs on the Hc >= 1 shapes of results/carve/g1_n{11,12}_prereg3.jsonl -> results/carve/n1_prereg3.jsonl."""
import json
import os
import sys
import time
from multiprocessing import Pool

from ortools.sat.python import cp_model

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import heesch
from poly import dec, holes

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RAW, LIMIT = 50000, 300.0
N4 = ((1, 0), (-1, 0), (0, 1), (0, -1))


class CB(cp_model.CpSolverSolutionCallback):
    def __init__(self, vs, C):
        super().__init__()
        self.vs, self.C, self.raw, self.ok = vs, C, 0, 0

    def on_solution_callback(self):
        self.raw += 1
        patch = set(self.C.S)
        for v, T in self.vs:
            if self.Value(v):
                patch.update(self.C.cells(T))
        if not holes(patch):
            self.ok += 1
        if self.raw >= RAW:
            self.StopSearch()


def _pats(k):
    from poly import enumerate_free, SYMS, norm
    out = set()
    for _, shapes in enumerate_free(k, keep_holes=True):
        for sh in shapes:
            for f in SYMS:
                out.add(norm([f(x, y) for x, y in sh]))
    return sorted(out, key=len)


PATS = _pats(6)


def count(shape):
    C = heesch.Corona(shape)
    md = cp_model.CpModel()
    vs, by = [], {}
    for T in C.candidates(1):
        v = md.NewBoolVar("")
        vs.append((v, T))
        for c in C.cells(T):
            by.setdefault(c, []).append(v)
    for ls in by.values():
        if len(ls) > 1:
            md.AddAtMostOne(ls)
    for h in C.H0:
        md.AddBoolOr(by.get(h, []))
    # eager: no hole of <= 4 cells (fixed polyomino P uncovered with its whole 4-boundary covered or in the centre)
    cv = {}
    for c, ls in by.items():
        cv[c] = md.NewBoolVar("")
        md.Add(sum(ls) == cv[c])
    for c in by:
        for P in PATS:
            for px, py in P:  # anchor every cell of P at c
                cells = [(c[0] + x - px, c[1] + y - py) for x, y in P]
                if any(q not in by for q in cells):
                    continue
                cs = set(cells)
                bnd = {(x + dx, y + dy) for x, y in cells for dx, dy in N4} - cs
                if any(q not in by and q not in C.S for q in bnd):
                    continue
                md.AddBoolOr([cv[q] for q in cells] + [cv[q].Not() for q in bnd if q in by])
    s = cp_model.CpSolver()
    s.parameters.num_workers = 1
    s.parameters.enumerate_all_solutions = True
    s.parameters.max_time_in_seconds = LIMIT
    cb = CB(vs, C)
    st = s.Solve(md, cb)
    return cb.ok, cb.raw, st == cp_model.OPTIMAL and cb.raw < RAW


def work(r):
    t = time.time()
    ok, raw, complete = count(dec(r["s"]))
    return {"n": r["n"], "s": r["s"], "hc": r["hc"], "N1": ok, "raw": raw, "complete": complete,
            "sec": round(time.time() - t, 1)}


if __name__ == "__main__":
    rows = []
    for n in (11, 12):
        for l in open(os.path.join(ROOT, "results/carve/g1_n%d_prereg3.jsonl" % n)):
            r = json.loads(l)
            if r["hc"] >= 1:
                r["n"] = n
                rows.append(r)
    with Pool(int(sys.argv[1])) as p, open(os.path.join(ROOT, "results/carve/n1_prereg3.jsonl"), "w") as f:
        for o in p.imap_unordered(work, rows):
            f.write(json.dumps(o) + "\n")
            f.flush()
    print("DONE", len(rows))
