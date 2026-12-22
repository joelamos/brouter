#!/usr/bin/env python3
"""Copy an extract, replacing each route relation that has a semicolon list in route
or network with one relation per mode, as a mapper would split it by hand.

The rule is written from OSM tagging conventions, not from BRouter's code or lookups:
icn/ncn/rcn/lcn are cycling networks, iwn/nwn/rwn/lwn walking networks, and other
three-letter networks such as lhn belong to neither. Each copy keeps the networks of
its own kind, or none. A network of no known kind stays on every copy. The copies
have made-up ids. Only for local tests: never upload the result.

usage: separate_relations.py <in.osm.pbf> <out.osm.pbf>
"""
import re
import sys
import osmium

CYCLING, WALKING = {"bicycle", "mtb"}, {"foot", "hiking", "walking"}


def tokens(value):
    return list(dict.fromkeys(t.strip() for t in value.split(";") if t.strip()))


def kind(network):
    m = re.fullmatch(r"[inrl]([a-z])n", network)
    return m.group(1) if m else None


def separate(route, network):
    for mode in tokens(route):
        own = "c" if mode in CYCLING else "w" if mode in WALKING else mode[0]
        networks = [n for n in tokens(network) if kind(n) in (own, None)]
        for n in networks or [None]:
            yield mode, n


def main(src, dst):
    next_id, replaced, written = 90_000_000_000, 0, 0
    with osmium.SimpleWriter(dst, overwrite=True) as out:
        for o in osmium.FileProcessor(src):
            if o.is_relation() and "route" in o.tags:
                route, network = o.tags["route"], o.tags.get("network", "")
                if ";" in route + network:
                    replaced += 1
                    for mode, n in separate(route, network):
                        tags = {t.k: t.v for t in o.tags if t.k not in ("route", "network")}
                        tags["route"] = mode
                        if n:
                            tags["network"] = n
                        out.add_relation(osmium.osm.mutable.Relation(id=next_id, version=1, tags=tags, members=[(m.type, m.ref, m.role) for m in o.members]))
                        next_id += 1
                        written += 1
                    continue
            out.add(o)
    print(f"replaced {replaced} relations with {written}")


if __name__ == "__main__":
    main(*sys.argv[1:])
