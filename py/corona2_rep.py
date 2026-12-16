"""H7c (prereg 6 addendum 2): within Hc >= 3 shapes, do 2-patches that extend to a 3rd corona repeat local
neighbourhoods more (rep, py/local_rep.py) than those that do not?
usage: HEESCH_GRID=hex corona2_rep.py ns workers tag  -> results/carve/corona2_rep_<grid>_<tag>.jsonl (resumable)"""
import json
import os
import sys
from multiprocessing import Pool

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import local_rep
import poly
import witness_k
from poly import dec
from summarize import load_census

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def work(r):
    sh = dec(r["s"])
    pats = witness_k.sample_patches(sh, 2, int(os.environ.get("C2_R", "20")), int(os.environ.get("C2_SEED", "1")))
    out = []
    for pt in pats:
        a = local_rep.analyse(dict(r, wit=[[list(T), lv] for T, lv in pt]))
        out.append({"rep": a["rep"], "types": a["types"], "l1": a["l1"], "tiles": len(pt),
                    "ext": witness_k.extends(sh, pt, 2)})
    return {"s": r["s"], "hc": r["hc"], "n": len(sh), "patches": out}


if __name__ == "__main__":
    ns, workers, tag = [int(x) for x in sys.argv[1].split(",")], int(sys.argv[2]), sys.argv[3]
    if os.environ.get("C2_ROWS"):  # explicit candidate files (prereg 7: results/census/hc3_hex_n*.jsonl)
        rows = [json.loads(l) for f in os.environ["C2_ROWS"].split(",") for l in open(f)]
        rows = [r for r in rows if r["tiles"] is False and (r.get("hc") or 0) >= 3]
    else:
        rows = [r for n in ns for r in load_census(n) if r["tiles"] is False and (r.get("hc") or 0) >= 3]
    outp = os.path.join(ROOT, "results/carve/corona2_rep_%s_%s.jsonl" % (poly.GRID, tag))
    done = {json.loads(l)["s"] for l in open(outp)} if os.path.exists(outp) else set()
    todo = [r for r in rows if r["s"] not in done]
    print("todo", len(todo), flush=True)
    with Pool(workers) as p, open(outp, "a") as f:
        for o in p.imap_unordered(work, todo, chunksize=1):
            f.write(json.dumps(o) + "\n")
            f.flush()
    print("DONE", flush=True)
