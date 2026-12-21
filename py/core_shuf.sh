#!/usr/bin/env bash
# usage: core_shuf.sh P — exploratory 8a: Kissat cores on shuffled copies (results/core/jobs_shuf.txt)
cd "$(dirname "$0")/.." || exit 1
export HEESCH_GRID=hex CORE_TMP=${CORE_TMP:-/tmp}
touch results/core/done_shuf.txt
one() { set -- $1; CORE_SHUFFLE=$1 nice python3 py/core_geom.py results/core/core_shuf.jsonl kissat "$2" "$3" "$4" >> results/core/run_shuf.log 2>&1; echo "$*" >> results/core/done_shuf.txt; }
export -f one
grep -vxF -f results/core/done_shuf.txt results/core/jobs_shuf.txt | xargs -P "${1:-2}" -I{} bash -c 'one "{}"'
echo ALLDONE >> results/core/run_shuf.log
