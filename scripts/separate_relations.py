#!/usr/bin/env python3
"""Copy an extract, replacing each route relation that has a semicolon list in route
or network with one relation per route type, as a mapper would split it by hand.

The networks follow the OSM wiki pages of the route types: ?cn is for cycling, ?wn for
walking, ?hn for riding, ?pn for paddling, each with i, n, r or l for the scope. BRouter's
lookups also have the cycling networks mtb and radweit. A network goes only to the route
types it is for. If the list has no such route type, or the network has another form,
nobody can say whose it is, so every copy keeps it, like the original did.
Example: hiking;mtb + lwn becomes hiking + lwn and mtb without a network.
The copies have made-up ids. Only for local tests: never upload the result.

usage: separate_relations.py <in.osm.pbf> <out.osm.pbf>
"""
import re
import sys

LETTER = {"bicycle": "c", "mtb": "c", "foot": "w", "hiking": "w", "walking": "w", "running": "w", "nordic_walking": "w", "horse": "h", "canoe": "p"}


def tokens(value):
    return list(dict.fromkeys(t.strip() for t in value.split(";") if t.strip()))


def separate(route, network):
    """The (route, network) pairs of the separate relations; network can be empty."""
    routes, networks = tokens(route), tokens(network)
    for r in routes:
        own = []
        for n in networks:
            m = re.fullmatch(r"[inrl]([a-z])n", n)
            letter = "c" if n in ("mtb", "radweit") else m and m[1]
            users = [x for x in routes if letter and LETTER.get(x) == letter]
            if r in users or not users:
                own.append(n)
        for n in own or [""]:
            yield r, n


def main(src, dst):
    import osmium

    next_id, replaced, written = 90_000_000_000, 0, 0
    with osmium.SimpleWriter(dst, overwrite=True) as out:
        for o in osmium.FileProcessor(src):
            if o.is_relation() and "route" in o.tags:
                route, network = o.tags["route"], o.tags.get("network", "")
                if ";" in route + network:
                    replaced += 1
                    for r, n in separate(route, network):
                        tags = {t.k: t.v for t in o.tags if t.k not in ("route", "network")}
                        tags["route"] = r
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
