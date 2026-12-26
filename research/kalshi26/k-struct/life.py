"""How long do gaps live? Reads looks.jsonl. python life.py"""
import json
import os
import sys
from collections import defaultdict

HERE = os.path.dirname(os.path.abspath(__file__))


def table(path=os.path.join(HERE, "looks.jsonl")):
    g = defaultdict(list)
    for line in open(path):
        r = json.loads(line)
        g[r["id"]].append(r)
    out = {}
    for k, rs in g.items():
        rs.sort(key=lambda r: r["utc"])
        t0 = rs[0]["utc"]
        out[k] = [(round((r["utc"] - t0) / 60, 1), r["n"], r["profit"], r["cost"], r["edge1"]) for r in rs]
    return out


if __name__ == "__main__":
    for k, v in sorted(table().items()):
        print(k, " | ".join(f"+{a}m n{int(n)} ${p:.2f} on ${c:.0f}" + ("" if e is None else f" ({e * 100:.2f}c)") for a, n, p, c, e in v))
