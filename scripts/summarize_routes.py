#!/usr/bin/env python3
"""Join the results of compare_routes.py, count the changes and explain them.
usage: summarize_routes.py <joined.json> <routes.json>..."""
import collections
import json
import sys

from common import NAMES

out, *files = sys.argv[1:]
parts = [json.load(open(f)) for f in files]
rows = sorted((r for p in parts for r in p["rows"]), key=lambda r: (r["trip"], r["profile"]))
json.dump({"names": parts[0]["names"], "rows": rows}, open(out, "w"))
expected = parts[0]["trips"] * len(NAMES)
print(len(rows), "of", expected, "route pairs requested")
done = [r for r in rows if r["errors"] == [None, None]]
print("found by only one of the two:", sum(None in r["errors"] for r in rows) - len(done), "| found by neither:", sum(None not in r["errors"] for r in rows))
for message, n in collections.Counter(e for r in rows for e in r["errors"] if e).most_common():
    print("  ", n, "x", message)
for kind in ("trail", "near trail", "ordinary"):
    for profile in NAMES:
        sel = [r for r in done if r["kind"] == kind and r["profile"] == profile]
        print(f"{kind:10} {profile:15} {len(sel):5} routes: {sum(r['same'] for r in sel):5} identical, "
              f"{sum(r['same_line'] and not r['same'] for r in sel):4} same line with other cost or tags, {sum(not r['same_line'] for r in sel):4} other line")
delta = [(r, r["patched"]["cost"] - r["upstream"]["cost"]) for r in done if not r["same"]]
down, tie, up = [r for r, d in delta if d < 0], [r for r, d in delta if d == 0], [r for r, d in delta if d > 0]
print("changed:", len(delta), "| cheaper:", len(down), "| same cost:", len(tie), "| costlier:", len(up))
# On the same line, only new route tags can make a difference. On another line, look at the geometry.
for r in down:
    if not r["same_line"] and not r["patched"]["uses_member"]:
        print("cheaper on another line without a section on a member way: trip", r["trip"], r["profile"], r["upstream"]["cost"], "->", r["patched"]["cost"])
print("same cost, with another line:", sum(not r["same_line"] for r in tie))
print("costlier with the same line:", sum(r["same_line"] for r in up))
print("costlier with another start or end point on the road network:", sum(not r["same_ends"] for r in up))
same_ends = [r for r in up if r["same_ends"]]
print("costlier with the same start and end point:", len(same_ends), "| also costlier with elevation costs switched off:",
      sum(r["cost_without_elevation"][1] > r["cost_without_elevation"][0] for r in same_ends))
sys.exit(len(rows) != expected)
