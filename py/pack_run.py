"""Packing gap for proved non-tilers of size n: all with Hc >= 2 plus a seeded random sample of `per` shapes from
each of Hc = 0 and Hc = 1 (all if fewer). Output results/pack/gap_n{n}_{tag}.jsonl.
usage: pack_run.py n per seed workers tag [mmax]"""
import json
import os
import random
import sys
import time
from multiprocessing import Pool

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from poly import dec
import pack

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def run(r):
    t0 = time.time()
    g = pack.gap(dec(r["s"]))
    g.update({"s": r["s"], "hc": r["hc"], "hh": r["hh"], "sec": round(time.time() - t0, 2)})
    return g


if __name__ == "__main__":
    n, per, seed, workers, tag = int(sys.argv[1]), int(sys.argv[2]), int(sys.argv[3]), int(sys.argv[4]), sys.argv[5]
    if len(sys.argv) > 6:
        pack.MMAX = int(sys.argv[6])
    rows = [json.loads(l) for l in open(os.path.join(ROOT, "results/census/omino_n%d.jsonl" % n))]
    nt = sorted([r for r in rows if r["tiles"] is False], key=lambda r: r["s"])
    rng = random.Random(seed)
    pick = [r for r in nt if r["hc"] >= 2]
    for h in (0, 1):
        grp = [r for r in nt if r["hc"] == h]
        pick += grp if len(grp) <= per else rng.sample(grp, per)
    outp = os.path.join(ROOT, "results/pack/gap_n%d_%s.jsonl" % (n, tag))
    os.makedirs(os.path.dirname(outp), exist_ok=True)
    with open(outp, "w") as f, Pool(workers) as p:
        for g in p.imap_unordered(run, pick):
            f.write(json.dumps(g) + "\n")
            f.flush()
    print("DONE", n, len(pick))
