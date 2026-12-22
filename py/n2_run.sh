#!/usr/bin/env bash
# exploratory 9a: number of hole-free 2-coronas (count_ganak.py with k = 3 builds the 2-level CNF) -> results/core/count_n2.jsonl
cd "$(dirname "$0")/.." || exit 1
export HEESCH_GRID=hex GANAK_LIMIT=1800
touch results/core/done_n2.txt
one() { set -- $1; nice python3 py/count_ganak.py results/core/count_n2.jsonl "$1" "$2" "$3" >> results/core/run_n2.log 2>&1 || echo "{\"n\": $1, \"s\": \"$2\", \"k\": $3, \"complete\": false}" >> results/core/count_n2.jsonl; echo "$*" >> results/core/done_n2.txt; }
export -f one
grep -vxF -f results/core/done_n2.txt results/core/jobs_n2.txt | xargs -P "${1:-2}" -I{} bash -c 'one "{}"'
echo ALLDONE >> results/core/run_n2.log
