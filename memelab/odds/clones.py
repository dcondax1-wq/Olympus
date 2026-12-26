"""python -m memelab.odds.clones ethereum ethereum2 : which coins are the same program copied? Saves a short fingerprint of each coin's contract (length and code without its last note)."""
import hashlib
import json
import os
import sys

from . import base, collect, net


def print_of(code):
    b = (code or "0x")[2:]
    return None if len(b) < 200 else "%d-%s" % (len(b) // 2 // 64, hashlib.sha256(b[:1600].encode()).hexdigest()[:10])


def main(names):
    for name in names:
        base.use(name)
        clock, out = base.Clock(), {}
        rows = [r for r in collect.read(name) if r["pool"]["dex"] != "uniswap-v4"]
        for i in range(0, len(rows), 20):
            part = rows[i:i + 20]
            q = [("eth_getCode", [r["pool"]["token"], hex(clock.block(r["pool"]["created"] + 120, 90))]) for r in part]
            out.update({r["pool"]["id"]: print_of(c) for r, c in zip(part, net.many(base.N["state"], q, base.N["batch"]))})
        with open(os.path.join(collect.DIR, "clones_%s.json" % name), "w") as f:
            json.dump(out, f)
        print(name, len(out))


if __name__ == "__main__":
    main(sys.argv[1:])
