#!/usr/bin/env bash
# usage: core_run.sh P  — runs results/core/jobs.txt (core/block jobs), resumable via results/core/done.txt
cd "$(dirname "$0")/.." || exit 1
P=${1:-3}
export HEESCH_GRID=hex CORE_TMP=${CORE_TMP:-/tmp}
touch results/core/done.txt
one() {
  set -- $1
  kind=$1; sol=$2; n=$3; s=$4; k=$5
  if [ "$kind" = core ]; then nice python3 py/core_geom.py results/core/core.jsonl "$sol" "$n" "$s" "$k" >> results/core/run.log 2>&1
  else nice python3 py/block_dir.py results/core/block.jsonl "$n" "$s" "$k" 20 >> results/core/run.log 2>&1; fi
  echo "$kind $sol $n $s $k" >> results/core/done.txt
}
export -f one
grep -vxF -f results/core/done.txt results/core/jobs.txt | tr ' ' '\t' | sed 's/\t/ /g' | xargs -P "$P" -I{} bash -c 'one "{}"'
echo ALLDONE >> results/core/run.log
