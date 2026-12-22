#!/bin/bash
# Time the merge step alone on a real relation file, alternating upstream and patched.
# usage: bench_merger.sh <upstream.jar> <patched.jar> <profiles2 dir> <relations.dat> <classes dir>
set -e
for round in 1 2 3 4 5 6; do
  order="upstream patched"; [ $((round % 2)) = 0 ] && order="patched upstream"
  for side in $order; do
    jar=$1; [ $side = patched ] && jar=$2
    java -Xmx4096M -Xms4096M -cp "$jar:$5" BenchMerger "$4" "$3" | sed "s/^/$side /"
  done
done
