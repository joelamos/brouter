#!/bin/bash
# Everything that is measured for one area. Expects upstream.jar, patched.jar, data/,
# classes/, src/ (the upstream checkout) and venv/ in the current folder.
# usage: run_area.sh <area> <runner number>
set -eo pipefail
AREA=$1 RUNNER=$2
S=$PWD/ev/scripts P=$PWD/src/misc/profiles2 W=$PWD/work R=$PWD/results
PBF=$PWD/data/$AREA-261221.osm.pbf
PAIRS=3; ORDINARY=200
[ $AREA = germany ] && ORDINARY=1500
mkdir -p "$W"
exec > >(tee "$R/log.txt") 2>&1

build() { # name, jar, extract
  "$S/build_segments.sh" "$PWD/$2.jar" "$P" "$3" "$PWD/data/srtm1_bef" "$W/$1" | sed "s/^/$1 /"
}

echo "== timed builds, alternating the order"
cat "$PBF" data/srtm1_bef/* > /dev/null
for pair in $(seq $PAIRS); do
  order="upstream patched"; [ $(((pair + RUNNER) % 2)) = 0 ] && order="patched upstream"
  for side in $order; do
    build $side-$pair $side "$PBF" | tee -a "$R/builds.txt"
    if [ $pair -gt 1 ]; then # keep the first pair, compare the others with it
      python3 "$S/compare_segments.py" "$W/$side-1/segments" "$W/$side-$pair/segments" | awk -v n=$side-$pair '{c[$2]++} END {for (k in c) print n, "vs first build:", c[k], "files", k}'
      rm -rf "$W/$side-$pair"
    fi
  done
done

echo "== merge step alone"
"$S/bench_merger.sh" upstream.jar patched.jar "$P" "$W/upstream-1/relations.dat" classes > "$R/merger.txt"
python3 - "$R/merger.txt" <<'P'
import statistics, sys
t = {"upstream": [], "patched": []}
for line in open(sys.argv[1]):
    side, ms = line.split(); t[side].append(float(ms))
for side, v in t.items():
    q = statistics.quantiles(v, n=20)
    print(f"{side} {len(v)} runs, median {statistics.median(v):.1f} ms, 5-95% {q[0]:.1f}-{q[-1]:.1f}")
P

echo "== segments, upstream vs patched"
python3 "$S/compare_segments.py" "$W/upstream-1/segments" "$W/patched-1/segments" | tee "$R/segments.txt"
venv/bin/python "$S/trails.py" "$PBF" "$W/trails.json"

if [ "$RUNNER" = 1 ]; then
  echo "== way tags and segments against separate relations"
  venv/bin/python "$S/separate_relations.py" "$PBF" "$W/separate.osm.pbf"
  export DUMP_CLASSES=$PWD/classes
  build upstream-ways upstream "$PBF"
  build patched-ways patched "$PBF"
  build separate-ways upstream "$W/separate.osm.pbf"
  venv/bin/python "$S/compare_ways.py" "$PBF" "$W"/{upstream,patched,separate}-ways/ways.tsv | tee "$R/ways.txt"
  python3 "$S/compare_segments.py" "$W/patched-1/segments" "$W/separate-ways/segments" | tee "$R/segments-separate.txt"

  echo "== routes"
  python3 "$S/compare_routes.py" patched.jar "$P" "$W/trails.json" "$W/upstream-1/segments" "$W/patched-1/segments" "$R/routes.json" $ORDINARY | tee "$R/routes.txt"
else
  python3 "$S/compare_routes.py" patched.jar "$P" "$W/trails.json" "$W/upstream-1/segments" "$W/patched-1/segments" "$W/routes.json" 400 | tee "$R/routes.txt"
  cp "$W/routes.json" "$R/"
fi

echo "== routing time"
python3 "$S/bench_routes.py" patched.jar "$P" "$R/routes.json" "$W/upstream-1/segments" "$W/patched-1/segments" "$R/route-times.json" | tee "$R/route-times.txt"
cp "$W/trails.json" "$R/"
mkdir -p "$R/logs"; for d in upstream-1 patched-1; do mkdir "$R/logs/$d"; cp "$W/$d"/*.{log,gc,time} "$R/logs/$d/"; done
