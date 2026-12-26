"""Two sources, one price? The chain looks against GeckoTerminal's 1-minute bars for the same pools. Offline: reads the store only."""
from __future__ import annotations

import bisect

from memelab import loader
from memelab.data import poolbars


def run(room=0.10):
    """{seconds after the first look: (compared, inside the bar of the last traded minute, with 10% room)}"""
    ps, by, out = {p["id"]: p for p in loader.pools("graduated")}, loader.snaps_by_pool(), {}
    for pid, bars in poolbars.load().items():
        t = [b[0] for b in bars or []]
        for a in (0, 3600, 21600):
            at = ps[pid]["first_seen"] + a if pid in ps else None
            s = next((x for x in by.get(pid, []) if x["t"] == at and x["source"] == "solana-chain" and x["price"]), None)
            i = bisect.bisect_right(t, at - 1) - 1 if at else -1
            if s and i >= 0:
                n, ok = out.get(a, (0, 0))
                out[a] = (n + 1, ok + ((1 - room) * bars[i][3] <= s["price"] <= (1 + room) * bars[i][2]))
    return out


if __name__ == "__main__":
    for a, (n, ok) in run().items():
        print("+%dh: %d of %d looks agree with the second source" % (a // 3600, ok, n))
