#!/usr/bin/env python3
"""Request the same routes from a BRouter server with upstream segments and one with
patched segments, and compare them.

usage: compare_routes.py <brouter-all.jar> <profiles2> <trails.json> <upstream segments> <patched segments> <out.json> <ordinary trips>

Trail trips: for each connected stretch of a list relation, a trip between its two most
distant ends, and three trips between random points within about 2 km of those ends.
Ordinary trips: 5 to 60 km between random road ends anywhere in the extract.
"""
import json
import math
import random
import sys

from common import Server, on_route

PROFILES = ("trekking", "hiking-mountain")
NAMES = {
    "trekking": [f"route_bicycle_{n}" for n in ("icn", "ncn", "rcn", "lcn")],
    "hiking-mountain": [f"route_hiking_{n}" for n in ("iwn", "nwn", "rwn", "lwn", "")] + [f"route_foot_{n}" for n in ("nwn", "rwn", "lwn", "")],
}
CLOSED = {f"{k}={v}" for k in ("access", "vehicle", "bicycle", "foot") for v in ("no", "private", "use_sidepath", "dismount")} | {"motorroad=yes"}


def km(a, b):
    return math.hypot((a[0] - b[0]) * math.cos(math.radians(a[1])), a[1] - b[1]) * 111.2


def stretches(relation, ways):
    """Connected parts of a trail, each as its two most distant way ends."""
    todo, result = {str(w) for w in relation["ways"]}, []
    while todo:
        stack, ends = [todo.pop()], []
        while stack:
            w = stack.pop()
            ends += [tuple(ways[w][0]), tuple(ways[w][-1])]
            points = {tuple(p) for p in ways[w]}
            near = {x for x in todo if points & {tuple(p) for p in ways[x]}}
            todo -= near
            stack += near
        ends = list(dict.fromkeys(ends))
        result.append(max(((a, b) for a in ends for b in ends), key=lambda e: km(*e)))
    return [s for s in result if km(*s) >= 0.5]


def closed(tags):
    """Whether a section is closed to the public, or to walking or cycling."""
    return any(t in CLOSED for t in tags.split())


def micro(point):
    return tuple(round(c * 1e6) for c in point)


def main():
    jar, profiles, trails, upstream, patched, out, ordinary = sys.argv[1:]
    data, rnd = json.load(open(trails)), random.Random(1)
    data["ways"] = {w: p for w, p in data["ways"].items() if len(p) > 1}
    trips = []
    for rid, relation in data["relations"].items():
        relation["ways"] = [w for w in relation["ways"] if str(w) in data["ways"]]
        for a, b in stretches(relation, data["ways"]):
            trips.append(("trail", rid, a, b))
            for _ in range(3):
                trips.append(("near trail", rid, *((p[0] + rnd.uniform(-0.024, 0.024), p[1] + rnd.uniform(-0.018, 0.018)) for p in (a, b))))
    count = len(trips) + int(ordinary)
    while len(trips) < count:
        a, b = rnd.sample(data["roads"], 2)
        if 5 <= km(a, b) <= 60:
            trips.append(("ordinary", "", tuple(a), tuple(b)))
    # every pair of neighbouring points on a list relation, to tell whether a route uses one
    legs = {frozenset((micro(a), micro(b))) for line in data["ways"].values() for a, b in zip(line, line[1:])}

    servers = [Server(jar, s, profiles, 17801 + i) for i, s in enumerate((upstream, patched))]
    rows = []
    try:
        for kind, rid, a, b in trips:
            for profile in PROFILES:
                old, new = (s.route([a, b], profile) for s in servers)
                row = {"kind": kind, "relation": rid, "profile": profile, "from": a, "to": b, "found": [bool(old), bool(new)]}
                if old and new:
                    row.update(same_line=old["coordinates"] == new["coordinates"], same=old == new)
                    for label, r in (("upstream", old), ("patched", new)):
                        points = [micro(c) for c in r["coordinates"]]
                        row[label] = {"length": r["length"], "cost": r["cost"], "on_route": on_route(r, *NAMES[profile]),
                                      "uses_list_relation": any(frozenset(leg) in legs for leg in zip(points, points[1:]))}
                        if old != new and (kind == "trail" or new["cost"] > old["cost"]):  # keep the line and the tags of each section
                            row[label].update(coordinates=r["coordinates"], ways=r["ways"])
                rows.append(row)
    finally:
        for s in servers:
            s.stop()

    json.dump({"names": {i: r["name"] for i, r in data["relations"].items()}, "rows": rows}, open(out, "w"))
    print("found by only one of the two:", sum(r["found"][0] != r["found"][1] for r in rows), "| found by neither:", sum(not any(r["found"]) for r in rows))
    done = [r for r in rows if all(r["found"])]
    print("changed although the patched route uses no member way of a list relation:",
          sum(not r["same"] and not r["patched"]["uses_list_relation"] for r in done))
    up = [r for r in done if r["patched"]["cost"] > r["upstream"]["cost"]]
    print("cost went up:", len(up), "| without a closed section on a signed route in the patched route:",
          sum(not any(closed(t) and "route_" in t for _, t in r["patched"]["ways"]) for r in up))
    for kind in ("trail", "near trail", "ordinary"):
        for profile in PROFILES:
            sel = [r for r in done if r["kind"] == kind and r["profile"] == profile]
            print(f"{kind:10} {profile:15} {len(sel):5} routes: {sum(r['same'] for r in sel):5} identical, "
                  f"{sum(r['same_line'] and not r['same'] for r in sel):4} same line with other cost or tags, {sum(not r['same_line'] for r in sel):4} other line, "
                  f"cost up in {sum(r['patched']['cost'] > r['upstream']['cost'] for r in sel)}")


if __name__ == "__main__":
    main()
