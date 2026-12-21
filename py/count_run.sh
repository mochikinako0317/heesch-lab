#!/usr/bin/env bash
# usage: count_run.sh P — prereg 9 counts (results/core/jobs_count.txt -> results/core/count.jsonl)
cd "$(dirname "$0")/.." || exit 1
export HEESCH_GRID=hex
touch results/core/done_count.txt
one() { set -- $1; nice python3 py/count_inner.py results/core/count.jsonl "$1" "$2" "$3" "$4" 50000 1800 >> results/core/run_count.log 2>&1; echo "$*" >> results/core/done_count.txt; }
export -f one
grep -vxF -f results/core/done_count.txt results/core/jobs_count.txt | xargs -P "${1:-1}" -I{} bash -c 'one "{}"'
echo ALLDONE >> results/core/run_count.log
