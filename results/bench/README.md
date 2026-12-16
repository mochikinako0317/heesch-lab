# SAT solver benchmark on Heesch corona instances (2026-12-15)

86 instances = the n = 12, 13 polyomino shapes whose Hc calls timed out at 120 s in the CP-SAT census
(Hc+1 → UNSAT, Hc → SAT, plus the two shapes left unresolved at n = 13). Same CNF for every solver (py/cnf.py:
eager hole clauses for holes ≤ 5 cells, lazy cuts for larger holes). 300 s per instance, 4–6 in parallel on a shared
20-thread WSL machine. PAR2 counts unsolved as 600 s. 0 wrong answers in every run.

## End to end (py/bench.py → bench.jsonl)

| solver | lazy cuts only: solved / PAR2 / median | + pairwise hole clauses: solved / PAR2 / median |
|---|---|---|
| CP-SAT (OR-Tools 9.15) | 66 / 162 s / 11.0 s | – |
| Kissat 4.0.4 (external, restarts every cut round) | 65 / 170 s / 8.2 s | 86 / 3.9 s / 1.41 s |
| AE-Kissat2025-MAB (external) | 59 / 199 s / 8.5 s | 86 / 3.9 s / 1.43 s |
| CaDiCaL (external) | 61 / 190 s / 7.0 s | 86 / 3.4 s / 1.26 s |
| CryptoMiniSat 5.11.21 (external) | 60 / 197 s / 8.8 s | 86 / 3.4 s / 1.31 s |
| CaDiCaL 1.9.5 (python-sat, incremental) | 85 / 9.6 s / 1.13 s | 86 / 3.1 s / 1.17 s |
| Glucose 4 (python-sat, incremental) | 85 / 11.1 s / 1.43 s | 86 / 2.9 s / 1.11 s |

Lazy cut rounds (CaDiCaL incremental): median 6, max 115873 → with pairwise hole clauses every instance needs 1 round.

## Single shot on the final CNF (py/bench_final.py → final.jsonl)

Final CNF = base + every cut the incremental run needed (81 instances; 6 skipped at > 2000 rounds).
All four external solvers solve all 81; median 0.09 s (CryptoMiniSat), 0.14 s (CaDiCaL), 0.21 s (Kissat),
0.35 s (AE-Kissat-MAB).

## Reading

The hardness of these instances is the number of hole-cut rounds, not the individual SAT calls. Incremental solving
hides the cost of many rounds; the pairwise hole clauses (two copies that together enclose a region E: one is absent
or E is covered at that level; cf. Kaplan's heesch-sat) remove the rounds altogether, after which every solver takes
about the time Python needs to build the CNF. These instances are too easy to separate Kissat-class solvers.

## Harder instances: single shot (py/bench_final.py export_hard / run → hard.jsonl, hard_index.json)

All 16 polyhexes with Hc = 3 at n = 9, 10. For each, k = Hc + 1 (UNSAT: proves there is no hole-free 4-corona) and
k = Hc (SAT). Hc rules with pairwise hole clauses, base CNF only (an UNSAT verdict is a proof as is). 32 instances,
median 1.66 M clauses (max 4.2 M), DIMACS ~50 MB each. 1800 s limit, 2 solvers in parallel on a shared machine,
one run each (times include parsing; differences below ~1.5x are within noise).

| solver | UNSAT 16: total / median | SAT 16: total / median | all 32: total / median |
|---|---|---|---|
| CryptoMiniSat 5.11.21 | 445 s / 13.3 s | 64 s / 2.4 s | 509 s / 5.4 s |
| Kissat 4.0.4 | 500 s / 15.0 s | 118 s / 4.3 s | 617 s / 9.8 s |
| AE-Kissat2025-MAB | 550 s / 24.7 s | 220 s / 11.6 s | 770 s / 17.1 s |
| CaDiCaL (master) | 858 s / 33.9 s | 183 s / 8.7 s | 1041 s / 15.3 s |

All 32 solved by all four, 0 wrong. On these structured instances (at-most-one constraints per cell, adjacency and
level clauses) CryptoMiniSat and Kissat lead; AE-Kissat-MAB, which is tuned for the competition mix, is slower than
plain Kissat here. Not separated: parse time vs search time, and run-to-run variance.
