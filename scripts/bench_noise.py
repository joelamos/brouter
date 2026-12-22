#!/usr/bin/env python3
"""How much do two servers with the same segments differ? Time hiking-mountain routes on two
servers with upstream segments and one with patched segments. Each round starts new
processes. The routes are ordinary trips with the same answer from both versions.

usage: bench_noise.py <brouter-all.jar> <profiles2> <routes.json> <upstream segments> <patched segments> [rounds]"""
import json
import statistics
import sys

from common import Server

jar, profiles, routes, upstream, patched, *rounds = sys.argv[1:]
rows = [r for r in json.load(open(routes))["rows"] if r["kind"] == "ordinary" and r["profile"] == "hiking-mountain" and r.get("same")][:76]
names = ("upstream", "upstream again", "patched")
for number in range(int(rounds[0]) if rounds else 6):
    order = [(number + i) % 3 for i in range(3)]  # which one starts first changes
    servers = {i: Server(jar, patched if i == 2 else upstream, profiles, 17841 + i) for i in order}
    times = [[[], [], []] for _ in rows]
    try:
        for pass_ in range(5):
            for n, r in enumerate(rows):
                for i in ((pass_ + n + k) % 3 for k in range(3)):
                    body, ms = servers[i].get([r["from"], r["to"]], r["profile"])
                    assert body.startswith(b"{")
                    if pass_ >= 1:
                        times[n][i].append(ms)
    finally:
        for s in servers.values():
            s.stop()
    m = [[statistics.median(t[i]) for t in times] for i in range(3)]
    print(f"round {number + 1}:", ", ".join(f"{names[i]} {statistics.median(y / x for x, y in zip(m[0], m[i])) - 1:+.1%}" for i in (1, 2)), "against the first upstream server", flush=True)
