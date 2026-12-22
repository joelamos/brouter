#!/bin/bash
# Download the dated extracts and build elevation tiles with BRouter's own converter.
# The elevation source is the public Terrain Tiles data set (1 arc second, SRTM format).
# usage: fetch_data.sh <brouter-all.jar> <data dir>
set -e
JAR=$(realpath "$1"); mkdir -p "$2/srtm1_bef" && cd "$2"
for path in europe/germany north-america/us/new-hampshire north-america/us/utah; do
  file=$(basename $path)-261221.osm.pbf
  [ -f $file ] && continue
  curl -sSfL --retry 5 -C - -o $file https://download.geofabrik.de/$path-261221.osm.pbf
  curl -sSfL https://download.geofabrik.de/$path-261221.osm.pbf.md5 | awk -v f=$file '{print $1 "  " f}' | md5sum -c -
done

mkdir -p hgt
tiles() { # lat from, lat to, lon from, lon to
  for lat in $(seq $1 $2); do for lon in $(seq -- $3 $4); do
    [ $lon -lt 0 ] && printf "N%02dW%03d\n" $lat $((-lon)) || printf "N%02dE%03d\n" $lat $lon
  done; done
}
(tiles 47 55 5 15; tiles 42 45 -73 -71; tiles 36 42 -115 -109) |
  xargs -P 8 -I{} sh -c 't={}; curl -sSf --retry 5 https://s3.amazonaws.com/elevation-tiles-prod/skadi/${t%????}/$t.hgt.gz | gunzip > hgt/$t.hgt || echo "no tile $t"' # some are open sea
find hgt -size 0 -delete
ls hgt | wc -l
for tile in 38_01 39_01 40_01 38_02 39_02 40_02 38_03 39_03 40_03 22_03 22_04 14_04 14_05 15_04 15_05; do
  java -Xmx5g -cp "$JAR" btools.mapcreator.ElevationRasterTileConverter srtm_$tile hgt srtm1_bef 1
done
rm -rf hgt
ls -l . srtm1_bef
