"""Exploratory 'why' for H7c / H9 (T-0052): within shapes that have both extending (E3) and non-extending 2-patches,
is the signal repetition itself (rep), exact copying of the centre (same_as_centre), or just how few distinct
situations the outer rim presents (rim diversity) / how ragged the rim is (perimeter)?
Re-draws the same patches as corona2_rep.py (same seed and R), checks they match the stored (rep, types, tiles)
sequence and reuses the stored E3 flags.
Features per patch: rep, same (share of level-1 tiles whose neighbourhood equals the centre's), rim_types (distinct
partial neighbourhoods of level-2 tiles, each in its own frame), rim_div = rim_types / #level-2, perim = halo cells
of the patch union / tiles.
usage: HEESCH_GRID=hex corona2_mech.py src.jsonl seed workers -> results/carve/corona2_mech_<src>.jsonl"""
import json
import os
import sys
from multiprocessing import Pool

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import local_rep
import witness_k
from poly import dec, orientations, halo

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
R = 100


def feats(sh, pt):
    ors = orientations(sh)
    tiles = {0: [list(sh)]}
    for (o, dx, dy), lv in pt:
        tiles.setdefault(lv, []).append([(x + dx, y + dy) for x, y in ors[o]])
    patch = [cs for lv in sorted(tiles) for cs in tiles[lv]]
    cen = local_rep.nbhd_type(sh, tiles[0][0], patch)
    l1 = [local_rep.nbhd_type(sh, cs, patch) for cs in tiles[1]]
    l2 = [local_rep.nbhd_type(sh, cs, patch) for cs in tiles.get(2, [])]
    types = len(set([cen] + l1))
    union = {c for cs in patch for c in cs}
    rim = len(set(halo(list(union))) - union)
    return {"rep": 1 - (types - 1) / len(l1), "types": types, "same": sum(t == cen for t in l1) / len(l1),
            "rim_types": len(set(l2)), "rim_div": len(set(l2)) / max(1, len(l2)), "l2": len(l2),
            "perim": rim / len(patch), "tiles": len(patch), "l1": len(l1)}


def work(a):
    r, seed = a
    sh = dec(r["s"])
    pats = witness_k.sample_patches(sh, 2, R, seed)
    out, match = [], True
    for i, pt in enumerate(pats):
        f = feats(sh, pt)
        old = r["patches"][i] if i < len(r["patches"]) else None
        if old is None or (round(old["rep"], 9), old["types"], old["tiles"]) != (round(f["rep"], 9), f["types"], f["tiles"]):
            match = False
            f["ext"] = witness_k.extends(sh, pt, 2)
        else:
            f["ext"] = old["ext"]
        out.append(f)
    return {"s": r["s"], "hc": r["hc"], "n": len(sh), "match": match and len(pats) == len(r["patches"]), "patches": out}


if __name__ == "__main__":
    src, seed, workers = sys.argv[1], int(sys.argv[2]), int(sys.argv[3])
    rows = [json.loads(l) for l in open(src)]
    rows = [r for r in rows if any(p["ext"] for p in r["patches"]) and not all(p["ext"] for p in r["patches"])]
    outp = os.path.join(ROOT, "results/carve/corona2_mech_%s" % os.path.basename(src).replace("corona2_rep_", ""))
    done = {json.loads(l)["s"] for l in open(outp)} if os.path.exists(outp) else set()
    todo = [(r, seed) for r in rows if r["s"] not in done]
    print("todo", len(todo), flush=True)
    with Pool(workers) as p, open(outp, "a") as f:
        for o in p.imap_unordered(work, todo, chunksize=1):
            f.write(json.dumps(o) + "\n")
            f.flush()
    print("DONE", flush=True)
