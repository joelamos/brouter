#!/usr/bin/env python3
"""Request the same routes from a BRouter server with upstream segments and one with
patched segments. summarize_routes.py then reads the results.

usage: compare_routes.py <brouter-all.jar> <profiles2> <trails.json> <upstream segments> <patched segments> <out.json> <ordinary trips> [<shard> <shards>]

Trail trips: for each connected stretch of a list relation, a trip between its two most
distant ends, and three trips between random points within about 2 km of those ends.
Ordinary trips: 5 to 60 km between random road ends anywhere in the extract.
With a shard number, only every <shards>-th trip is requested.
"""
import json
import math
import random
import sys

from common import NAMES, Server, km, on_route


def stretches(relation, ways):
    """Connected parts of a trail, each as its two most distant way ends."""
    at, seen, result = {}, set(), []
    for w in relation["ways"]:
        for p in ways[w]:
            at.setdefault(p, []).append(w)
    for w in relation["ways"]:
        if w in seen:
            continue
        seen.add(w)
        stack, ends = [w], {}
        while stack:
            line = ways[stack.pop()]
            ends[line[0]] = ends[line[-1]] = True
            for x in dict.fromkeys(x for p in line for x in at[p]):
                if x not in seen:
                    seen.add(x)
                    stack.append(x)
        result.append(max(((a, b) for a in ends for b in ends), key=lambda e: km(*e)))
    return [s for s in result if km(*s) >= 0.5]


def micro(point):
    return tuple(round(c * 1e6) for c in point)


def off(p, line):
    """Distance in metres between a point and a line."""
    x = math.cos(math.radians(p[1]))
    best = math.inf
    for a, b in zip(line, line[1:]):
        (ax, ay), (bx, by) = (((q[0] - p[0]) * x * 111200, (q[1] - p[1]) * 111200) for q in (a, b))
        d = (bx - ax) ** 2 + (by - ay) ** 2
        t = 0 if d == 0 else min(1, max(0, -(ax * (bx - ax) + ay * (by - ay)) / d))
        best = min(best, math.hypot(ax + t * (bx - ax), ay + t * (by - ay)))
    return best


def uses(line, members, ways):
    """Whether a route has a section on a member way: two neighbouring points of the route
    are on the same way. They need not be neighbours on the way, because BRouter simplifies
    lines. The first and the last point can lie between two points of the way."""
    at = [members.get(micro(p), set()) for p in line]
    if any(a & b for a, b in zip(at, at[1:])):
        return True
    ends = ((line[0], at[1]), (line[-1], at[-2])) if len(line) > 2 else ((line[0], ways), (line[-1], ways))
    near = [{w for w in candidates if off(p, ways[w]) < 1} for p, candidates in ends]
    return bool(near[0] or near[1]) if len(line) > 2 else bool(near[0] & near[1])


def main():
    jar, profiles, trails, upstream, patched, out, ordinary, *shard = sys.argv[1:]
    shard, shards = map(int, shard or (0, 1))
    data, rnd = json.load(open(trails)), random.Random(1)
    ways = {w: [tuple(p) for p in line] for w, line in data["ways"].items() if len(line) > 1}
    trips = []
    for rid, relation in data["relations"].items():
        relation["ways"] = [str(w) for w in relation["ways"] if str(w) in ways]
        for a, b in stretches(relation, ways):
            trips.append(("trail", rid, a, b))
            for _ in range(3):
                trips.append(("near trail", rid, *((p[0] + rnd.uniform(-0.024, 0.024), p[1] + rnd.uniform(-0.018, 0.018)) for p in (a, b))))
    count = len(trips) + int(ordinary)
    while len(trips) < count:
        a, b = rnd.sample(data["roads"], 2)
        if 5 <= km(a, b) <= 60:
            trips.append(("ordinary", "", tuple(a), tuple(b)))
    members = {}
    for w, line in ways.items():
        for p in line:
            members.setdefault(micro(p), set()).add(w)

    servers = [Server(jar, s, profiles, 17801 + 2 * shard + i) for i, s in enumerate((upstream, patched))]
    rows = []
    try:
        for number, (kind, rid, a, b) in list(enumerate(trips))[shard::shards]:
            for profile in NAMES:
                old, new = (s.route([a, b], profile) for s in servers)
                row = {"trip": number, "kind": kind, "relation": rid, "profile": profile, "from": a, "to": b, "errors": [r.get("error") for r in (old, new)]}
                if row["errors"] == [None, None]:
                    row.update(same=old == new, same_line=old["coordinates"] == new["coordinates"],
                               same_ends=all(old["coordinates"][i] == new["coordinates"][i] for i in (0, -1)))
                    for label, r in (("upstream", old), ("patched", new)):
                        row[label] = {"length": r["length"], "cost": r["cost"], "on_route": on_route(r, *NAMES[profile]), "uses_member": uses(r["coordinates"], members, ways)}
                    if new["cost"] > old["cost"]:
                        flat = [s.route([a, b], profile + "&profile:consider_elevation=0") for s in servers]
                        row["cost_without_elevation"] = [r["cost"] for r in flat]
                    if not row["same"] and (kind == "trail" or new["cost"] > old["cost"] or not row["patched"]["uses_member"]):
                        for label, r in (("upstream", old), ("patched", new)):  # keep the line and the tags of each section
                            row[label].update(coordinates=r["coordinates"], ways=r["ways"])
                rows.append(row)
    finally:
        for s in servers:
            s.stop()
    json.dump({"names": {i: r["name"] for i, r in data["relations"].items()}, "trips": len(trips), "rows": rows}, open(out, "w"))


if __name__ == "__main__":
    main()
