#!/bin/bash
# prereg 4: census n=13 (4 workers, 120 s per SAT call) -> resolve -> summary
cd "$(dirname "$0")/.."
ulimit -v 3000000
HEESCH_LIMIT=120 nice -n 15 python3 py/census.py 13 4 | grep --line-buffered -E "DONE|0000/"
nice -n 15 python3 py/resolve.py 13 3 | grep --line-buffered RESOLVE_DONE
python3 py/summarize.py 13 >> results/census/summary.jsonl
echo QUEUE3_DONE
