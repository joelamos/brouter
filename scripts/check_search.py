#!/usr/bin/env python3
"""For trips that got cheaper on a line without any newly tagged way: was that line already
available upstream? Block one point of the old line on the upstream segments at a time and
see whether BRouter then returns the patched line at the same cost.

usage: check_search.py <brouter-all.jar> <profiles2> <routes.json> <upstream segments> <patched segments> <trip>..."""
import json
import sys

from common import Server

jar, profiles, routes, upstream, patched, *trips = sys.argv[1:]
rows = [r for r in json.load(open(routes))["rows"] if str(r["trip"]) in trips and r["profile"] == "trekking"]
servers = [Server(jar, s, profiles, 17821 + i) for i, s in enumerate((upstream, patched))]
try:
    for r in rows:
        ends = [r["from"], r["to"]]
        old, new = (s.route(ends, "trekking") for s in servers)
        flat = [s.route(ends, "trekking&profile:consider_elevation=0")["cost"] for s in servers]
        print(f"trip {r['trip']}: cost {old['cost']} -> {new['cost']}, without elevation costs {flat[0]} -> {flat[1]}")
        left = [p for p in old["coordinates"] if p not in set(new["coordinates"])]
        for i in (1, 3, 5, 7, 9):
            lon, lat = left[len(left) * i // 10]
            x = servers[0].route(ends, f"trekking&nogos={lon},{lat},10")
            print(f"  upstream with {lon},{lat} blocked: cost {x['cost']},", "the patched line" if x["coordinates"] == new["coordinates"] else "another line")
finally:
    for s in servers:
        s.stop()
