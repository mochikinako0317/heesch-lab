#!/usr/bin/env bash
# T-0053: confirm the k = Hc (expected SAT) family members with Kissat (1 h limit) -> results/bench/sat_verify.jsonl
cd "$(dirname "$0")/.." || exit 1
export HEESCH_GRID=hex CORE_TMP=${CORE_TMP:-/tmp}
touch results/bench/done_satv.txt
one() { set -- $1; nice python3 py/core_geom.py results/bench/sat_verify.jsonl kissat "$1" "$2" "$3" >> results/bench/satv.log 2>&1; echo "$*" >> results/bench/done_satv.txt; }
export -f one
grep -vxF -f results/bench/done_satv.txt results/bench/jobs_satv.txt | xargs -P "${1:-3}" -I{} bash -c 'one "{}"'
echo ALLDONE >> results/bench/satv.log
