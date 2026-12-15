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
