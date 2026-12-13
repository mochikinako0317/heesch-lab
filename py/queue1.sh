#!/bin/bash
# census n=10..12, 4 workers, nice 15, 3 GB virtual per process
cd "$(dirname "$0")/.."
ulimit -v 3000000
for n in 10 11 12; do nice -n 15 python3 py/census.py $n 4 | grep -E "DONE|000/" ; done
python3 py/summarize.py 7 8 9 10 11 12 > results/census/summary.jsonl
echo QUEUE1_DONE
