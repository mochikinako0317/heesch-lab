"""Hc of a tiler under heesch-sat's rule (holes checked only in the whole final patch). usage: tiler_hc.py shape kmax limit"""
import sys, time, json
from poly import dec
from heesch import Corona
s = dec(sys.argv[1]); kmax = int(sys.argv[2]); lim = float(sys.argv[3])
C = Corona(s)
for k in range(1, kmax + 1):
    t0 = time.time()
    ok, w = C.solve(k, mode="hc", inner_holes=True, time_limit=lim)
    print(json.dumps({"k": k, "ok": ok, "sec": round(time.time() - t0, 1), "cand": len(C.candidates(k))}), flush=True)
    if not ok:
        break
