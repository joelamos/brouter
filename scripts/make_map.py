#!/usr/bin/env python3
"""Draw one trail trip that takes another line with the patch, over the roads of the extract:
one map for the upstream route and one for the patched route.
The trip number counts only such trips of that relation and profile.
usage: make_map.py <extract.osm.pbf> <trails.json> <routes.json> <relation id> <trip number> <profile> <out folder>"""
import json
import math
import sys
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.collections import LineCollection
from matplotlib.patheffects import withStroke
import osmium

pbf, trails, routes, rid, number, profile, out = sys.argv[1:]
trails = json.load(open(trails))
row = [r for r in json.load(open(routes))["rows"] if r["relation"] == rid and r["kind"] == "trail" and r["profile"] == profile and r.get("same_line") is False][int(number)]
points = row["upstream"]["coordinates"] + row["patched"]["coordinates"]
lon, lat = zip(*points)
pad = 0.12 * max(max(lon) - min(lon), max(lat) - min(lat))
box = (min(lon) - pad, min(lat) - pad, max(lon) + pad, max(lat) + pad)

nodes = {n.id: (n.lon, n.lat) for n in osmium.FileProcessor(pbf, osmium.osm.NODE)
         if box[0] - 0.02 < n.lon < box[2] + 0.02 and box[1] - 0.02 < n.lat < box[3] + 0.02}
major, minor, water, labels = [], [], [], {}
for w in osmium.FileProcessor(pbf, osmium.osm.WAY):
    line = [nodes[n.ref] for n in w.nodes if n.ref in nodes]
    if len(line) < 2:
        continue
    highway = w.tags.get("highway")
    if highway in ("motorway", "trunk", "primary", "secondary", "tertiary"):
        major.append(line)
        if w.tags.get("name") and len(line) > len(labels.get(w.tags["name"], [])):
            labels[w.tags["name"]] = line
    elif highway:
        minor.append(line)
    elif w.tags.get("waterway") in ("river", "stream") or w.tags.get("natural") == "water":
        water.append(line)

ratio = 1 / math.cos(math.radians((box[1] + box[3]) / 2))
width = 6.5
height = width * (box[3] - box[1]) * ratio / (box[2] - box[0])
trail = [trails["ways"][str(w)] for w in trails["relations"][rid]["ways"]]
for side, colour in (("upstream", "#c2410c"), ("patched", "#1d4ed8")):
    fig, ax = plt.subplots(figsize=(width, height + 0.25), dpi=160)
    ax.set_facecolor("#fafaf7")
    ax.add_collection(LineCollection(water, colors="#a9cbe0", linewidths=1.4))
    ax.add_collection(LineCollection(minor, colors="#d5d2ca", linewidths=0.8))
    ax.add_collection(LineCollection(major, colors="#b3aea3", linewidths=1.8))
    ax.add_collection(LineCollection(trail, colors="#8fce9b", linewidths=9, capstyle="round", zorder=3))
    x, y = zip(*row[side]["coordinates"])
    ax.plot(x, y, color=colour, linewidth=2.8, zorder=4, solid_capstyle="round")
    ax.plot([x[0], x[-1]], [y[0], y[-1]], "o", color="white", markeredgecolor="#222", markersize=9, markeredgewidth=2.2, zorder=5)
    for name, line in labels.items():
        px, py = line[len(line) // 2]
        if len(line) > 12 and box[0] < px < box[2] and box[1] < py < box[3]:
            ax.text(px, py, name, fontsize=8, color="#5b574e", zorder=6, clip_on=True,
                    path_effects=[withStroke(linewidth=2.5, foreground="#fafaf7")])
    ax.set_xlim(box[0], box[2]), ax.set_ylim(box[1], box[3]), ax.set_aspect(ratio)
    ax.set_xticks([]), ax.set_yticks([])
    fig.text(0.01, 0.012, "Green: the trail. © OpenStreetMap contributors, ODbL", fontsize=8, color="#555")
    fig.subplots_adjust(left=0.005, right=0.995, top=0.995, bottom=0.25 / (height + 0.25))
    fig.savefig(f"{out}/{side}.png")
    plt.close(fig)
print(json.dumps({k: {x: y for x, y in v.items() if x != "coordinates"} if isinstance(v, dict) else v for k, v in row.items()}, indent=1))
