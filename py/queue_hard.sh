#!/bin/bash
cd "$(dirname "$0")/.."
until grep -q QUEUE11_DONE results/queue_hex11.log; do sleep 60; done
ulimit -v 6000000
HEESCH_GRID=hex nice -n 5 python3 py/bench_final.py export_hard /tmp/claude-1000/s/502291147075/scratchpad/hardcnf && BENCH_OUT=results/bench/hard.jsonl nice -n 5 python3 py/bench_final.py run /tmp/claude-1000/s/502291147075/scratchpad/hardcnf 2 1800 kissat ae-kissat-mab cadical cryptominisat5
echo HARD_DONE
