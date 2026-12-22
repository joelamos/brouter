#!/usr/bin/env python3
"""Write a JSON file with the walking and cycling relations that have a semicolon list in
route or network, the lines of their member ways, and 20,000 random points on roads.
usage: trails.py <extract.osm.pbf> <out.json>"""
import json
import random
import sys
import osmium

MODES = {"bicycle", "mtb", "foot", "hiking"}
ROADS = {"residential", "unclassified", "tertiary", "secondary", "living_street", "cycleway"}
pbf, out = sys.argv[1:]
rnd = random.Random(1)

relations = {}
for r in osmium.FileProcessor(pbf, osmium.osm.RELATION).with_filter(osmium.filter.KeyFilter("route")):
    route, network = r.tags["route"], r.tags.get("network", "")
    if ";" in route + network and MODES & {t.strip() for t in route.split(";")}:
        relations[r.id] = {"name": r.tags.get("name"), "route": route, "network": network, "ways": [m.ref for m in r.members if m.type == "w"]}

wanted, ways, roads, seen = {w for r in relations.values() for w in r["ways"]}, {}, [], 0
for w in osmium.FileProcessor(pbf, osmium.osm.WAY).with_filter(osmium.filter.KeyFilter("highway")):
    if w.id in wanted:
        ways[w.id] = [n.ref for n in w.nodes]
    if w.tags["highway"] in ROADS:  # a uniform sample of road ends
        seen += 1
        if len(roads) < 20000:
            roads.append(w.nodes[0].ref)
        elif (i := rnd.randrange(seen)) < 20000:
            roads[i] = w.nodes[0].ref

ids = {n for refs in ways.values() for n in refs} | set(roads)
where = {n.id: (round(n.lon, 6), round(n.lat, 6)) for n in osmium.FileProcessor(pbf, osmium.osm.NODE).with_filter(osmium.filter.IdFilter(ids))}
for r in relations.values():
    r["ways"] = [w for w in dict.fromkeys(r["ways"]) if w in ways]
json.dump({"relations": relations, "ways": {w: [where[n] for n in refs if n in where] for w, refs in ways.items()},
           "roads": [where[n] for n in roads if n in where]}, open(out, "w"))
print(len(relations), "relations with lists,", len(ways), "member ways with a highway tag,", seen, "roads")
