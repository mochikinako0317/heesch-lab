#!/bin/bash
cd "$(dirname "$0")/.."

ulimit -v 5000000
HEESCH_GRID=hex nice -n 5 python3 py/prereg6.py run 6
echo Q6_DONE
