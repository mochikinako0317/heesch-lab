#!/bin/bash
# Retry chunks that crashed in hsat_run.sh (bad_alloc): split into 250-shape pieces, run serially with 7 GB;
# pieces that still crash are run shape by shape; shapes that still crash go to crash.txt (re-checked by
# hsat_confirm.py with our own classifier).   usage: py/hsat_retry.sh n
set -u
n=$1; B=$(cd "$(dirname "$0")/.." && pwd); D=$B/results/hsat/hex_n$n; S=$B/external/heesch-sat/bin/sat
run() {  # $1 input file -> $1.out ; returns rc
  while [ $(awk '/MemAvailable/{print int($2/1024)}' /proc/meminfo) -lt 8500 ]; do sleep 30; done
  ( ulimit -v 7000000; nice -n 10 timeout 7200 $S -isohedral -maxlevel 4 $1 -o $1.out.tmp ) && mv $1.out.tmp $1.out
}
[ -f $D/failed.txt ] || exit 0
for c in $(awk '{print $1}' $D/failed.txt); do
  [ -f $c.retried ] && continue; [ -s $c.out ] && continue
  split -l 250 -a 3 $c ${c}P_
  for p in ${c}P_???; do
    [ -s $p.out ] && continue
    run $p && continue
    rm -f $p.out.tmp; i=0
    while IFS= read -r line; do
      i=$((i+1)); q=${p}L$(printf %03d $i); echo "$line" > $q
      run $q || { echo "$line" >> $D/crash.txt; rm -f $q.out.tmp; }
    done < $p
  done
  touch $c.retried
done
echo RETRY_DONE n=$n
