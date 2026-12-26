"""k-maker's forward test: does resting for Kalshi's rewards really pay a $100 / $1,000 account? PAPER ONLY, public GET only, no order can leave this file.
    python research/kalshi26/k-maker/paper.py            one look (about 90 requests, a minute or two); run it as often as you like, at least 2 times a day
Every look: score the paper orders on the real books, let the public trades since the last look fill them behind the real queue, book the reward for the time between (the LOWER of the two scores).
After 20 hours the day is closed and new orders are frozen. A filled contract is booked at the price somebody bids for it at that look (0 when nobody does). Ledger: paper.json next to this file."""
from __future__ import annotations

import json
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [HERE, os.path.join(HERE, "../../..")]
import rewards as rw  # noqa: E402
from kalshilab.models import maker as mk  # noqa: E402

RULES = {f"${b} {n}": (b, kw) for b in (100, 1000) for n, kw in (("crowd", {"crowd": 1000, "minimum": False}), ("anywhere", {"minimum": False}))}
FILE = os.environ.get("KMAKER_PAPER", os.path.join(HERE, "paper.json"))


class Net:
    """the four public reads this test needs"""
    def __init__(self, api): self.api = api

    def programs(self): return list(self.api.pages("incentive_programs", "incentive_programs", {"status": "active", "type": "liquidity"}, limit=1000))

    def books(self, tickers):
        r = self.api.orderbooks(tickers); out = {}
        for t, b in r.items(): out[t] = [rw.lv(b["orderbook_fp"].get("yes_dollars") or []), rw.lv(b["orderbook_fp"].get("no_dollars") or [])]
        return out

    def trades(self, ticker, since): return list(self.api.pages("markets/trades", "trades", {"ticker": ticker, "min_ts": int(since)}, limit=1000, max_pages=10))


def look(S, net, now):
    """one step of the ledger S (changed in place)"""
    P = net.programs(); pot = rw.pots(P, now)
    if S.get("open"):
        tks = sorted({t for g in S["open"].values() for t in g["m"]}); B, T = net.books(tks), {}
        for g in S["open"].values():
            for t, m in g["m"].items():
                if t not in B or not m["left"]["yes"] + m["left"]["no"]: continue
                y, n = B[t]
                if t not in T: T[t] = sorted(((rw.ts(x["created_time"]), x) for x in net.trades(t, m["seen"])), key=lambda x: x[0])
                own = {"yes": [], "no": []}; until = now
                for side, book in (("yes", y), ("no", n)):
                    for o in m["left"][side]:
                        r = mk.fill([x for x in T[t] if m["seen"] < x[0] <= now], side, o["p"], o["n"], o["ahead"])
                        for at, k in r["fills"]:
                            g["cost"] += k * o["p"]; g["worth"] += k * (book[0][0] if book else 0); g["fills"] += 1; until = min(until, at)
                        o["n"], o["ahead"] = r["left"], r["ahead"]
                        if o["n"] >= 1: own[side].append((o["p"], o["n"]))
                rate = rw.rate([0, 0, y, n], pot[t], own) if t in pot else 0.0
                g["reward"] += min(m["rate"], rate) * max(0, until - m["seen"]) / 86400 if until == now else m["rate"] * max(0, until - m["seen"]) / 86400 / 2      # filled in between: half, nobody was there to see
                m["rate"], m["seen"] = rate, now
                m["left"] = {s: [o for o in m["left"][s] if o["n"] >= 1] for s in ("yes", "no")}
        S["looks"] = S.get("looks", 0) + 1
        if now - S["since"] >= 20 * 3600:
            for name, g in S["open"].items():
                S["days"].append({"rule": name, "from": round(S["since"]), "to": round(now), "hours": round((now - S["since"]) / 3600, 1), "parked": round(g["parked"], 2), "promised_usd_day": round(g["promised"], 2), "reward": round(g["reward"], 2),
                                  "fills": g["fills"], "fill_result": round(g["worth"] - g["cost"], 2), "net": round(g["reward"] + g["worth"] - g["cost"], 2)})
            S["open"] = None
    if not S.get("open"):
        B = net.books([t for t, p in pot.items() if p[1] > .25]); S["open"], S["since"] = {}, now
        for name, (bank, kw) in RULES.items():
            G, used, usd = rw.allocate({t: [0, 0, *b] for t, b in B.items()}, pot, bank, **kw); M = {}
            for t, q in G.items():
                M[t] = {"seen": now, "rate": q[1], "left": {s: [{"p": p, "n": n, "ahead": sum(z for a, z in B[t][s == "no"] if a >= p - 1e-9)} for p, n in q[2][s]] for s in ("yes", "no")}}
            S["open"][name] = {"parked": used, "promised": usd, "reward": 0.0, "cost": 0.0, "worth": 0.0, "fills": 0, "m": M}
    return S


def main():
    from kalshilab import api
    S = json.load(open(FILE)) if os.path.exists(FILE) else {"v": 1, "paper_only": True, "days": [], "open": None}
    look(S, Net(api.Client()), time.time()); json.dump(S, open(FILE + ".new", "w"), indent=0); os.replace(FILE + ".new", FILE)
    for name, g in S["open"].items(): print(f"{name}: ${g['parked']:.0f} parked, promised ${g['promised']:.2f} a day, so far reward ${g['reward']:.2f}, fills {g['fills']} (${g['worth'] - g['cost']:+.2f})")
    for d in S["days"][-8:]: print(d)


if __name__ == "__main__":
    main()
