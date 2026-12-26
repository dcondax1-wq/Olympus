"""Pure sums over ledger lines: what a desk holds, what a SIMULATED fill pays, whether the limits let it buy. No network, no clock, nothing written."""
from __future__ import annotations

import statistics as st

from memelab import costs


def buy_pool(usd, look, chain, tax=0.10):
    """Coins for `usd`, network fee included. None = cannot be bought."""
    net = costs.network(chain)
    fee = costs.POOL_FEE if look.get("fee") is None else look["fee"]
    c = [costs.buy(usd - net, look["liq"], look["price"], fee, t) for t in (0.0, tax)]
    return {"coins": c[0], "coins_tax": c[1], "fee": fee} if c[0] > 0 else None


def sell_pool(pos, look, chain, tax=0.10):
    """(back, back with the tax). A dead pool pays 0, and a sale not worth the network fee is not made."""
    net, fee = costs.network(chain), max(pos["fee"], look.get("fee") or 0)
    return [round(max(0.0, costs.sell(c, look["liq"], look["price"], fee, t) - net), 4) for c, t in ((pos["coins"], 0.0), (pos["coins_tax"], tax))]


def buy_listed(usd, ask):
    c = usd * (1 - costs.LISTED_FEE) * (1 - costs.LISTED_SLIP) / ask
    return {"coins": c, "coins_tax": c, "fee": costs.LISTED_FEE}      # an exchange takes no coin tax: both results are the same


def sell_listed(pos, bid):
    b = round(pos["coins"] * bid * (1 - costs.LISTED_FEE) * (1 - costs.LISTED_SLIP), 4)
    return [b, b]


class Book:
    """One desk, recomputed from the ledger every time."""

    def __init__(self, rows, desk, account):
        self.a, self.id = account, desk
        self.trades, self.misses, self.seen, self.pending, self.marks = {}, [], set(), {}, []
        self.halted = None
        for r in rows:
            self.add(r)

    def add(self, r):
        if r["ev"] == "mark" and self.id in r.get("equity", {}):
            self.marks.append((r["at"], r["equity"][self.id]))
        if r.get("desk") != self.id:
            return
        ev, key = r["ev"], r.get("key")
        if ev == "decide":
            self.seen.add(r["coin"])
            self.pending[key] = r
        elif ev == "miss":
            self.seen.add(r["coin"])
            self.pending.pop(key, None)
            self.misses.append(r)
        elif ev == "buy":
            self.seen.add(r["coin"])
            self.pending.pop(key, None)
            self.trades[key] = dict(r, unknown=0, back=None, back_tax=None, sold=None)
        elif ev == "unknown":
            self.trades[key]["unknown"] += 1
            self.trades[key]["asked"] = r["slot"]
            self.trades[key].setdefault("due", r["due"])
        elif ev == "sell":
            self.trades[key].update(back=r["back"], back_tax=r["back_tax"], sold=r["t"], why=r["why"], dead=r["dead"], exit=r)
        elif ev == "halt":
            self.halted = r

    def real(self):
        return [x for x in self.trades.values() if not x.get("shadow")]

    def open(self, t=None):
        return [x for x in self.real() if (x["back"] is None if t is None else x["t"] <= t and (x["sold"] is None or x["sold"] > t))]

    def closed(self, shadow=False):
        return [x for x in (self.trades.values() if shadow else self.real()) if x["back"] is not None]

    def cash(self, t=None):
        out = float(self.a["start_usd"])
        for x in self.real():
            if t is None or x["t"] <= t:
                out -= x["usd"]
                if x["back"] is not None and (t is None or x["sold"] <= t):
                    out += x["back"]
        return out

    def equity(self, t=None):
        """Open coins count at what was paid for them, until they are sold."""
        return self.cash(t) + sum(x["usd"] for x in self.open(t))

    def broke(self, t=None):
        return self.equity(t) <= self.a["start_usd"] * (1 - self.a["stop_loss_share"]) + 1e-9

    def room(self, usd, t=None, waiting=0):
        """None when the limits allow one more buy of `usd`, else the reason. `waiting` = decided in this run, not filled yet."""
        if (self.halted and (t is None or t >= self.halted["t"])) or self.broke(t):
            return "stopped for good at -%d%%" % round(100 * self.a["stop_loss_share"])
        if usd > self.a["max_usd_a_coin"]:
            return "over the limit a coin"
        op = self.open(t)
        if len(op) + waiting >= self.a["max_open"]:
            return "already %d open" % self.a["max_open"]
        if sum(x["usd"] for x in op) + (waiting + 1) * usd > self.a["max_in_share"] * self.equity(t) + 1e-9:
            return "already %d%% of the money in" % round(100 * self.a["max_in_share"])
        if usd > self.cash(t):
            return "no cash"
        return None

    def numbers(self):
        c = self.closed()
        pnl = [x["back"] - x["usd"] for x in c]
        return {"trades": len(c), "net": round(sum(pnl), 2), "net_tax10": round(sum(x["back_tax"] - x["usd"] for x in c), 2), "median": round(st.median(pnl), 2) if pnl else None,
                "mean": round(st.mean(pnl), 2) if pnl else None, "without_best": round(sum(pnl) - max(pnl), 2) if pnl else None, "ahead": sum(p > 0 for p in pnl), "dead": sum(bool(x["dead"]) for x in c),
                "unknown": sum(1 for x in self.open() if x["unknown"]) + sum(1 for x in c if x["why"].startswith("unknown")), "open": len(self.open()), "missed": len(self.misses),
                "stopped": bool(self.halted)}
