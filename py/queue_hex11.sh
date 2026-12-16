#!/bin/bash
# Polyhex census n = 11 (CNF engine, glucose4, pairwise hole clauses).
cd "$(dirname "$0")/.."
ulimit -v 4000000
HEESCH_GRID=hex HEESCH_ENGINE=cnf HEESCH_PH=1 HEESCH_LIMIT=600 nice -n 5 timeout 7200 python3 py/census.py 11 4 6
HEESCH_GRID=hex python3 py/summarize.py 11
echo QUEUE11_DONE
