#!/bin/bash
# Prereg 5: g1/g on hex n=8,9 and H5' (witness_k P=1) on n=8,9; n=10 after its census (queue_hex.sh).
cd "$(dirname "$0")/.."
ulimit -v 4000000
export HEESCH_GRID=hex
nice -n 5 python3 py/prereg5.py g1 8 4
nice -n 5 python3 py/prereg5.py g1 9 4
nice -n 5 python3 py/witness_k.py 1 8 4 20
nice -n 5 python3 py/witness_k.py 1 9 4 20
until grep -q QUEUE_DONE results/queue_hex.log; do sleep 60; done
nice -n 5 python3 py/prereg5.py g1 10 8
echo Q5_DONE
