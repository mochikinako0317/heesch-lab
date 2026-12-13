"""Compare census counts with Kaplan 2022 Tables 1-2 (polyominoes). usage: python3 py/summarize.py n..."""
import json
import os
import sys
from collections import Counter

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
# Kaplan 2022 (arXiv:2105.09438) Table 1 (Hc) and Table 2 (Hh): n -> (non-tilers, [count for H=0,1,2,3])
KAPLAN_HC = {7: (3, [1, 2, 0, 0]), 8: (20, [6, 14, 0, 0]), 9: (198, [75, 122, 1, 0]), 10: (1390, [747, 642, 1, 0]),
             11: (9474, [5807, 3628, 39, 0]), 12: (35488, [28572, 6906, 10, 0]), 13: (178448, [149687, 28694, 67, 0]),
             14: (696371, [635951, 60362, 58, 0])}
KAPLAN_HH = {7: [0, 3, 0, 0], 8: [0, 19, 1, 0], 9: [36, 157, 5, 0], 10: [355, 1020, 15, 0], 11: [2820, 6544, 109, 1],
             12: [17409, 18038, 41, 0], 13: [100180, 78048, 219, 1], 14: [485807, 210362, 202, 0]}


def load_census(n):
    """Census rows with re-solved shapes (results/census/resolved_n{n}.jsonl) overriding the first pass."""
    rows = {}
    for l in open(os.path.join(ROOT, "results/census/omino_n%d.jsonl" % n)):
        r = json.loads(l)
        rows[r["s"]] = r
    rp = os.path.join(ROOT, "results/census/resolved_n%d.jsonl" % n)
    if os.path.exists(rp):
        for l in open(rp):
            r = json.loads(l)
            r["resolved"] = True
            rows[r["s"]] = r
    return list(rows.values())


def summary(n):
    rows = load_census(n)
    t = sum(1 for r in rows if r["tiles"] is True)
    nt = [r for r in rows if r["tiles"] is False]
    inc = [r for r in rows if r["tiles"] is None]
    hc = Counter(r.get("hc") for r in nt)
    hh = Counter(r.get("hh") for r in nt)
    hf = Counter(r.get("hfree") for r in nt)
    st = Counter(r.get("status") for r in inc)
    ms = Counter(r.get("m") for r in rows if r["tiles"] is True)
    return {"n": n, "shapes": len(rows), "tilers": t, "tiler_m": dict(sorted(ms.items())), "nontilers": len(nt),
            "inconclusive": len(inc), "inc_status": dict(st), "hfree": dict(sorted(hf.items(), key=str)), "hc": [hc.get(k, 0) for k in range(4)], "hh": [hh.get(k, 0) for k in range(4)],
            "kaplan_nontilers": KAPLAN_HC.get(n, (None,))[0], "kaplan_hc": KAPLAN_HC.get(n, (None, None))[1],
            "kaplan_hh": KAPLAN_HH.get(n), "sec": round(sum(r["sec"] for r in rows))}


if __name__ == "__main__":
    for a in sys.argv[1:]:
        s = summary(int(a))
        s["match"] = (s["nontilers"] == s["kaplan_nontilers"] and s["hc"] == s["kaplan_hc"] and s["hh"] == s["kaplan_hh"])
        print(json.dumps(s))
