"""T-0053: where in the plane does an UNSAT ("no hole-free k-corona") proof live?

For one instance (shape s, k): build the CNF exactly as bench_final.export_hard (pair_holes=True), run a solver that
writes a DRAT proof, extract the trimmed core with drat-trim, and map the core's variables back to geometry:
placements x(T, i), cell-cover e(c, i), u(c, j). Writes one JSON line per (instance, solver).
usage: HEESCH_GRID=hex core_geom.py OUT.jsonl SOLVER n s k [keep]   (SOLVER: kissat | cadical)
"""
import json
import math
import os
import subprocess
import sys
import tempfile
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import cnf
from poly import dec

SAT = os.path.expanduser("~/.local/opt/sat")
DT = os.path.join(SAT, "src/drat-trim/drat-trim")
SQ3 = math.sqrt(3) / 2


def xy(c):  # axial (q, r) -> Cartesian
    return c[0] + c[1] / 2, c[1] * SQ3


def main(out, solver, n, s, k, keep=False):
    t0 = time.time()
    C = cnf.CnfCorona(dec(s))
    cls, pool = C.build(k, "hc", pair_holes=True)
    nv, nc = pool.top, len(cls)
    build = time.time() - t0
    # geometry of every placement variable
    S = list(C.S)
    cx = sum(xy(c)[0] for c in S) / len(S); cy = sum(xy(c)[1] for c in S) / len(S)
    info = {}
    for obj, v in pool.obj2id.items():
        if isinstance(obj, tuple) and obj and obj[0] == "x":
            T, i = obj[1], obj[2]
            cs = C.cells(T)
            px = sum(xy(c)[0] for c in cs) / len(cs) - cx; py = sum(xy(c)[1] for c in cs) / len(cs) - cy
            info[v] = (i, px, py)
    tmp = tempfile.mkdtemp(dir=os.environ.get("CORE_TMP"))
    fcnf, fprf, fcore = (os.path.join(tmp, x) for x in ("f.cnf", "p.drat", "core.cnf"))
    shuf = os.environ.get("CORE_SHUFFLE")     # seed: rename variables and shuffle clause order (same formula)
    perm = None
    if shuf:
        import random
        rng = random.Random(int(shuf))
        perm = list(range(1, nv + 1)); rng.shuffle(perm); perm = [0] + perm      # old var v -> perm[v]
        cls = [[perm[l] if l > 0 else -perm[-l] for l in c] for c in cls]; rng.shuffle(cls)
    with open(fcnf, "w") as f:
        f.write("p cnf %d %d\n" % (nv, nc))
        for c in cls:
            f.write(" ".join(map(str, c)) + " 0\n")
    del cls, pool, C
    import gc; gc.collect()
    if solver == "kissat":
        args = [os.path.join(SAT, "kissat"), fcnf, fprf]
    else:
        args = [os.path.join(SAT, "cadical"), "-q", "--no-binary", fcnf, fprf]
    t = time.time()
    try:
        r = subprocess.run(args, capture_output=True, text=True, timeout=float(os.environ.get("CORE_LIMIT", 3600)))
    except subprocess.TimeoutExpired:
        r = subprocess.CompletedProcess(args, None)
    solve = time.time() - t
    row = {"n": n, "s": s, "k": k, "solver": solver, "shuffle": int(shuf) if shuf else None, "vars": nv, "clauses": nc, "build_sec": round(build, 1),
           "solve_sec": round(solve, 2), "rc": r.returncode, "proof_bytes": os.path.getsize(fprf) if os.path.exists(fprf) else 0}
    if r.returncode != 20:
        print(json.dumps(row)); open(out, "a").write(json.dumps(row) + "\n")
        for f_ in (fcnf, fprf):
            if os.path.exists(f_):
                os.remove(f_)
        return
    t = time.time()
    d = subprocess.run([DT, fcnf, fprf, "-c", fcore, "-t", "20000"], capture_output=True, text=True)
    row["trim_sec"] = round(time.time() - t, 1)
    row["verified"] = "s VERIFIED" in d.stdout
    for line in d.stdout.splitlines():
        if "lemmas in core" in line and " of " in line:
            row["core_lemmas"], row["proof_lemmas"] = int(line.split()[1]), int(line.split()[3])
    core_vars = set(); ncore = 0
    with open(fcore) as f:
        next(f)
        for line in f:
            ncore += 1
            for l in line.split()[:-1]:
                core_vars.add(abs(int(l)))
    if perm is not None:
        inv = [0] * (nv + 1)
        for v in range(1, nv + 1):
            inv[perm[v]] = v
        core_vars = {inv[v] for v in core_vars}
    row["core_clauses"] = ncore
    # placements by level: totals and in core; angular concentration of core placements vs all placements
    lv = {}
    for v, (i, px, py) in info.items():
        a = lv.setdefault(i, {"all": 0, "core": 0, "ca": [0.0, 0.0], "aa": [0.0, 0.0], "pts": []})
        ang = math.atan2(py, px)
        a["all"] += 1; a["aa"][0] += math.cos(ang); a["aa"][1] += math.sin(ang)
        if v in core_vars:
            a["core"] += 1; a["ca"][0] += math.cos(ang); a["ca"][1] += math.sin(ang)
            a["pts"].append((round(px, 2), round(py, 2)))
    row["levels"] = {}
    for i, a in sorted(lv.items()):
        R_core = math.hypot(*a["ca"]) / a["core"] if a["core"] else None
        R_all = math.hypot(*a["aa"]) / a["all"]
        row["levels"][str(i)] = {"all": a["all"], "core": a["core"], "R_core": R_core, "R_all": R_all,
                                 "pts": a["pts"]}
    row["core_x_vars"] = sum(1 for v in core_vars if v in info)
    row["core_vars"] = len(core_vars)
    open(out, "a").write(json.dumps(row) + "\n")
    print(json.dumps({k_: v for k_, v in row.items() if k_ != "levels"}), flush=True)
    if not keep:
        for f_ in (fcnf, fprf, fcore):
            if os.path.exists(f_):
                os.remove(f_)
        os.rmdir(tmp)


if __name__ == "__main__":
    a = sys.argv
    main(a[1], a[2], int(a[3]), a[4], int(a[5]), len(a) > 6)
