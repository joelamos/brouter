#!/bin/bash
# Build rd5 segments from an extract with the commands and memory settings of
# misc/scripts/mapcreation/process_pbf_planet.sh. What differs: the extract is given, so
# there is no update step or upload; the database pseudo-tags are left out; and
# avoidMapPolling skips the wait for a planet file that is still growing.
# With DUMP_CLASSES=<dir with DumpWays.class> it also saves the tags of every way after
# the relation merge step.
# usage: build_segments.sh <brouter-all.jar> <profiles2 dir> <extract.osm.pbf> <elevation dir> <output dir>
set -eo pipefail
[ $# = 5 ] || { echo "expected 5 arguments"; exit 2; }
JAR=$1 PROFILES=$2 PBF=$3 SRTM=$4 OUT=$5
JAVA="java -Xmx6144M -Xms6144M -Xmn256M -cp $JAR"
rm -rf "$OUT" && mkdir -p "$OUT"/{nodetiles,waytiles,waytiles55,nodes55,unodes55,segments} && cd "$OUT"

step() { # name, command...
  local name=$1; shift
  /usr/bin/time -f "%e %M" -o "$name.time" "$@" > "$name.log" 2>&1 || { tail -30 "$name.log"; exit 1; }
  # largest heap that was still in use after a collection
  local heap=$(grep -o -- '->[0-9]*M(' "$name.gc" | tr -dc '0-9\n' | sort -n | tail -1)
  tail -1 "$name.time" | awk -v n=$name -v h="$heap" '{printf "%s %.1f s, %.0f MB resident, %s MB heap after GC\n", n, $1, $2/1024, h}'
}
step OsmFastCutter $JAVA -Xlog:gc:file=OsmFastCutter.gc -Ddeletetmpfiles=true -DuseDenseMaps=true -DavoidMapPolling=true btools.util.StackSampler btools.mapcreator.OsmFastCutter "$PROFILES/lookups.dat" nodetiles waytiles nodes55 waytiles55 bordernids.dat relations.dat restrictions.dat "$PROFILES/all.brf" "$PROFILES/trekking.brf" "$PROFILES/softaccess.brf" "$PBF"
if [ -n "$DUMP_CLASSES" ]; then
  java -cp "$JAR:$DUMP_CLASSES" DumpWays "$PROFILES/lookups.dat" waytiles55 | LC_ALL=C sort -u -S 2G > ways.tsv
fi
step PosUnifier $JAVA -Xlog:gc:file=PosUnifier.gc -Ddeletetmpfiles=true -DuseDenseMaps=true btools.util.StackSampler btools.mapcreator.PosUnifier nodes55 unodes55 bordernids.dat bordernodes.dat "$SRTM" no-fallback
step WayLinker $JAVA -Xlog:gc:file=WayLinker.gc -DuseDenseMaps=true -DskipEncodingCheck=true btools.util.StackSampler btools.mapcreator.WayLinker unodes55 waytiles55 bordernodes.dat restrictions.dat "$PROFILES/lookups.dat" "$PROFILES/all.brf" segments rd5
echo "segments $(ls segments | wc -l) files, $(cat segments/*.rd5 | wc -c) bytes"
rm -rf nodetiles waytiles waytiles55 nodes55 unodes55 restrictions restrictions55 bordern*
