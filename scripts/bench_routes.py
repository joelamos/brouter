#!/usr/bin/env python3
"""Time ordinary routes on upstream and patched segments. Both servers run at once with
the default options and one thread. Requests alternate, and so does which one goes first.
Only trips with the same answer from both are timed, and every timed answer must be the same
as the first one.

usage: bench_routes.py <brouter-all.jar> <profiles2> <trails.json> <upstream segments> <patched segments> <out.json> [trips]
"""
import json
import random
import statistics
import sys

from common import NAMES, Server, km


jar, profiles, trails, upstream, patched, out, *trips = sys.argv[1:]
roads, rnd, rows = json.load(open(trails))["roads"], random.Random(2), []
servers = [Server(jar, s, profiles, 17811 + i) for i, s in enumerate((upstream, patched))]
try:
    for _ in range(int(trips[0] if trips else 150)):
        a, b = rnd.sample(roads, 2)
        while not 5 <= km(a, b) <= 60:
            a, b = rnd.sample(roads, 2)
        for profile in NAMES:
            old, new = (s.route([a, b], profile) for s in servers)
            if "error" not in old and old == new:
                rows.append({"from": a, "to": b, "profile": profile, "length": old["length"], "body": servers[0].get([a, b], profile)[0]})
    times = [[[], []] for _ in rows]
    for pass_ in range(8):
        for i, r in enumerate(rows):
            for side in ((0, 1), (1, 0))[(pass_ + i) % 2]:
                body, ms = servers[side].get([r["from"], r["to"]], r["profile"])
                if body != r["body"]:
                    sys.exit(f"another answer for {r['from']} {r['to']} {r['profile']}")
                if pass_ >= 1:  # the first pass warms up the JVMs and the file cache
                    times[i][side].append(ms)
finally:
    for s in servers:
        s.stop()

json.dump([{"profile": r["profile"], "length": r["length"], "upstream": a, "patched": b} for r, (a, b) in zip(rows, times)], open(out, "w"))
for profile in NAMES:
    sel = [t for r, t in zip(rows, times) if r["profile"] == profile]
    a, b = ([statistics.median(t[side]) for t in sel] for side in (0, 1))
    ratio = statistics.quantiles([y / x for x, y in zip(a, b)], n=20)
    print(f"{profile:15} {len(sel)} routes x 7: median {statistics.median(a):.1f} -> {statistics.median(b):.1f} ms, total {sum(a):.0f} -> {sum(b):.0f} ms, "
          f"per-route ratio median {ratio[9]:.3f}, 5-95% {ratio[0]:.3f}-{ratio[18]:.3f}")
