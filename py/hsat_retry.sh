#!/bin/bash
# Retry pieces that failed in hsat_run.sh.
# stage 1: whole piece with 4 GB, 3 in parallel (waits for 6 GB free);
# stage 2: pieces still failing, shape by shape with 7 GB, serially (waits for 8.5 GB free);
# shapes that still fail go to crash.txt (re-checked by hsat_confirm.py with our own classifier).
# usage: py/hsat_retry.sh n
set -u
n=$1; B=$(cd "$(dirname "$0")/.." && pwd); D=$B/results/hsat/hex_n$n; S=$B/external/heesch-sat/bin/sat
[ -f $D/failed.txt ] || { echo RETRY_DONE n=$n; exit 0; }
big() {
  p=$1; [ -s $p.out ] && return
  while [ $(awk '/MemAvailable/{print int($2/1024)}' /proc/meminfo) -lt 6000 ]; do sleep 20; done
  ( ulimit -v 4000000; nice -n 10 timeout 7200 $S -isohedral -maxlevel 4 $p -o $p.out.tmp ) && mv $p.out.tmp $p.out \
    || { rm -f $p.out.tmp; echo $p >> $(dirname $p)/failed2.txt; }
}
export -f big; export S
awk '{print $1}' $D/failed.txt | sort -u | xargs -P 3 -I{} bash -c 'big {}'
[ -f $D/failed2.txt ] || { echo RETRY_DONE n=$n; exit 0; }
for p in $(sort -u $D/failed2.txt); do
  [ -s $p.out ] && continue; [ -f $p.retried ] && continue
  i=0
  while IFS= read -r line; do
    i=$((i+1)); q=${p}L$(printf %03d $i); [ -s $q.out ] && continue
    echo "$line" > $q
    while [ $(awk '/MemAvailable/{print int($2/1024)}' /proc/meminfo) -lt 8500 ]; do sleep 30; done
    ( ulimit -v 7000000; nice -n 10 timeout 3600 $S -isohedral -maxlevel 4 $q -o $q.out.tmp ) && mv $q.out.tmp $q.out \
      || { rm -f $q.out.tmp; echo "$line" >> $D/crash.txt; }
  done < $p
  touch $p.retried
done
echo RETRY_DONE n=$n
