"""P1 to P3 on new pools, from the looks in memelab/store. A first count, never a proof: one evening is one block."""
from __future__ import annotations

import statistics as st

from .. import costs, loader

HOLD, SLACK, MIN_LIQ = 3600, 0.5, 1000.0


def buy_look(rule, looks):
    """The look we buy at. P2 and P3 decide on one look and pay the price of the next one."""
    good = [s for s in looks if s["found"] and s["price"] and s["liq"]]
    if not good:
        return None
    if rule == "P1":
        return good[0]
    for i, s in enumerate(looks):
        if s["t"] > good[0]["t"] and s["found"] and s["price"]:
            x = s["price"] / good[0]["price"] - 1
            if (x >= 0.20) if rule == "P2" else (x <= -0.50):
                return looks[i + 1] if i + 1 < len(looks) else None
    return None


def one(rule, pool, looks, now=None):
    """now = the newest look at any pool: once it is past our selling window, a missing look is unknown, not early."""
    b = buy_look(rule, looks)
    if b is None or not b["found"] or not b["price"] or not b["liq"] or b["liq"] < MIN_LIQ:
        return None
    s = next((s for s in looks if b["t"] + HOLD <= s["t"] <= b["t"] + HOLD * (1 + SLACK)), None)
    late = max(x["t"] for x in looks) >= b["t"] + HOLD or (now or 0) > b["t"] + HOLD * (1 + SLACK)
    out = dict(id=pool["id"], t=b["t"], liq=b["liq"])
    if s is None:
        return dict(out, pnl=None, state="unknown" if late else "too early")
    dead = loader.is_dead(s)
    r = costs.pool_round_trip(100, b["liq"], b["price"], 0 if dead else s["liq"], 0 if dead else s["price"], chain=pool["chain"])
    if not dead and (s["liq"] is None or s["price"] is None):
        return dict(out, pnl=None, state="unknown")
    return dict(out, pnl=r["pnl"], state="dead" if dead else "sold")


def score(rule, how="new_pools", by=None):
    by = loader.snaps_by_pool() if by is None else by
    pools = loader.pools(how)
    now = max((v[-1]["t"] for v in by.values()), default=0)
    rows = [r for p in pools for r in [one(rule, p, by.get(p["id"], []), now)] if r]
    got = [r["pnl"] for r in rows if r["pnl"] is not None]
    unk = sum(r["state"] == "unknown" for r in rows)
    out = dict(id=rule, how=how, pools_seen=len(pools), bought=len(rows), sold=len(got), dead=sum(r["state"] == "dead" for r in rows), unknown=unk, too_early=sum(r["state"] == "too early" for r in rows))
    if got:
        days = {}
        for r in rows:
            if r["pnl"] is not None:
                days.setdefault(r["t"] // 86400, []).append(r["pnl"])
        s = sorted(got)
        cut = -(-len(s) * 5 // 100)
        out.update(net=round(st.mean(s), 2), median=round(st.median(s), 2), win=round(sum(x > 0 for x in s) / len(s), 3), net_unknown_dead=round((sum(s) - 100 * unk) / (len(s) + unk), 2),
                   no_best_trade=round(st.mean(s[:-1]), 2) if len(s) > 1 else None, no_best_5pct=round(st.mean(s[:-cut]), 2) if len(s) > cut else None, best=round(s[-1], 2),
                   days=len(days), days_up=sum(st.mean(v) > 0 for v in days.values()), first=min(r["t"] for r in rows), last=max(r["t"] for r in rows))
    return out
