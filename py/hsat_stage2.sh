#!/bin/bash
# Stage 2 of the two-stage filter: rerun every "!" shape from stage 1 (any maxlevel) with -maxlevel 4.
# At -maxlevel 3, heesch-sat's off-by-one reports every Hh >= 2 shape (and anisohedral tilers) as "!";
# at -maxlevel 4 the Hh = 2 ones become exact and only Hh >= 3 (+ tilers) stay "!".
# 50-shape pieces, 4 GB, P parallel; failures shape by shape at 7 GB; still failing -> crash.txt.
# usage: py/hsat_stage2.sh n procs   -> results/hsat/hex_n<n>/stage2/*.out
set -u
n=$1; P=$2; B=$(cd "$(dirname "$0")/.." && pwd); D=$B/results/hsat/hex_n$n; T=$D/stage2; S=$B/external/heesch-sat/bin/sat
mkdir -p $T
if [ ! -f $T/in.txt ]; then
  find $D -maxdepth 1 -name "chunk_*.out" | sort | xargs cat | awk 'NR%2==1{s=$0} NR%2==0 && $1=="!"{sub(/^H /,"H? ",s); print s}' > $T/in.txt
  split -l 50 -a 4 $T/in.txt $T/q_
fi
echo "stage2 n=$n shapes $(wc -l < $T/in.txt)"
two() {
  q=$1; [ -s $q.out ] && return
  while [ $(awk '/MemAvailable/{print int($2/1024)}' /proc/meminfo) -lt 6000 ]; do sleep 20; done
  ( ulimit -v 4000000; nice -n 10 timeout 7200 $S -isohedral -maxlevel 4 $q -o $q.out.tmp ) && mv $q.out.tmp $q.out \
    || { rm -f $q.out.tmp; echo $q >> $(dirname $q)/failed.txt; }
}
export -f two; export S
ls $T/q_???? | xargs -P $P -I{} bash -c 'two {}'
if [ -f $T/failed.txt ]; then
  for q in $(sort -u $T/failed.txt); do
    [ -s $q.out ] && continue; i=0
    while IFS= read -r line; do
      i=$((i+1)); r=${q}L$(printf %03d $i); [ -s $r.out ] && continue; echo "$line" > $r
      while [ $(awk '/MemAvailable/{print int($2/1024)}' /proc/meminfo) -lt 8500 ]; do sleep 30; done
      ( ulimit -v 7000000; nice -n 10 timeout 3600 $S -isohedral -maxlevel 4 $r -o $r.out.tmp ) && mv $r.out.tmp $r.out \
        || { rm -f $r.out.tmp; echo "$line" >> $D/crash.txt; }
    done < $q
  done
fi
echo STAGE2_DONE n=$n
