#!/usr/bin/env bash
# prereg 10: Hc = 2 shapes at k = 3 — cores (core_hc2.jsonl) and Ganak N1/N2 (count_hc2_n1/n2.jsonl)
cd "$(dirname "$0")/.." || exit 1
export HEESCH_GRID=hex CORE_TMP=${CORE_TMP:-/tmp} GANAK_LIMIT=1800
touch results/core/done_hc2.txt
one() {
  set -- $1; kind=$1; sol=$2; n=$3; s=$4; k=$5
  case $kind in
    core) nice python3 py/core_geom.py results/core/core_hc2.jsonl "$sol" "$n" "$s" "$k" >> results/core/run_hc2.log 2>&1 ;;
    n1|n2) nice python3 py/count_ganak.py results/core/count_hc2_$kind.jsonl "$n" "$s" "$k" >> results/core/run_hc2.log 2>&1 || echo "{\"n\": $n, \"s\": \"$s\", \"k\": $k, \"complete\": false}" >> results/core/count_hc2_$kind.jsonl ;;
  esac
  echo "$kind $sol $n $s $k" >> results/core/done_hc2.txt
}
export -f one
grep -vxF -f results/core/done_hc2.txt results/core/jobs_hc2.txt | xargs -P "${1:-2}" -I{} bash -c 'one "{}"'
echo ALLDONE >> results/core/run_hc2.log
