#!/usr/bin/env bash
# usage: ganak_run.sh P — prereg 9 (amended) exact counts -> results/core/count.jsonl (timeouts logged in run_ganak.log)
cd "$(dirname "$0")/.." || exit 1
export HEESCH_GRID=hex
touch results/core/done_ganak.txt
one() { set -- $1; nice python3 py/count_ganak.py results/core/count.jsonl "$1" "$2" "$3" >> results/core/run_ganak.log 2>&1 || echo "{\"n\": $1, \"s\": \"$2\", \"k\": $3, \"complete\": false, \"rc\": $?}" >> results/core/count.jsonl; echo "$*" >> results/core/done_ganak.txt; }
export -f one
cut -d' ' -f1-3 results/core/jobs_count.txt | grep -vxF -f results/core/done_ganak.txt | xargs -P "${1:-1}" -I{} bash -c 'one "{}"'
echo ALLDONE >> results/core/run_ganak.log
