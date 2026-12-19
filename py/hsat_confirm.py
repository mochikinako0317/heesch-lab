"""Parse heesch-sat chunk outputs for free n-hexes, compare the Hc/inconclusive counts with Kaplan's table 3, and
re-check every Hc >= 3 candidate (and every inconclusive shape) with our own census.classify (CNF + pair holes).
usage: HEESCH_GRID=hex HEESCH_ENGINE=cnf HEESCH_PH=1 hsat_confirm.py n workers
-> results/hsat/summary_hex_n<n>.json, results/census/hc3_hex_n<n>.jsonl (classify output for the candidates)"""
import collections
import glob
import json
import os
import sys
from multiprocessing import Pool

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import census
from poly import canon, enc

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
KAPLAN = {12: (565943, [431882, 133484, 567, 10, 0]), 13: (3033697, [2565727, 466159, 1783, 27, 1]),
          14: (14835067, [13676416, 1156793, 1836, 22, 0])}


def records(n):
    """canonical shape -> heesch-sat result tokens; stage-2 (maxlevel 4) records override stage-1 ones."""
    rec = {}
    for pat in ("results/hsat/hex_n%d/chunk_*.out", "results/hsat/hex_n%d/stage2/q_*.out"):
        for f in sorted(glob.glob(os.path.join(ROOT, pat % n))):
            L = open(f).read().split("\n")
            for i in range(0, len(L) - 1, 2):
                v = list(map(int, L[i].split()[1:]))
                rec[enc(canon([(v[j], v[j + 1]) for j in range(0, len(v), 2)]))] = L[i + 1].split()
    return rec


def stream(n):
    """(shape-line, result tokens) for every shape, without holding them all: stage-1 results that are not "!" are
    final; stage-1 "!" shapes are exactly the stage-2 input, so their stage-2 (maxlevel 4) records replace them.
    Keys are canonical only for stage-2 records (stage-1 "!" lines are skipped, not looked up)."""
    for pat in ("results/hsat/hex_n%d/chunk_*.out", "results/hsat/hex_n%d/stage2/q_*.out"):
        st2 = "stage2" in pat
        for f in sorted(glob.glob(os.path.join(ROOT, pat % n))):
            L = open(f).read().split("\n")
            for i in range(0, len(L) - 1, 2):
                r = L[i + 1].split()
                if not st2 and r[0] == "!":
                    continue
                yield L[i], r


def parse(n):
    cnt, cand, st2 = collections.Counter(), [], {}
    for line, r in stream(n):
        cnt["shapes"] += 1
        if r[0] == "~" and int(r[1]) < 3 or r[0] == "I":
            cnt["hc%s" % r[1] if r[0] == "~" else "I"] += 1
            continue
        v = list(map(int, line.split()[1:]))
        s = enc(canon([(v[j], v[j + 1]) for j in range(0, len(v), 2)]))
        if s in st2:  # a stage-2 shape also run shape by shape: keep one record
            cnt["dup"] += 1
            continue
        st2[s] = 1
        if True:
            if r[0] == "~":
                cnt["hc%s" % r[1]] += 1
                if int(r[1]) >= 3:
                    cand.append((s, "hc" + r[1]))
            else:
                cnt[r[0]] += 1
                if r[0] == "!":
                    cand.append((s, "inconclusive"))
    crash = os.path.join(ROOT, "results/hsat/hex_n%d/crash.txt" % n)
    if os.path.exists(crash):  # shapes heesch-sat could not finish in 7 GB: re-check them all ourselves
        for l in open(crash):
            v = list(map(int, l.split()[1:]))
            cand.append((enc(canon([(v[j], v[j + 1]) for j in range(0, len(v), 2)])), "crash"))
            cnt["crash"] += 1
    return cnt, cand


def work(c):
    s, why = c
    r = census.classify_safe(tuple(tuple(map(int, p.split(","))) for p in s.split(";")))
    r["hsat"] = why
    return r


if __name__ == "__main__":
    n, workers = int(sys.argv[1]), int(sys.argv[2])
    nch = len(glob.glob(os.path.join(ROOT, "results/hsat/hex_n%d/chunk_????" % n)))
    nout = len(glob.glob(os.path.join(ROOT, "results/hsat/hex_n%d/chunk_*.out" % n)))
    cnt, cand = parse(n)
    nt = sum(v for k, v in cnt.items() if k.startswith("hc"))
    summ = {"n": n, "chunks": nch, "done": nout, "counts": dict(cnt), "nontilers": nt,
            "kaplan": KAPLAN.get(n), "candidates": len(cand)}
    print(json.dumps(summ), flush=True)
    json.dump(summ, open(os.path.join(ROOT, "results/hsat/summary_hex_n%d.json" % n), "w"), indent=1)
    out = os.path.join(ROOT, "results/census/hc3_hex_n%d.jsonl" % n)
    done = {json.loads(l)["s"] for l in open(out)} if os.path.exists(out) else set()
    todo = [c for c in cand if c[0] not in done]
    with Pool(workers) as p, open(out, "a") as f:
        for r in p.imap_unordered(work, todo):
            f.write(json.dumps(r) + "\n")
            f.flush()
            print(r["hsat"], r.get("tiles"), r.get("hc"), r.get("status"), r["sec"], flush=True)
    print("DONE", flush=True)
