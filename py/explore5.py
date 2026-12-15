"""Exploratory follow-ups to prereg 5 (not preregistered).
feat: re-draw the witness_k P=1 patches (same seed, deterministic) and add per-patch features (distinct orientations,
tiles, share of centre-orientation tiles) -> results/carve/explore5_feat_hex.jsonl
eval: conditional logit within shapes ext ~ P + features; ladder within n=10."""
import json
import os
import sys
from multiprocessing import Pool

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import witness_k
from poly import dec
from summarize import load_census

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def feat(o):
    sh = dec(o["s"])
    pats = witness_k.sample_patches(sh, 1, 20, 1)
    out = []
    for pt in pats:
        ors = [T[0] for T, _ in pt]
        out.append({"tiles": len(pt), "orients": len(set(ors)), "centre_or": sum(x == 0 for x in ors) / len(ors)})
    return {"s": o["s"], "feat": out}


if __name__ == "__main__":
    if sys.argv[1] == "feat":
        rows = [json.loads(l) for n in (8, 9) for l in open(os.path.join(ROOT, "results/carve/witk1_hex_n%d.jsonl" % n))]
        with Pool(int(sys.argv[2])) as p, open(os.path.join(ROOT, "results/carve/explore5_feat_hex.jsonl"), "w") as f:
            for r in p.imap_unordered(feat, rows):
                f.write(json.dumps(r) + "\n")
        print("DONE")
