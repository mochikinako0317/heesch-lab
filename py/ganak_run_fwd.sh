#!/usr/bin/env bash
# forward worker that re-checks done list per job (pairs with ganak_run_rev.sh)
cd "$(dirname "$0")/.." || exit 1
export HEESCH_GRID=hex
while read -r n s k; do
  grep -qxF "$n $s $k" results/core/done_ganak.txt && continue
  grep -qF "\"s\": \"$s\"" results/core/count.jsonl 2>/dev/null && continue
  pgrep -u "$USER" -x python3 -a | grep -qF "count_ganak.py results/core/count.jsonl $n $s" && continue
  nice python3 py/count_ganak.py results/core/count.jsonl "$n" "$s" "$k" >> results/core/run_ganak.log 2>&1 || echo "{\"n\": $n, \"s\": \"$s\", \"k\": $k, \"complete\": false}" >> results/core/count.jsonl
  echo "$n $s $k" >> results/core/done_ganak.txt
done < <(cut -d' ' -f1-3 results/core/jobs_count.txt )
echo FWDDONE >> results/core/run_ganak.log
