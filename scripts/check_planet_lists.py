#!/usr/bin/env python3
"""Check every combination of route and network with a list that exists worldwide: does
the patched RelationMerger give a member way the same tags as upstream gives it for the
separate relations? results/planet-lists.tsv has the combinations and how many
relations use each. --fetch gets them again from the public QLever service.

usage: check_planet_lists.py <upstream.jar> <patched.jar> <profiles2> <classes dir> <planet-lists.tsv> [--fetch]
"""
import collections
import csv
import io
import os
import subprocess
import sys
import urllib.parse
import urllib.request

from common import JAVA
from separate_relations import separate

QUERY = """PREFIX osmkey: <https://www.openstreetmap.org/wiki/Key:>
PREFIX rdf: <http://www.w3.org/1999/02/22-rdf-syntax-ns#>
PREFIX osm: <https://www.openstreetmap.org/>
SELECT ?r ?route ?network WHERE {
 ?r rdf:type osm:relation . ?r osmkey:route ?route .
 OPTIONAL { ?r osmkey:network ?network }
 FILTER(CONTAINS(?route, ";") || CONTAINS(?network, ";"))
}"""

upstream, patched, profiles, classes, path, *fetch = sys.argv[1:]
if fetch:
    request = urllib.request.Request("https://qlever.dev/api/osm-planet", urllib.parse.urlencode({"query": QUERY}).encode(), {"Accept": "text/csv"})
    rows = list(csv.reader(io.TextIOWrapper(urllib.request.urlopen(request, timeout=120), "utf-8")))[1:]
    counts = collections.Counter((route, network) for _, route, network in {tuple(r) for r in rows})
    with open(path, "w", encoding="utf-8") as f:
        f.writelines(f"{n}\t{route}\t{network}\n" for (route, network), n in sorted(counts.items(), key=lambda x: (-x[1], x[0])))
combos = [(int(n), route, network) for n, route, network in (line.rstrip("\n").split("\t") for line in open(path, encoding="utf-8"))]


def merge(jar, lines):
    run = subprocess.run([JAVA, "-cp", os.pathsep.join((jar, classes)), "MergeTags", profiles], input="\n".join("\t".join(x) for x in lines) + "\n",
                         capture_output=True, text=True, check=True, encoding="utf-8")
    result = run.stdout.split("\n")[:-1]
    assert len(result) == len(lines)
    return [set(line.split()) for line in result]


lists = [(route, network) for _, route, network in combos]
pairs = [[x for pair in separate(*c) for x in pair] for c in lists]
before, after, apart = merge(upstream, lists), merge(patched, lists), merge(upstream, pairs)
total = lambda flags: sum(n for (n, *_), flag in zip(combos, flags) if flag)
print(len(combos), "combinations,", total([1] * len(combos)), "relations with a list in route or network")
print("tags with upstream:", total(before), "| with the patch:", total(after), "| as separate relations:", total(apart))
print("patch differs from separate relations:", total(a != b for a, b in zip(after, apart)))
for (n, *c), a, b in zip(combos, after, apart):
    if a != b:
        print("  ", n, *c, "| patch", sorted(a), "| separate", sorted(b))
print("list has a network, but one of its routes counts as having none:", total(network and any(t.endswith("_=yes") for t in b) for (_, network), b in zip(lists, after)))
