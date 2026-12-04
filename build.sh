#!/usr/bin/env bash
# Build one state's road file.  Usage: ./build.sh VA virginia
# Output: out/VA.sqlite.gz
set -euo pipefail
cd "$(dirname "$0")"
CODE="$1"; NAME="$2"
PY="${PY:-$( [ -x .venv/bin/python ] && echo .venv/bin/python || echo python3 )}"
mkdir -p raw out
SRC="raw/$NAME.osm.pbf"
# Geofabrik's free server turns away busy GitHub runners now and then: wait a random
# moment first (spreads parallel jobs out), then retry patiently. A state that still
# fails is simply retried by the next daily run.
if [ ! -f "$SRC" ]; then
  sleep $((RANDOM % 90))
  URL="https://download.geofabrik.de/north-america/us/$NAME-latest.osm.pbf"
  curl -fL --retry 8 --retry-delay 60 --retry-all-errors --connect-timeout 30 -o "$SRC.part" "$URL" \
    || { echo "ERROR: Geofabrik refused $NAME (will retry on the next daily run)"; exit 1; }
  mv "$SRC.part" "$SRC"
fi
osmium tags-filter "$SRC" \
  w/highway=motorway,trunk,primary,secondary,tertiary,unclassified,residential,living_street,motorway_link,trunk_link,primary_link,secondary_link,tertiary_link \
  -o "raw/$CODE-roads.osm.pbf" --overwrite --no-progress
# Official state DOT speed limits, where the state publishes them (skipped otherwise).
# If the DOT server is down, build from OpenStreetMap alone rather than fail.
rm -f "raw/dot_$CODE.json"
"$PY" dot_sources.py "$CODE" "raw/dot_$CODE.json" || echo "WARNING: $CODE DOT download failed; using OpenStreetMap only"
"$PY" build_state.py "raw/$CODE-roads.osm.pbf" "out/$CODE.sqlite" "$CODE" "raw/dot_$CODE.json"
# Known fixed speed cameras plus license plate readers (ALPR; cameras.py keeps Flock's).
osmium tags-filter "$SRC" n/highway=speed_camera n/surveillance:type=ALPR \
  -o "raw/$CODE-cams.osm.pbf" --overwrite --no-progress
"$PY" cameras.py "$CODE" "raw/$CODE-cams.osm.pbf" "out/$CODE.sqlite" || echo "WARNING: $CODE cameras failed; road file has none"
# When this file was built and its schema (the daily planner uses both to pick states).
"$PY" -c "import sqlite3,sys,json; m=dict(sqlite3.connect(sys.argv[1]).execute('SELECT key,value FROM meta')); print(json.dumps({'built':m.get('built_utc',''),'schema':int(m.get('schema',0))}))" \
  "out/$CODE.sqlite" > "out/$CODE.meta"
gzip -9 -f "out/$CODE.sqlite"
ls -lh "out/$CODE.sqlite.gz"
