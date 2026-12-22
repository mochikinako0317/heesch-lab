#!/usr/bin/env bash
# second worker for ganak_run.sh, walking the job list from the end (duplicates at the meeting point are dropped in eval)
cd "$(dirname "$0")/.." || exit 1
export HEESCH_GRID=hex
while read -r n s k; do
  grep -qxF "$n $s $k" results/core/done_ganak.txt && continue
  grep -qF "\"s\": \"$s\"" results/core/count.jsonl 2>/dev/null && continue
  pgrep -u "$USER" -x python3 -a | grep -qF "count_ganak.py results/core/count.jsonl $n $s" && break
  nice python3 py/count_ganak.py results/core/count.jsonl "$n" "$s" "$k" >> results/core/run_ganak.log 2>&1 || echo "{\"n\": $n, \"s\": \"$s\", \"k\": $k, \"complete\": false}" >> results/core/count.jsonl
  echo "$n $s $k" >> results/core/done_ganak.txt
done < <(cut -d' ' -f1-3 results/core/jobs_count.txt | tac)
echo REVDONE >> results/core/run_ganak.log
