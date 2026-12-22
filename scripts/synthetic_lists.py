#!/usr/bin/env python3
"""Write made-up combinations of route and network for check_planet_lists.py: every list
of two or three route types with one or two networks, and one route type with two networks.
usage: synthetic_lists.py <out.tsv>"""
import itertools
import sys

ROUTES = ["bicycle", "mtb", "foot", "hiking", "walking", "running", "nordic_walking", "horse", "canoe", "ski", "piste", "inline_skates", "road"]
NETWORKS = ["", "icn", "rcn", "iwn", "rwn", "lhn", "lpn", "mtb", "radweit", "unknown"]
with open(sys.argv[1], "w") as f:
    for i, j in ((1, 2), (2, 1), (2, 2), (3, 1), (3, 2)):
        for routes, networks in itertools.product(itertools.combinations(ROUTES, i), itertools.combinations(NETWORKS, j)):
            print(1, ";".join(routes), ";".join(networks), sep="\t", file=f)
