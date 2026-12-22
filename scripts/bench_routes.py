#!/usr/bin/env python3
"""Time ordinary routes on upstream and patched segments. Both servers run at once with
the default options and one thread. Requests alternate, and so does which one goes first.

usage: bench_routes.py <brouter-all.jar> <profiles2> <routes.json> <upstream segments> <patched segments> <out.json> [trips]
"""
import json
import statistics
import sys

from common import Server

jar, profiles, routes, upstream, patched, out, *trips = sys.argv[1:]
rows = [r for r in json.load(open(routes))["rows"] if r["kind"] == "ordinary" and r.get("same")][:2 * int(trips[0] if trips else 150)]
servers = [Server(jar, s, profiles, 17811 + i) for i, s in enumerate((upstream, patched))]
times = [[[], []] for _ in rows]
try:
    for pass_ in range(8):
        for i, r in enumerate(rows):
            for side in ((0, 1), (1, 0))[(pass_ + i) % 2]:
                ms = servers[side].get([r["from"], r["to"]], r["profile"])[1]
                if pass_ >= 1:  # the first pass warms up the JVMs and the file cache
                    times[i][side].append(ms)
finally:
    for s in servers:
        s.stop()

json.dump([{"profile": r["profile"], "length": r["upstream"]["length"], "upstream": a, "patched": b} for r, (a, b) in zip(rows, times)], open(out, "w"))
for profile in ("trekking", "hiking-mountain"):
    sel = [t for r, t in zip(rows, times) if r["profile"] == profile]
    a, b = ([statistics.median(t[side]) for t in sel] for side in (0, 1))
    ratio = statistics.quantiles([y / x for x, y in zip(a, b)], n=20)
    print(f"{profile:15} {len(sel)} routes x 7: median {statistics.median(a):.1f} -> {statistics.median(b):.1f} ms, total {sum(a):.0f} -> {sum(b):.0f} ms, "
          f"per-route ratio median {ratio[9]:.3f}, 5-95% {ratio[0]:.3f}-{ratio[18]:.3f}")
