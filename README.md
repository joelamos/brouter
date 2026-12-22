# Semicolon lists in route relations: evidence

Scripts, workflows and results for the branch [`multi-value-routes`](https://github.com/joelamos/brouter/tree/multi-value-routes). They compare upstream BRouter at `ddceb13` with commit {HEAD} built on top of it.

- [What the change does to one route](#one-route)
- [Map data](#map-data): what changes in the segments, and how that compares with separate relations
- [Routes](#routes)
- [Build time, memory, size and routing time](#cost)
- [Tests](#tests)
- [What this doesn't cover](#limits)
- [How to repeat it](#repeat)

Everything ran on GitHub's standard runners: {RUNS}.

## <a name="one-route"></a>One route

The Concord – Lake Sunapee Rail Trail ([relation 7300836](https://www.openstreetmap.org/relation/7300836)) has `route=foot;bicycle` and `network=rcn;rwn` in the extract. This is the stretch from Contoocook to Concord with the `trekking` profile:

| Upstream | With the change |
| --- | --- |
| ![Route on Bog Road beside the trail](images/upstream.png) | ![Route on the trail](images/patched.png) |
| 4.5 km, 0.7 km of it on a signed cycle route, cost 6,580 | 3.9 km, all on the trail, cost 3,963 |

## <a name="map-data"></a>Map data

Segments were built with the commands and memory settings of `misc/scripts/mapcreation/process_pbf_planet.sh`, with elevation. Two builds of the same version are byte-identical apart from the 8-byte build time in each file, so every other difference comes from the change.

To check the result, `separate_relations.py` copies the extract and replaces each relation that has a list with one relation per route type, the way a mapper would split it. Its rule comes from the OSM tagging conventions, not from BRouter's code. Upstream then builds segments from that copy.

{DATA_TABLE}

## <a name="routes"></a>Routes

{ROUTES}

## <a name="cost"></a>Build time, memory, size and routing time

{COST}

## <a name="tests"></a>Tests

`./gradlew build fatJar`, the project's own CI command, with all modules including the Android app, checkstyle, PMD and Android lint:

| | Tests | Skipped | Failed |
| --- | ---: | ---: | ---: |
| Upstream | 82 | 1 | 0 |
| With the change | 86 | 1 | 0 |

On upstream code, three of the four new tests fail. The fourth, `singleValues`, passes, because it describes what must not change.

## <a name="limits"></a>What this doesn't cover

- A planet build. The largest area is Germany.
- The database pseudo-tags (`estimated_noise_class` and so on), which need a PostGIS import. They don't read relations.

## <a name="repeat"></a>How to repeat it

The workflows in `.github/workflows` hold every command. A change to `.github/run/evidence` or `.github/run/routes` starts them. To run one area by hand, put `upstream.jar` and `patched.jar` (from `./gradlew fatJar`), a checkout of upstream in `src/` and this branch in `ev/` into one folder, with Java 17 and GNU `time`:

```sh
python3 -m venv venv && venv/bin/pip install osmium==4.4.0
mkdir -p classes results && javac -cp upstream.jar -d classes ev/scripts/*.java
ev/scripts/fetch_data.sh upstream.jar data
ev/scripts/run_area.sh new-hampshire 1
```

`run_area.sh` leaves the segments in `work/`. The route comparison then is:

```sh
python3 ev/scripts/compare_routes.py patched.jar src/misc/profiles2 work/trails.json work/upstream-1/segments work/patched-1/segments part.json 200
python3 ev/scripts/summarize_routes.py routes.json part.json
```

## Licence of the data

The files in `results/` and `images/` contain data derived from [OpenStreetMap](https://www.openstreetmap.org/copyright), © OpenStreetMap contributors, available under the [Open Database License 1.0](https://opendatacommons.org/licenses/odbl/1-0/). The extracts are from [Geofabrik](https://download.geofabrik.de/) (21 December 2026). Elevation is from [Terrain Tiles](https://registry.opendata.aws/terrain-tiles/).
