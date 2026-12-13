#!/bin/bash
# census n=12 (resume), 4 workers, 120 s per SAT call; hard cases go to resolve.py
cd "$(dirname "$0")/.."
ulimit -v 3000000
HEESCH_LIMIT=120 nice -n 15 python3 py/census.py 12 4 | grep --line-buffered -E "DONE|000/"
python3 py/summarize.py 7 8 9 10 11 12 > results/census/summary.jsonl
echo QUEUE2_DONE
