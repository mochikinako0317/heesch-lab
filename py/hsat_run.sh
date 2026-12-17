#!/bin/bash
# Classify all free n-hexes with heesch-sat (filter for Hc >= 3 candidates; re-checked by census.classify).
# heesch-sat off-by-one: at -maxlevel L every shape with Hh >= L-1 is reported "!" (with anisohedral tilers);
# L = 4 gives Hh <= 2 exactly; L = 3 (faster, 1/4 memory) gives Hh <= 1 exactly and needs hsat_stage2.sh.
# heesch-sat's memory grows over a long input (a 5000-shape chunk passed 2.5 GB, its 250-shape pieces peak at
# 0.14-0.64 GB), so each 5000-shape chunk without output is run as 250-shape pieces, 1.5 GB each.
# usage: py/hsat_run.sh n procs     -> results/hsat/hex_n<n>/chunk_*.out ; failed pieces in failed.txt
set -u
n=$1; P=$2; L=${HSAT_LEVEL:-4}   # HSAT_LEVEL=3: two-stage mode, "!" shapes go to hsat_stage2.sh
B=$(cd "$(dirname "$0")/.." && pwd); D=$B/results/hsat/hex_n$n; mkdir -p $D
[ -f $D/all.txt ] || { $B/external/heesch-sat/bin/gen -hex -size $n -free -o $D/all.txt.tmp && mv $D/all.txt.tmp $D/all.txt; }
[ -f $D/chunk_aaaa ] || split -l 5000 -a 4 $D/all.txt $D/chunk_
for c in $D/chunk_????; do
  [ -s $c.out ] || [ -f ${c}P_aa ] || split -l 250 -a 2 $c ${c}P_
done
one() {
  c=$1; [ -s $c.out ] && return
  while [ $(awk '/MemAvailable/{print int($2/1024)}' /proc/meminfo) -lt 4500 ]; do sleep 20; done
  ( ulimit -v 1500000; nice -n 10 timeout 7200 $B/external/heesch-sat/bin/sat -isohedral -maxlevel $L $c -o $c.out.tmp ) \
    && mv $c.out.tmp $c.out || { rm -f $c.out.tmp; echo "$c rc=$?" >> $(dirname $c)/failed.txt; }
}
export -f one; export B L
find $D -maxdepth 1 -name "chunk_????P_??" | sort | xargs -P $P -I{} bash -c 'one {}' || exit 1
echo DONE n=$n
