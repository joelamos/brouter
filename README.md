# Semicolon lists in route relations: evidence

Scripts, workflows and results for the branch [`multi-value-routes`](https://github.com/joelamos/brouter/tree/multi-value-routes). They compare upstream BRouter at `ddceb13` with commit [`895bbf2`](https://github.com/joelamos/brouter/commit/895bbf229534bc6e9c765b55fe1942326c2c63da) on top of it. The runs used `7bd35a2`, which has the same code and a different commit message.

- [What the change does to one route](#one-route)
- [Map data](#map-data): what changes in the segments, and how that compares with separate relations
- [Routes](#routes)
- [Build time, memory, size and routing time](#cost)
- [Tests](#tests)
- [What this doesn't cover](#limits)
- [How to repeat it](#repeat)

Everything ran on GitHub's standard runners: [builds, tests, tags and timing](https://github.com/joelamos/brouter/actions/runs/51057387599), and [routes](https://github.com/joelamos/brouter/actions/runs/51057387645). The files in `results/` come from these runs, except `search.txt` and `noise.txt`. Those and the maps were made on a Mac from the segments and routes of these runs.

## <a name="one-route"></a>One route

The Concord – Lake Sunapee Rail Trail ([relation 7300836](https://www.openstreetmap.org/relation/7300836)) has `route=foot;bicycle` and `network=rcn;rwn` in the extract. This is the stretch between Carter Hill Road and Fisherville Road in Concord, with the `trekking` profile:

| Upstream | With the change |
| --- | --- |
| ![Route on Bog Road beside the trail](images/upstream.png) | ![Route on the trail](images/patched.png) |
| 4.5 km, 0.7 km of it on a signed cycle route, cost 6,580 | 3.9 km, all on the trail, cost 3,963 |

## <a name="map-data"></a>Map data

Segments were built with the commands and memory settings of `misc/scripts/mapcreation/process_pbf_planet.sh`, with elevation from Terrain Tiles. Two builds of the same version are byte-identical apart from the 8-byte build time in each file, so every other difference comes from the change.

To check the result, `separate_relations.py` copies the extract and replaces each relation that has a list with one relation per route type, the way a mapper would split it. Its rule comes from the OSM wiki, and it shares no code with the change. Upstream then builds segments from that copy.

| Area | Ways | Changed | Changed, but in no relation with a list | Lost a tag | Differ from separate relations |
| --- | ---: | ---: | ---: | ---: | ---: |
| Germany | 16,927,461 | 740 | 0 | 0 | 0 |
| New Hampshire | 358,600 | 138 | 0 | 0 | 0 |
| Utah | 737,080 | 1,382 | 0 | 0 | 0 |

In all three areas, the segments with the change are byte-identical to those that upstream builds from separate relations, again apart from the build time. The logs are `results/separate-*.txt`. Most relations with lists change nothing, because they are bus and train routes, for which BRouter has no tags. Of the 26 walking and cycling relations with lists in Germany, three change nothing: Nordic walking routes whose `network` is the name of a park.

### Every list worldwide

`check_planet_lists.py` runs `RelationMerger` from both jars on every combination of `route` and `network` with a list that exists in OSM: 805 combinations from 5,937 relations of all route types, mostly buses ([list](results/planet-lists.tsv) from [QLever](https://qlever.dev/osm-planet), 22 December 2026; [result](results/planet-lists.txt)).

- Upstream finds a route tag for none of them. With the change, 1,050 relations get one.
- 319 of those have a network, but one of their routes counts as having none, like `mtb` in `hiking;mtb` + `lwn`.
- One relation differs from separate relations. It has a no-break space in `route`, which `trim()` keeps.

The same check on 20,605 made-up combinations finds no difference ([result](results/synthetic-lists.txt)).

## <a name="routes"></a>Routes

`compare_routes.py` asks a server with upstream segments and one with patched segments for the same routes, with `trekking` and `hiking-mountain`. There are three kinds of trip:

- **Along a trail:** between the two most distant ends of each connected stretch of a list relation.
- **Near a trail:** between random points within about 2 km of those ends, three trips per stretch.
- **Ordinary:** 5 to 60 km between random roads anywhere in the extract.

| Area | Trip | Profile | Routes | Identical | Same line, other tags or cost | Other line | Costlier |
| --- | --- | --- | ---: | ---: | ---: | ---: | ---: |
| Germany | Along a trail | `trekking` | 21 | 14 | 4 | 3 | 0 |
| Germany | Along a trail | `hiking-mountain` | 21 | 3 | 10 | 8 | 0 |
| Germany | Near a trail | `trekking` | 62 | 46 | 4 | 12 | 0 |
| Germany | Near a trail | `hiking-mountain` | 62 | 25 | 25 | 12 | 0 |
| Germany | Ordinary | `trekking` | 1,499 | 1,498 | 1 | 0 | 0 |
| Germany | Ordinary | `hiking-mountain` | 1,499 | 1,495 | 3 | 1 | 0 |
| New Hampshire | Along a trail | `trekking` | 28 | 21 | 4 | 3 | 0 |
| New Hampshire | Along a trail | `hiking-mountain` | 28 | 0 | 26 | 2 | 0 |
| New Hampshire | Near a trail | `trekking` | 84 | 74 | 3 | 7 | 0 |
| New Hampshire | Near a trail | `hiking-mountain` | 84 | 21 | 50 | 13 | 0 |
| New Hampshire | Ordinary | `trekking` | 200 | 197 | 0 | 3 | 0 |
| New Hampshire | Ordinary | `hiking-mountain` | 200 | 180 | 5 | 15 | 0 |
| Utah | Along a trail | `trekking` | 117 | 63 | 14 | 40 | 1 |
| Utah | Along a trail | `hiking-mountain` | 117 | 0 | 61 | 56 | 2 |
| Utah | Near a trail | `trekking` | 351 | 229 | 36 | 86 | 2 |
| Utah | Near a trail | `hiking-mountain` | 351 | 80 | 148 | 123 | 4 |
| Utah | Ordinary | `trekking` | 198 | 189 | 7 | 2 | 0 |
| Utah | Ordinary | `hiking-mountain` | 198 | 117 | 18 | 63 | 0 |

Both versions always find a route for the same trips. Eight pairs have no route in either.

**Cheaper routes.** Where the line stays the same, only new route tags can make it cheaper. Where the line changes, a geometry check looks for a section on a member way of a list relation. It finds one in all but two routes, both in Utah with `trekking` (trips 277 and 491). Upstream offers their new line at the same cost. BRouter's search doesn't always find the cheapest line when climbing costs are on, and here it found another one. `check_search.py` shows this by blocking a point of the old line on the upstream segments ([result](results/search.txt)).

**Costlier routes.** In all nine, the start or the end of the trip moved to another way. BRouter lets a route use a closed way (`access=private` or `no`) at a high cost if a signed route runs along it. The sections concerned are closed parts of two Utah trails that only now count as signed. A trip that starts or ends next to one can snap to it. Separate relations have the same effect today.

**Same cost, other line.** 17 routes have an alternative at exactly the same cost and now use that.

## <a name="cost"></a>Build time, memory, size and routing time

Upstream and the change took turns on the same runner, in alternating order. Germany was built three times per version on each of three runners, the states three times on one. [All tables](results/cost.md).

| Germany | Upstream | With the change |
| --- | ---: | ---: |
| Segments | 373,051,840 bytes | 373,053,260 bytes (+1,420) |
| Three build steps, runner 1 | 537 s (533–543) | 542 s (540–551) |
| Three build steps, runner 2 | 675 s (672–683) | 669 s (666–674) |
| Three build steps, runner 3 | 661 s (655–661) | 657 s (651–662) |
| Peak memory, median of nine builds | 4,258 MB (3,816–4,872) | 4,238 MB (3,817–4,695) |
| `trekking`, change per route on each runner | | −0.9%, +0.1%, −1.4% |
| `hiking-mountain`, change per route on each runner | | −0.6%, +0.8%, −0.2% |

- **Build time and memory:** no measurable difference. In the nine pairs, the build with the change took between 2.1% less and 3.4% more time.
- **The changed method:** `RelationMerger.init`, timed alone 90 times per version on each runner, takes 0.24 to 0.26 s longer (4.3 → 4.5 s on runner 1). That is about 0.04% of the build. In the states it's 2 to 3 ms.
- **Routing time:** no measurable difference in Germany. Each runner timed 150 `trekking` and 149 `hiking-mountain` routes seven times, and checked every answer. In Utah, 76 `hiking-mountain` routes took 2.7% longer. I can't tell that apart from variation between server processes. In a follow-up on a Mac with other trips, two servers with the same upstream segments differed by −0.7% to +2.6% in five rounds, and the one with the change by −0.4% to +0.9% ([result](results/noise.txt)). A sixth round was cut off by a time limit.
- **Size:** New Hampshire grows by 206 bytes of 11.9 MB, Utah by 4,156 bytes of 27.9 MB.

## <a name="tests"></a>Tests

`./gradlew build fatJar`, the project's own CI command, with all modules including the Android app, checkstyle, PMD and Android lint:

| | Tests | Skipped | Failed |
| --- | ---: | ---: | ---: |
| Upstream | 82 | 1 | 0 |
| With the change | 87 | 1 | 0 |

On upstream code, four of the five new tests fail. The fifth, `singleValues`, passes, because it describes what must not change.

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
