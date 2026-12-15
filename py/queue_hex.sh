#!/bin/bash
# Polyhex census n = 8..10 with the CNF engine (glucose4), then summary vs Kaplan Table 3/4.
cd "$(dirname "$0")/.."
ulimit -v 4000000
for n in 8 9 10; do
  HEESCH_GRID=hex HEESCH_ENGINE=cnf HEESCH_LIMIT=600 nice -n 5 python3 py/census.py $n 10 6
  HEESCH_GRID=hex python3 py/summarize.py $n
done
echo QUEUE_DONE
