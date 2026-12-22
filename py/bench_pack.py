"""T-0053: Heesch corona SAT benchmark family (generator + manifest with known answers).

Every polyhex with Hc >= 3 at n = 9, 10, 13, 14 (Kaplan 2022 table 3; recomputed in this repo) gives two instances:
  k = Hc     -> SAT   (a hole-free Hc-corona exists; the CNF is a relaxation, so it is satisfiable)
  k = Hc + 1 -> UNSAT (no hole-free (Hc+1)-corona; an UNSAT answer is a proof of the Heesch number's upper bound)
The encoding is py/cnf.py with pairwise hole clauses (bench_final.export_hard). Instances are deterministic: the
manifest records vars, clauses and the SHA-256 of the DIMACS text, so a regenerated file can be checked byte for byte.
usage: HEESCH_GRID=hex bench_pack.py manifest OUTDIR   -> OUTDIR/<name>.cnf.xz + results/bench/heesch_family.json
       HEESCH_GRID=hex bench_pack.py manifest -          -> manifest only (no files; regenerate one with `write NAME OUTDIR`)
"""
import hashlib
import json
import lzma
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def shapes():
    out = []
    for e in json.load(open(os.path.join(ROOT, "results/bench/hard_index.json"))):
        if e["expect"] is False:
            out.append((e["n"], e["s"], e["k"] - 1))
    for n in (13, 14):
        for l in open(os.path.join(ROOT, f"results/census/hc3_hex_n{n}.jsonl")):
            r = json.loads(l)
            if r.get("hc") in (3, 4):
                out.append((n, r["s"], r["hc"]))
    return out


def dimacs(nv, cls):
    yield "p cnf %d %d\n" % (nv, len(cls))
    for c in cls:
        yield " ".join(map(str, c)) + " 0\n"


def main(outdir):
    import cnf
    from poly import dec
    if outdir != "-":
        os.makedirs(outdir, exist_ok=True)
    man_p = os.path.join(ROOT, "results/bench/heesch_family.json")
    man = json.load(open(man_p)) if os.path.exists(man_p) else []
    have = {m["name"] for m in man}
    for idx, (n, s, hc) in enumerate(shapes()):
        for k, ans in ((hc, "SAT"), (hc + 1, "UNSAT")):
            name = f"heesch_hex_n{n}_{idx:03d}_hc{hc}_k{k}_{ans.lower()}"
            if name in have:
                continue
            C = cnf.CnfCorona(dec(s))
            cls, pool = C.build(k, "hc", pair_holes=True)
            h = hashlib.sha256()
            if outdir == "-":
                for line in dimacs(pool.top, cls):
                    h.update(line.encode())
            else:
                with lzma.open(os.path.join(outdir, name + ".cnf.xz"), "wt", preset=6) as f:
                    for line in dimacs(pool.top, cls):
                        f.write(line); h.update(line.encode())
            man.append({"name": name, "n": n, "shape": s, "hc": hc, "k": k, "expected": ans, "vars": pool.top,
                        "clauses": len(cls), "sha256": h.hexdigest()})
            json.dump(man, open(man_p, "w"), indent=0)
            print(name, pool.top, len(cls), flush=True)


def write(name, outdir):
    import cnf
    from poly import dec
    m = next(x for x in json.load(open(os.path.join(ROOT, "results/bench/heesch_family.json"))) if x["name"] == name)
    C = cnf.CnfCorona(dec(m["shape"]))
    cls, pool = C.build(m["k"], "hc", pair_holes=True)
    h = hashlib.sha256()
    os.makedirs(outdir, exist_ok=True)
    with lzma.open(os.path.join(outdir, name + ".cnf.xz"), "wt", preset=6) as f:
        for line in dimacs(pool.top, cls):
            f.write(line); h.update(line.encode())
    assert h.hexdigest() == m["sha256"], "hash mismatch"
    print(name, "ok")


if __name__ == "__main__":
    if sys.argv[1] == "manifest":
        main(sys.argv[2])
    elif sys.argv[1] == "write":
        write(sys.argv[2], sys.argv[3])
