"""The gold and silver clock rule on trial, kept apart from the lab's paper account.

The paper account sizes with a careful chance, so it buys the clock only at 49c or less and writes nothing at 58c or more: its record cannot say
whether the rule itself works. This file writes one `clock` row for EVERY scheduled window, whatever the price was:
    buy        the rule would buy: a paper buy of a fixed small stake on the real asks, never over the cap, exact fee in
    no_buy     the price was over the cap, or nothing was for sale
    skipped    no London auction / the futures close early that day
    missed     nobody read the price between 15 and 60 s after the open. It is never filled in afterwards.
and a `clock_result` row once Kalshi has settled it. Both kinds live in the same hash-chained ledger; the paper account does not read them, so its
money, its limits and its sizes stay exactly as they were. Paper only: there is no order here and no way to make one."""
from __future__ import annotations

import datetime as dt

from .api import ApiError, OutOfTime
from .base import num
from .strategies import metals_clock as mc

WINDOW = dt.timedelta(minutes=15)
UTC = dt.timezone.utc


def _iso(t):
    return t.astimezone(UTC).isoformat(timespec="seconds")


def _c(p):
    return f"{100 * p:.0f}c" if abs(100 * p - round(100 * p)) < 1e-6 else f"{100 * p:.1f}c"


class ClockTest:
    def __init__(self, ledger, cfg):
        self.led, self.cfg = ledger, cfg["clocktest"]
        self.share, self.max_age = float(cfg["paper"]["depth_share"]), cfg["scan"]["max_book_age_s"]
        self.trouble = {}                                    # key -> why the price could not be read, said in the `missed` row

    # ------------------------------------------------------------ the schedule against the record
    def due(self, now):
        """Every scheduled window since the start that has no row yet and has opened (a skipped one: a little before), oldest first."""
        have = {r["key"] for r in self.led.kind("clock")}
        day, today, out = dt.date.fromisoformat(self.cfg["start"]), now.astimezone(mc.ET).date(), []
        while day <= today:
            for w in mc.schedule(day):
                w["key"] = f"{day}|{w['leg']}"
                w["age"] = (now - w["opened"]).total_seconds()
                if w["key"] not in have and w["age"] >= (-mc.WAIT if w["skip"] else mc.FIRST):
                    out.append(w)
            day += dt.timedelta(days=1)
        return sorted(out, key=lambda w: w["opened"])

    def record(self, ctx):
        """Write the rows that are due. Called right after a scan, which has already waited for the 20th second and read the books."""
        n = 0
        for w in self.due(ctx.now):
            if w["skip"]:
                n += self._row(ctx, w, "skipped", w["skip"])
            elif w["age"] <= mc.LAST:
                n += self._look(ctx, w)
            else:
                n += self._row(ctx, w, "missed", self.trouble.get(w["key"]) or "no run read the price in the first minute")
        return n

    def _row(self, ctx, w, state, why, **more):
        self.led.add("clock", _iso(ctx.now), key=w["key"], day=w["key"][:10], leg=w["leg"], series=w["series"], ticker=mc.ticker(w["series"], w["opened"]),
                     side=w["side"], opens=_iso(w["opened"]), cap=self.cfg["cap"], stake=self.cfg["stake"], state=state, why=why, **more)
        return 1

    def _look(self, ctx, w):
        tk, cap, stake = mc.ticker(w["series"], w["opened"]), float(self.cfg["cap"]), float(self.cfg["stake"])
        m, e = ctx.by_market.get(tk, (None, None))
        if m is None:
            self.trouble[w["key"]] = "Kalshi did not list this market in time"
            return 0
        if m.get("status", "active") != "active":
            self.trouble[w["key"]] = f"the market was not open for trading ({m['status']})"
            return 0
        try:
            book, fee = ctx.load_books([tk]).get(tk), ctx.fees(e)
        except OutOfTime:
            raise
        except ApiError as x:
            self.trouble[w["key"]] = f"Kalshi did not answer: {x}"[:160]
            return 0
        after = (ctx.now - w["opened"]).total_seconds()      # reading can take a while on a slow line: the price must still be a first-minute price
        if book is None or after > mc.LAST:
            self.trouble[w["key"]] = "the book came too late"
            return 0
        ask = book.ask(w["side"])
        seen = {"after": round(after, 1), "ask": ask, "size": book.ask_size(w["side"]), "bid": book.bid(w["side"])}
        if ask is None:
            return self._row(ctx, w, "no_buy", "nobody was selling", **seen)
        if ask > cap + 1e-9:
            return self._row(ctx, w, "no_buy", f"{_c(ask)} is over the highest price of {_c(cap)}", **seen)
        n = int(stake / ask + 1e-9)
        f = book.walk(w["side"], n, cap, self.share)         # the asks as they stand, half of each level assumed gone, never over the cap
        while f.count and f.cost > stake + 1e-9:
            n = f.count - 1
            f = book.walk(w["side"], n, cap, self.share)
        if not f.count:
            return self._row(ctx, w, "no_buy", f"too little for sale at {_c(cap)} or less", **seen)
        try:
            paid = float(fee.order_fee(f.levels))
        except ValueError as x:
            return self._row(ctx, w, "no_buy", str(x), **seen)
        return self._row(ctx, w, "buy", f"{_c(ask)} is {_c(cap)} or less", **seen, qty=f.count, avg=round(f.avg, 6), cost=round(f.cost, 6), fee=round(paid, 6))

    # ------------------------------------------------------------ results
    def settle(self, api, at):
        """How each window with a price ended, also the ones the rule left alone (their money is 0). Asked only once the window is over."""
        done = {r["key"] for r in self.led.kind("clock_result")}
        todo = {r["ticker"]: r for r in self.led.kind("clock") if r["state"] in ("buy", "no_buy") and r["key"] not in done
                and dt.datetime.fromisoformat(r["opens"]) + WINDOW <= dt.datetime.fromisoformat(at)}
        n = 0
        for m in api.markets(sorted(todo)) if todo else ():
            r = todo.get(m.get("ticker"))
            if r is None or m.get("status") not in ("finalized", "settled"):
                continue
            v = num(m.get("settlement_value_dollars"))
            if v is None and m.get("result") in ("yes", "no"):
                v = 1.0 if m["result"] == "yes" else 0.0
            if v is None:
                continue
            won = v if r["side"] == "YES" else 1 - v
            pay = won * r.get("qty", 0)
            self.led.add("clock_result", at, key=r["key"], ticker=r["ticker"], won=round(won, 4), payout=round(pay, 6), pnl=round(pay - r.get("cost", 0.0) - r.get("fee", 0.0), 6))
            n += 1
        return n

    # ------------------------------------------------------------ the page's file
    def report(self, at, rows=200):
        res = {r["key"]: r for r in self.led.kind("clock_result")}
        all_ = self.led.kind("clock")
        by = {s: sum(r["state"] == s for r in all_) for s in ("buy", "no_buy", "skipped", "missed")}
        bets = [(r, res[r["key"]]) for r in all_ if r["state"] == "buy" and r["key"] in res]
        spent, net, won = sum(r["cost"] + r["fee"] for r, _ in bets), sum(x["pnl"] for _, x in bets), sum(x["won"] for _, x in bets)
        left = [res[r["key"]] for r in all_ if r["state"] == "no_buy" and r["key"] in res]
        keep = ("day", "leg", "side", "state", "why", "after", "ask", "qty", "avg", "cost", "fee")
        return {"at": at, "kind": "clock test, paper only", "rule": "Gold down at 05:15 ET, gold and silver up at 16:45 ET, 20 seconds after the open, held 15 minutes.",
                "since": self.cfg["start"], "cap": self.cfg["cap"], "stake": self.cfg["stake"], "windows": len(all_), **{"bought" if k == "buy" else k: v for k, v in by.items()},
                "settled": len(bets), "won": round(won, 4), "winRate": round(won / len(bets), 4) if bets else None, "spent": round(spent, 4), "net": round(net, 4),
                "perDollar": round(net / spent, 4) if spent else None, "leftAlone": {"n": len(left), "won": round(sum(x["won"] for x in left), 4)},
                "stopRule": {"after": 60, "minWinRate": 0.58},
                "rows": [{**{k: r[k] for k in keep if k in r}, **({"won": res[r["key"]]["won"], "pnl": res[r["key"]]["pnl"]} if r["key"] in res else {})} for r in all_[-rows:]][::-1],
                "note": "Every scheduled window has a row, also the ones not bought. A fixed paper stake, real asks (half of the size shown), exact fees. "
                        "Kept apart from the paper account, which buys this rule only when its own careful sizing allows it."}
