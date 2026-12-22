#!/usr/bin/env bash
# exploratory 9a check: number of hole-free 1-coronas (k = 2 builds the 1-level CNF) -> results/core/count_n1.jsonl
cd "$(dirname "$0")/.." || exit 1
export HEESCH_GRID=hex GANAK_LIMIT=1800
touch results/core/done_n1.txt
one() { set -- $1; nice python3 py/count_ganak.py results/core/count_n1.jsonl "$1" "$2" "$3" >> results/core/run_n1.log 2>&1 || echo "{\"n\": $1, \"s\": \"$2\", \"k\": $3, \"complete\": false}" >> results/core/count_n1.jsonl; echo "$*" >> results/core/done_n1.txt; }
export -f one
grep -vxF -f results/core/done_n1.txt results/core/jobs_n1.txt | xargs -P "${1:-2}" -I{} bash -c 'one "{}"'
echo ALLDONE >> results/core/run_n1.log
