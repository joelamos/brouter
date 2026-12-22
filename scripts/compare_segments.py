#!/usr/bin/env python3
"""Compare two folders of rd5 files byte for byte, apart from the build time that each
file stores after its last index entry (8 bytes).
usage: compare_segments.py <segments A> <segments B>"""
import os
import struct
import sys


def read(path):
    data = bytearray(open(path, "rb").read())
    end = struct.unpack(">25q", data[:200])[24] & 0xFFFFFFFFFFFF
    data[end:end + 8] = bytes(8)
    return bytes(data)


a, b = sys.argv[1:3]
names = sorted(set(os.listdir(a)) | set(os.listdir(b)))
for name in names:
    x, y = read(os.path.join(a, name)), read(os.path.join(b, name))
    print(name, "identical" if x == y else "different", len(x), len(y), f"{len(y) - len(x):+d} bytes")
