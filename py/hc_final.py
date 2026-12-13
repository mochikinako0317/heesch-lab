"""Post-pass: Hc under heesch-sat's rule (holes checked only in the whole final patch), for proved non-tilers.
Hc_final >= Hc_strict and <= Hfree. Writes results/census/hcfinal_n{n}.jsonl. usage: hc_final.py n [workers]"""
import json
import os
import sys
from multiprocessing import Pool

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from poly import dec
from heesch import Corona

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def run(r):
    hc = r["hc"]
    if hc >= r["hfree"]:
        return {"s": r["s"], "hc_final": hc, "hc_strict": hc}
    C = Corona(dec(r["s"]))
    out = {"s": r["s"], "hc_strict": hc}
    k = hc + 1
    while k <= r["hfree"]:
        ok, w = C.solve(k, mode="hc", inner_holes=True)
        if ok is None:
            out["status"] = "timeout@%d" % k
            break
        if not ok:
            break
        hc = k
        out["wit_final"] = [[list(T), i] for T, i in w]
        k += 1
    out["hc_final"] = hc
    return out


if __name__ == "__main__":
    n = int(sys.argv[1])
    rows = [json.loads(l) for l in open(os.path.join(ROOT, "results/census/omino_n%d.jsonl" % n))]
    nt = [r for r in rows if r["tiles"] is False]
    with Pool(int(sys.argv[2]) if len(sys.argv) > 2 else 4) as p:
        res = p.map(run, nt, chunksize=16)
    with open(os.path.join(ROOT, "results/census/hcfinal_n%d.jsonl" % n), "w") as f:
        for r in res:
            f.write(json.dumps(r) + "\n")
    from collections import Counter
    print(n, "changed", sum(1 for r in res if r["hc_final"] != r["hc_strict"]),
          "hc_final", sorted(Counter(r["hc_final"] for r in res).items()))
