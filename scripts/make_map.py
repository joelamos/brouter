#!/usr/bin/env python3
"""Draw one trail trip that takes another line with the patch, over the roads of the extract.
The trip number counts only such trips of that relation and profile.
usage: make_map.py <extract.osm.pbf> <trails.json> <routes.json> <relation id> <trip number> <profile> <out.png>"""
import json
import math
import sys
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.collections import LineCollection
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
width = 9
height = width * (box[3] - box[1]) * ratio / (box[2] - box[0])
fig, axes = plt.subplots(2, 1, figsize=(width, 2 * height + 0.6), dpi=130)
trail = [trails["ways"][str(w)] for w in trails["relations"][rid]["ways"]]
for ax, side, title, colour in ((axes[0], "upstream", "Upstream", "#c2410c"), (axes[1], "patched", "This change", "#1d4ed8")):
    ax.set_facecolor("#fafaf7")
    ax.add_collection(LineCollection(water, colors="#a9cbe0", linewidths=1.4))
    ax.add_collection(LineCollection(minor, colors="#d5d2ca", linewidths=0.8))
    ax.add_collection(LineCollection(major, colors="#b3aea3", linewidths=1.8))
    ax.add_collection(LineCollection(trail, colors="#8fce9b", linewidths=9, capstyle="round", zorder=3))
    r = row[side]
    x, y = zip(*r["coordinates"])
    ax.plot(x, y, color=colour, linewidth=2.6, zorder=4, solid_capstyle="round")
    ax.plot([x[0], x[-1]], [y[0], y[-1]], "o", color="white", markeredgecolor="#222", markersize=8, markeredgewidth=2, zorder=5)
    for name, line in labels.items():
        px, py = line[len(line) // 2]
        if len(line) > 12 and box[0] < px < box[2] and box[1] < py < box[3]:
            ax.text(px, py, name, fontsize=7, color="#5b574e", zorder=2, clip_on=True)
    ax.set_xlim(box[0], box[2]), ax.set_ylim(box[1], box[3]), ax.set_aspect(ratio)
    ax.set_xticks([]), ax.set_yticks([])
    ax.set_title(f"{title}: {r['length'] / 1000:.1f} km, cost {r['cost']:,}, {r['on_route'] / 1000:.1f} km on a signed route", loc="left", fontsize=11)
fig.text(0.01, 0.005, f"{trails['relations'][rid]['name']} (green), profile {profile}. Data © OpenStreetMap contributors, ODbL.", fontsize=8, color="#555")
fig.tight_layout(rect=(0, 0.02, 1, 1))
fig.savefig(out)
print(json.dumps({k: {x: y for x, y in v.items() if x != "coordinates"} if isinstance(v, dict) else v for k, v in row.items()}, indent=1))
