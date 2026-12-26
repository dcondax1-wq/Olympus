"""Paper trading. State is never stored: it is always rebuilt by reading the ledger from the first row, so it cannot drift from the record.

A paper fill is careful on purpose: the book is read a second time a few seconds after the signal, only half the size shown is used, the price
may not be worse than the signal's maximum, and a set needs every leg. No fill = a 'miss' row, also recorded.
"""
from __future__ import annotations

import time

from . import risk
from .api import ApiError
from .base import num, when
from .scanner import legs_of, price_it, public


class Paper:
    def __init__(self, ledger, cfg):
        self.led, self.cfg = ledger, cfg
        self.marks = {}                                  # what each open position could be sold for, a contract, at the last look

    # ------------------------------------------------------------ state from the ledger
    def state(self):
        start = float(self.cfg["paper"]["start"])
        cash, realized, fees, open_, closed = start, 0.0, 0.0, {}, []
        peak = eq = start
        mdd, hlt, curve = 0.0, False, []
        for r in self.led.rows:
            k = r["kind"]
            if k == "open":
                open_[r["pos"]] = r
                cash -= r["cost"]
                fees += r["fee"]
            elif k == "settle":
                p = open_.pop(r["pos"])
                cash += r["payout"]
                pnl = r["payout"] - p["cost"]
                realized += pnl
                closed.append({**p, "pnl": pnl, "paid": r["payout"], "closedAt": r["at"], "results": r["results"]})
            elif k == "mark":
                eq = r["equity"]
                peak = max(peak, eq)
                dd = 1 - eq / peak if peak > 0 else 0.0
                mdd = max(mdd, dd)
                hlt = risk.halted(dd, hlt, self.cfg["policy"])
                curve.append([r["at"], eq])
            elif k == "resume":                          # typed after a review; the drawdown is measured from here on
                peak, hlt = eq, False
        deployed = sum(p["cost"] for p in open_.values())
        return {"start": start, "cash": cash, "realized": realized, "fees": fees, "open": open_, "closed": closed, "deployed": deployed,
                "book": cash + deployed, "equity": eq if curve else start, "peak": peak, "maxDd": mdd, "halted": hlt, "curve": curve}

    def portfolio(self, st=None) -> risk.Portfolio:
        st = st or self.state()
        # equity used for sizing: the lower of the marked value and the cost value, so an unproven gain never makes a bet bigger
        pf = risk.Portfolio(min(st["equity"], st["book"]), st["cash"], st["peak"], st["halted"])
        for p in st["open"].values():
            pf.total += p["cost"]
            for d, k in ((pf.by_event, "event"), (pf.by_group, "group"), (pf.by_category, "category")):
                d[p.get(k)] = d.get(p.get(k), 0.0) + p["cost"]
        return pf

    # ------------------------------------------------------------ write
    def record(self, sigs, at):
        """New PAPER / WATCH signals, once a day each, before anything is known about the result. A rule on trial writes its skipped windows too."""
        seen = {(r["sig"]["id"], r["at"][:10], r["sig"]["decision"]) for r in self.led.kind("signal")}
        n = 0
        for s in sigs:
            if (s["decision"] != "PASS" or s.get("test")) and (s["id"], at[:10], s["decision"]) not in seen:
                self.led.add("signal", at, sig=public(s))
                n += 1
        return n

    def enter(self, sigs, ctx, sleep=time.sleep):
        """Try to fill every PAPER signal not already held. (opened, missed)"""
        st = self.state()
        held = {p["sid"] for p in st["open"].values()}
        todo = [s for s in sigs if s["decision"] == "PAPER" and s["id"] not in held]
        if not todo:
            return 0, 0
        pf, pol = self.portfolio(st), self.cfg["policy"]
        missed_today = {(r["sid"], r["at"][:10]) for r in self.led.kind("miss")}
        sleep(self.cfg["paper"]["delay_s"])
        ctx.load_books([g["ticker"] for s in todo for g in legs_of(s)], fresh=True)
        opened = missed = 0
        for s in todo:
            at, pay, why = ctx.now.isoformat(timespec="seconds"), s.get("payout") or 1, None
            z = risk.size(s, pf, pol)
            n = min(s["qty"], z["count"])
            x = fills = None
            if s.get("until") and ctx.now > when(s["until"]):
                n, why = 0, "too late: the bet's time was over"
            elif n < 1:
                why = z["limit"]
            while n >= 1:
                x, fills = price_it(s, ctx, n, self.cfg["paper"]["depth_share"], None if s.get("legs") else s["maxPrice"])
                if x and (s.get("test") or x["net"] >= pol["min_net_edge"]):
                    break
                why, x = fills if x is None else "the edge was gone on the second look", None
                n //= 2
            if x is None:
                missed += 1
                if (s["id"], at[:10]) not in missed_today:
                    more = {"stuck": round(self.stuck(s, ctx, min(s["qty"], z["count"])), 4)} if s.get("legs") else {}
                    self.led.add("miss", at, sid=s["id"], strategy=s["strategy"], why=why, **more)
                continue
            cost, fee = sum(f.cost + f.fee for f in fills), sum(f.fee for f in fills)
            legs = [{"ticker": g["ticker"], "side": g["side"].upper(), "avg": round(f.avg, 6), "fee": round(f.fee, 6)} for g, f in zip(legs_of(s), fills)]
            self.led.add("open", at, pos=f"P{len(self.led.rows)}", sid=s["id"], strategy=s["strategy"], level=s["level"], event=s["event"], group=s["group"],
                         category=s["category"], title=s["title"], contract=s["contract"], side=s["side"], qty=n, legs=legs, payout=pay, cost=round(cost, 6),
                         fee=round(fee, 6), slip=round((x["avg"] - s["price"]) * n * pay, 6), fair=round(s["fair"], 6), lo=round(s["lo"], 6), ev=round(x["net"] * n * pay, 6), settles=s["settles"], **({"version": s["version"]} if s.get("version") else {}))
            for g, f in zip(legs_of(s), fills):
                ctx.books[g["ticker"]].take(g["side"], f.levels)
            pf.add(s, cost)
            opened += 1
        return opened, missed

    def stuck(self, s, ctx, n):
        """What a missed set would really have cost: the legs that were still there are bought, then sold again at the bids, fees both ways.
        Written down, not taken from the paper account: Kalshi has no all-or-nothing order over several markets."""
        lost = 0.0
        for g in s["legs"]:
            bk, ev = ctx.books.get(g["ticker"]), ctx.by_market.get(g["ticker"], (None, None))[1]
            f = bk.walk(g["side"], n, g.get("limit"), self.cfg["paper"]["depth_share"]) if bk and ev else None
            if f and f.count:
                back, fee = bk.sale(g["side"], f.count), ctx.fees(ev)
                lost += f.cost - back + float(fee.order_fee(f.levels)) + (float(fee.order_fee([(round(back / f.count, 4), f.count)], sell=True)) if back else 0.0)
        return lost

    def settle(self, api, at):
        """Close what Kalshi has finalized, and write down how every recorded forecast came out. Voids pay Kalshi's own settlement value."""
        st = self.state()
        done = {r["sid"] for r in self.led.kind("outcome")}
        watch = {}
        for r in self.led.kind("signal"):
            s = r["sig"]
            if s["side"] != "SET" and s["id"] not in done and (s["id"] not in watch or (watch[s["id"]].get("price") is None and s.get("price") is not None)):   # skipped first, priced later: score the price
                watch[s["id"]] = s
        need = {g["ticker"] for p in st["open"].values() for g in p["legs"]} | {s["ticker"] for s in watch.values() if str(s.get("closes") or "")[:19] <= at[:19]}
        if not need:
            return 0
        val = {}
        for m in api.markets(sorted(need)):
            if m.get("status") in ("finalized", "settled"):
                v = num(m.get("settlement_value_dollars"))
                if v is None and m.get("result") in ("yes", "no"):
                    v = 1.0 if m["result"] == "yes" else 0.0
                if v is not None:
                    val[m["ticker"]] = v
        n = 0
        for pid, p in st["open"].items():
            if all(g["ticker"] in val for g in p["legs"]):
                pays = [val[g["ticker"]] if g["side"] == "YES" else 1 - val[g["ticker"]] for g in p["legs"]]
                self.led.add("settle", at, pos=pid, payout=round(sum(pays) * p["qty"], 6), results=[round(v, 4) for v in pays])
                n += 1
        for sid, s in watch.items():
            if s["ticker"] in val:
                v = val[s["ticker"]]
                self.led.add("outcome", at, sid=sid, strategy=s["strategy"], category=s.get("category"), fair=s["fair"], price=s.get("price"), mid=s.get("mid"), **({"version": s["version"]} if s.get("version") else {}), won=v if s["side"].upper() == "YES" else round(1 - v, 4))
        return n

    def mark(self, ctx, at):
        """Value open positions at what they could be sold for now (the bids, as deep as they go; nobody bidding = zero)."""
        st = self.state()
        tick = [g["ticker"] for p in st["open"].values() for g in p["legs"]]
        val, blind = 0.0, 0
        if tick:
            try:
                ctx.load_books(tick)
            except ApiError:
                blind = 1
            for p in st["open"].values():
                one = sum(ctx.books[g["ticker"]].sale(g["side"], p["qty"]) for g in p["legs"] if g["ticker"] in ctx.books) / p["qty"]
                self.marks[p["pos"]] = one
                val += p["qty"] * one
        if blind:                                        # no prices: do not write a wrong number into the record
            return None
        eq = st["cash"] + val
        last = next((r for r in reversed(self.led.rows) if r["kind"] == "mark"), None)
        if last and not st["open"] and last["equity"] == round(eq, 6) and at[:10] == last["at"][:10]:
            return None                                  # nothing held, nothing changed: one row a day is enough
        return self.led.add("mark", at, equity=round(eq, 6), cash=round(st["cash"], 6), deployed=round(st["deployed"], 6), realized=round(st["realized"], 6),
                            unrealized=round(val - st["deployed"], 6), open=len(st["open"]))
