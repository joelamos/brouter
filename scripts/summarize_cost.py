#!/usr/bin/env python3
"""Tables of build time, memory and routing time from the results of run_area.sh.
usage: summarize_cost.py <results folder>..."""
import collections
import json
import os
import re
import statistics
import sys

STEPS = ("OsmFastCutter", "PosUnifier", "WayLinker")
span = lambda v, f: f"{statistics.median(v):{f}} ({min(v):{f}}–{max(v):{f}})"
print("| Runner | Step | Builds each | Upstream, s | With the change, s | Upstream, MB | With the change, MB |")
print("| --- | --- | ---: | ---: | ---: | ---: | ---: |")
total = collections.defaultdict(list)
for folder in sys.argv[1:]:
    name = os.path.basename(folder.rstrip("/")).removeprefix("cost-")
    t, m = collections.defaultdict(list), collections.defaultdict(list)
    for line in open(folder + "/builds.txt"):
        x = re.match(r"(\w+)-(\d) (\w+) ([\d.]+) s, (\d+) MB resident", line)
        if x:
            t[x[1], x[3]].append(float(x[4]))
            m[x[1], x[3]].append(int(x[5]))
    for side in ("upstream", "patched"):
        t[side, "All three"] = [sum(v) for v in zip(*(t[side, s] for s in STEPS))]
        m[side, "All three"] = [max(v) for v in zip(*(m[side, s] for s in STEPS))]
    for step in (*STEPS, "All three"):
        print(f"| {name} | {step} | {len(t['upstream', step])} |", " | ".join(span(d[s, step], f) for d, f in ((t, ".1f"), (m, ",")) for s in ("upstream", "patched")), "|")
print("\n| Runner | `RelationMerger.init`, upstream, ms (5–95%) | With the change, ms (5–95%) |\n| --- | ---: | ---: |")
for folder in sys.argv[1:]:
    ms = collections.defaultdict(list)
    for line in open(folder + "/merger.txt"):
        side, v = line.split()
        ms[side].append(float(v))
    q = {s: statistics.quantiles(v, n=20) for s, v in ms.items()}
    print(f"| {os.path.basename(folder.rstrip('/')).removeprefix('cost-')} |", " | ".join(f"{statistics.median(ms[s]):,.1f} ({q[s][0]:,.1f}–{q[s][-1]:,.1f})" for s in ("upstream", "patched")), "|")
print("\n| Runner | Profile | Routes | Upstream, median ms | With the change, median ms | Ratio per route, median (5–95%) |\n| --- | --- | ---: | ---: | ---: | ---: |")
for folder in sys.argv[1:]:
    rows = json.load(open(folder + "/route-times.json"))
    for profile in ("trekking", "hiking-mountain"):
        a, b = ([statistics.median(r[s]) for r in rows if r["profile"] == profile] for s in ("upstream", "patched"))
        q = statistics.quantiles([y / x for x, y in zip(a, b)], n=20)
        print(f"| {os.path.basename(folder.rstrip('/')).removeprefix('cost-')} | `{profile}` | {len(a)} | {statistics.median(a):.1f} | {statistics.median(b):.1f} | {q[9]:.3f} ({q[0]:.3f}–{q[-1]:.3f}) |")
