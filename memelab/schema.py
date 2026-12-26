"""The shapes every lane shares. check() returns a list of plain-word problems (empty = fine)."""
from __future__ import annotations

import math

NUM, INT, STR, BOOL = (int, float), (int,), (str,), (bool,)

# field -> (types, may be null)
POOL = {
    "id": (STR, False),            # "<chain>:<pool address>"
    "chain": (STR, False),         # solana, base, bsc, ethereum
    "address": (STR, False),
    "token": (STR, True),          # address of the coin
    "symbol": (STR, True),         # text written by strangers: escape it
    "dex": (STR, True),
    "created": (INT, True),
    "first_seen": (INT, False),
    "how": (STR, False),           # which list we met it on: new_pools, trending, boosted, big, ...  (never mix them in one rate)
    "source": (STR, False),
}
SNAP = {
    "id": (STR, False),
    "t": (INT, False),             # when WE looked
    "found": (BOOL, False),        # false = the source answered and no longer has the pool
    "price": (NUM, True),
    "liq": (NUM, True),            # USD in the pool, BOTH sides together
    "fdv": (NUM, True),
    "vol_h1": (NUM, True), "vol_h24": (NUM, True),
    "buys_h1": (NUM, True), "sells_h1": (NUM, True),
    "source": (STR, False),
}


def check(row, shape):
    bad = []
    for k, (types, null) in shape.items():
        if k not in row:
            bad.append("missing " + k)
            continue
        v = row[k]
        if v is None:
            if not null:
                bad.append(k + " is empty")
        elif isinstance(v, bool) and bool not in types:
            bad.append(k + " is a yes/no")
        elif not isinstance(v, types):
            bad.append("%s is %s" % (k, type(v).__name__))
        elif isinstance(v, float) and not math.isfinite(v):
            bad.append(k + " is not a number")
        elif isinstance(v, (int, float)) and not isinstance(v, bool) and v < 0:
            bad.append(k + " is below zero")
    if shape is POOL and not bad and row["id"] != row["chain"] + ":" + row["address"]:
        bad.append("id is not chain:address")
    for k in ("t", "created", "first_seen"):
        if isinstance(row.get(k), int) and row[k] > 10 ** 11:
            bad.append(k + " is in milliseconds, not seconds")
    return bad
