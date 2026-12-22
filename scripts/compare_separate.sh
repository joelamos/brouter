#!/bin/bash
# Compare the way tags and segments of one area with those from separate relations.
# Expects the same folder as run_area.sh.
# usage: compare_separate.sh <area>
set -eo pipefail
S=$PWD/ev/scripts P=$PWD/src/misc/profiles2 W=$PWD/work R=$PWD/results
PBF=$PWD/data/$1-261221.osm.pbf
mkdir -p "$W"
exec > >(tee "$R/log.txt") 2>&1
venv/bin/python "$S/separate_relations.py" "$PBF" "$W/separate.osm.pbf"
export DUMP_CLASSES=$PWD/classes

build() { # name, jar, extract
  "$S/build_segments.sh" "$PWD/$2.jar" "$P" "$3" "$PWD/data/srtm1_bef" "$W/$1" | sed "s/^/$1 /"
}
build upstream upstream "$PBF"
build patched patched "$PBF"
build separate upstream "$W/separate.osm.pbf"

echo "== way tags"
venv/bin/python "$S/compare_ways.py" "$PBF" "$W"/{upstream,patched,separate}/ways.tsv | tee "$R/ways.txt"
echo "== segments, upstream vs patched"
python3 "$S/compare_segments.py" "$W/upstream/segments" "$W/patched/segments" | tee "$R/segments.txt"
echo "== segments, patched vs upstream with separate relations"
python3 "$S/compare_segments.py" "$W/patched/segments" "$W/separate/segments" | tee "$R/segments-separate.txt"
