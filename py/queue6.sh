#!/bin/bash
cd "$(dirname "$0")/.."
until grep -q QUEUE11_DONE results/queue_hex11.log; do sleep 60; done
ulimit -v 5000000
HEESCH_GRID=hex nice -n 5 python3 py/prereg6.py run 6
echo Q6_DONE
