#!/usr/bin/env python3
"""Compare the way tags after the merge step and check the changed ways against the
members of the relations that have a semicolon list in route or network.
usage: compare_ways.py <extract.osm.pbf> <upstream ways.tsv> <patched ways.tsv> <separate ways.tsv>"""
import collections
import itertools
import sys
import osmium

pbf, *files = sys.argv[1:]
owners, lists, ordinary = collections.defaultdict(list), {}, 0
for r in osmium.FileProcessor(pbf, osmium.osm.RELATION).with_filter(osmium.filter.KeyFilter("route")):
    if ";" in r.tags["route"] + r.tags.get("network", ""):
        lists[r.id] = (r.tags["route"], r.tags.get("network", ""))
        for m in r.members:
            if m.type == "w":
                owners[str(m.ref)].append(r.id)
    else:
        ordinary += 1

ways = members = changed = outside = 0
added, lost, unchanged, unequal = (collections.Counter() for _ in range(4))
example = {}
for lines in itertools.zip_longest(*(open(f, encoding="utf-8") for f in files), fillvalue=""):
    (wid, up), (pw, patch), (sw, separate) = (line.rstrip("\n").split("\t") for line in lines)
    if not wid == pw == sw:
        sys.exit(f"the way lists differ at {wid} {pw} {sw}")
    ways += 1
    member = wid in owners
    members += member
    if patch != separate:
        gone, extra = (" ".join(sorted(set(a.split()) - set(b.split()))) for a, b in ((separate, patch), (patch, separate)))
        key = (" & ".join(sorted({"|".join(lists[r]) for r in owners.get(wid, [])})), f"only separate: {gone or '-'}", f"only patched: {extra or '-'}")
        unequal[key] += 1
        example.setdefault(key, wid)
    if up != patch:
        changed += 1
        outside += not member
        old, new = set(up.split()), set(patch.split())
        added.update(new - old)
        lost.update(old - new)
    elif member:
        for r in owners[wid]:
            unchanged["|".join(lists[r])] += 1

print(f"{ways} ways, {ordinary} ordinary route relations, {len(lists)} with a list, {members} member ways of those")
print("changed by the patch:", changed, "| not a member of a list relation:", outside, "| tags lost:", dict(lost))
print("tags gained:")
for tag, n in added.most_common():
    print(f"  {tag} {n} ways")
print("patched differs from separate relations:", sum(unequal.values()), "ways")
for key, n in unequal.most_common():
    print(" ", n, *key, f"e.g. way {example[key]}", sep=" | ")
print("memberships of ways that did not change, by route|network:", sum(unchanged.values()))
for key, n in unchanged.most_common(60):
    print(" ", n, key, sep=" | ")
