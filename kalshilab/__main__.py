"""python -m kalshilab scan | paper | settle | simulate | report | run --minutes N | verify | resume"""
from __future__ import annotations

import argparse
import sys
import time
from datetime import datetime, timezone

from . import config, export, sim
from .api import ApiError, Client, OutOfTime
from .base import load_strategies
from .clocktest import ClockTest
from .paper import Paper
from .report import opportunity
from .scanner import discover, load_overrides, load_series, public, scan
from .store import Ledger, LedgerBroken, Store


def _say(*a):
    print(*a, flush=True)


def iso(t=None):
    return (t or datetime.now(timezone.utc)).isoformat(timespec="seconds")


class Lab:
    """One run: everything the commands share."""

    def __init__(self, cfg, minutes=None, api=None, store=None, ledger=None, out=None, strategies=None, say=_say):
        self.cfg, self.out, self.say = cfg, out, say
        self.api = api or Client(cfg)
        self.end = time.monotonic() + minutes * 60 if minutes else None
        self.store, self.ledger = store or Store(), ledger or Ledger()
        self.paper = Paper(self.ledger, cfg)
        self.strats, self.plug_bad = load_strategies() if strategies is None else (strategies, [])
        # the clock rule on trial: only when the clock strategy is loaded, in rows of its own (the paper account never reads them)
        self.clock = ClockTest(self.ledger, cfg) if any(x.id == "metals_clock" for x in self.strats) else None
        self.events, self.whole, self.eventsAt, self.eventsT = [], False, None, None
        self.no_list = False
        self.series, self.overrides, self.last, self.sources = {}, {}, None, {}

    def left(self):
        return float("inf") if self.end is None else self.end - time.monotonic()

    def src(self, sid, name, ok, note=""):
        self.sources[sid] = {"id": sid, "name": name, "ok": bool(ok), "at": iso(), "note": note}

    def discover(self):
        try:
            x = self.api.status()
            on = bool(x.get("trading_active"))
            self.src("exchange", "Kalshi exchange status", on, "open for trading" if on else "trading is paused")
        except ApiError as e:
            self.src("exchange", "Kalshi exchange status", False, str(e))
        # a run that stops the list early always misses the same events, so the list gets all the time but the last 70 s (pricing needs that)
        self.events, self.whole = discover(self.api, self.store, self.cfg, seconds=max(20, self.left() - 70) if self.end else None)
        self.eventsAt, self.eventsT = iso(), time.monotonic()
        n = sum(len(e.get("markets") or []) for e in self.events)
        self.src("events", "Kalshi open events and quotes", self.whole, f"{len(self.events)} events, {n} markets" + ("" if self.whole else " (time ran out: not all of them)"))
        try:
            self.series = self.series or load_series(self.api, self.store)
            self.overrides = load_overrides(self.api, datetime.now(timezone.utc))
        except (ApiError, OutOfTime) as e:
            self.src("fees", "Kalshi fee changes", False, str(e))
        else:
            self.src("fees", "Kalshi fee changes", True, f"fee type and multiplier of {len(self.series)} series; scheduled event changes checked")

    def scan(self):
        if not self.events and not self.no_list:
            self.discover()
        pf = self.paper.portfolio()
        sigs, ctx, bad = scan(self.api, self.store, self.cfg, self.strats, pf, self.events, series=self.series, overrides=self.overrides)
        self.last = (sigs, ctx, bad, iso())
        self.src("books", "Kalshi order books", bool(ctx.books) or not sigs, f"{len(ctx.books)} read")
        for b in bad:
            self.say(f"  problem in {b['id']}: {b['error']}")
        return sigs, ctx

    def settle(self):
        n = self.paper.settle(self.api, iso())
        if self.clock:
            try:
                self.clock.settle(self.api, iso())
            except OutOfTime:
                raise
            except ApiError as e:                            # the results can wait for the next run; the window coming up cannot
                self.say(f"  clock results not read: {e}")
        self.src("settle", "Kalshi results", True, f"{n} closed this time")
        return n

    def trade(self):
        sigs, ctx = self.last[0], self.last[1]
        if self.clock:                                       # first: the rule's price is the one seen 20 seconds after the open
            self.clock.record(ctx)
        new = self.paper.record(sigs, iso())
        opened, missed = self.paper.enter(sigs, ctx)
        self.paper.mark(ctx, iso())
        return new, opened, missed

    def export(self, sims=False):
        at = iso()
        warn = [f"{b['id']}: {b['error']}" for b in self.plug_bad]
        if self.last and not self.no_list:
            sigs, ctx, bad, when_ = self.last
            warn += [f"{b['id']}: {b['error']}" for b in bad]
            rows = [public(s) for s in sigs]
            held = {p["sid"] for p in self.paper.state()["open"].values()}
            for r in rows:
                r["held"] = r["id"] in held
            keep = [r for r in rows if r["decision"] != "PASS"] + [r for r in rows if r["decision"] == "PASS"]
            export.write("scan.json", {"at": when_, "listAt": self.eventsAt, "complete": self.whole, "scanned": {"events": len(self.events), "markets": len(ctx.by_market), "books": len(ctx.books)},
                                       "counts": {d: sum(r["decision"] == d for r in rows) for d in ("PAPER", "WATCH", "PASS")}, "rejected": dict(sorted(ctx.rejected.items(), key=lambda kv: -kv[1])),
                                       "opportunities": keep[:self.cfg["scan"]["max_rows"]],
                                       "units": "price, fair, lo, hi, breakeven, gross, fee, slip, net, maxLoss, maxGain and maxPrice are dollars a contract (0 to 1; for a set: per $1 it must pay); roi is a fraction; riskPct is percent of equity; liq and qty are contracts or sets"}, self.out)
        if self.no_list:                                     # keep what the last full run said about the list and the books
            old = export.read("state.json", self.out) or {}
            self.sources = {**{x["id"]: x for x in old.get("sources") or [] if x.get("id") != "ledger"}, **self.sources}
        src = list(self.sources.values()) + [{"id": "ledger", "name": "Signal ledger", "ok": True, "at": at, "note": f"{len(self.ledger.rows)} rows, chain checked"}]
        export.write("state.json", export.state(self.paper, self.cfg, at, src, warn), self.out)
        export.write("paper.json", export.paper_json(self.paper, at), self.out)
        if self.clock:
            export.write("clock.json", self.clock.report(at), self.out)
        if not self.no_list:
            export.write("strategies.json", export.strategies_json(self.strats, self.plug_bad, at), self.out)
        export.write("calib.json", export.calib_json(self.paper, at), self.out)
        if sims:
            export.write("sims.json", {"at": at, **sim.report(self.cfg)}, self.out)

    def summary(self):
        sigs, ctx, _, _ = self.last
        n = {d: sum(s["decision"] == d for s in sigs) for d in ("PAPER", "WATCH", "PASS")}
        self.say(f"{len(self.events)} events, {len(ctx.by_market)} markets, {len(ctx.books)} books read ({self.api.stats['requests']} requests, {self.api.stats['throttled']} told to slow down)")
        self.say(f"PAPER {n['PAPER']}  WATCH {n['WATCH']}  PASS {n['PASS']}")
        for s in sigs[:12]:
            self.say(f"  {s['decision']:5} {s['net'] * 100:+6.2f}c  {s['side']:3} at {s['price'] * 100:5.1f}c  {s['strategy']}: {s['title'][:60]} | {s['contract'][:50]} | {s['reason']}")


def main(argv=None):
    ap = argparse.ArgumentParser(prog="python -m kalshilab", description="Kalshi research and paper trading. Paper only: it cannot send an order.")
    sub = ap.add_subparsers(dest="cmd", required=True)
    for name, h in (("scan", "look at the whole market once, write scan.json, trade nothing"), ("paper", "settle, scan, paper-fill, write every file"),
                    ("run", "keep doing `paper` for --minutes")):
        p = sub.add_parser(name, help=h)
        p.add_argument("--minutes", type=float, default=3.0 if name == "run" else None, help="stop after this long")
        p.add_argument("--every", type=float, default=30, help=argparse.SUPPRESS)
        p.add_argument("--only", metavar="ID", help="run just this strategy, without the full market list (for bets that live for seconds, like metals_clock)")
    sub.add_parser("settle", help="close paper positions Kalshi has finalized")
    sub.add_parser("simulate", help="run the sizing simulations, write sims.json")
    p = sub.add_parser("report", help="scan once and print full reports")
    p.add_argument("--top", type=int, default=3)
    p.add_argument("--minutes", type=float, default=None)
    sub.add_parser("verify", help="check the ledger's hash chain")
    p = sub.add_parser("resume", help="after a drawdown stop and a review: allow new paper entries again")
    p.add_argument("--why", required=True)
    a = ap.parse_args(argv)
    cfg = config.load()
    try:
        if a.cmd == "verify":
            print(f"ledger is whole: {len(Ledger().rows)} rows")
            return 0
        if a.cmd == "simulate":
            r = {"at": iso(), **sim.report(cfg)}
            print(export.write("sims.json", r))
            for p in r["policies"]:
                print(f"  {p['name']:70} middle x{p['median']:.2f}  bad 5% x{p['p5']:.2f}  half lost {p['dd']['50']:.0f}%  ruined {p['ruin']:.0f}%")
            return 0
        lab = Lab(cfg, getattr(a, "minutes", None))
        if a.cmd == "resume":
            lab.ledger.add("resume", iso(), why=a.why)
            print("new paper entries are allowed again; the drawdown is measured from here")
            return 0
        lab.api.deadline = lab.end
        if getattr(a, "only", None):
            lab.strats = [x for x in lab.strats if x.id == a.only]
            if not lab.strats:
                print(f"no strategy called {a.only}", file=sys.stderr)
                return 1
            lab.no_list = True
        if a.cmd == "settle":
            print(f"{lab.settle()} closed")
            lab.export()
            return 0
        if a.cmd in ("scan", "report"):
            sigs, _ = lab.scan()
            lab.export()
            lab.summary()
            if a.cmd == "report":
                for s in sigs[:a.top]:
                    print("\n" + opportunity(s))
            return 0
        first = True
        while first or lab.left() > 25:
            try:
                if first:
                    lab.settle()
                if not lab.no_list and (first or time.monotonic() - lab.eventsT > 300):
                    lab.discover()
                lab.scan()
                new, opened, missed = lab.trade()
                lab.summary()
                _say(f"  ledger: {new} new signals, {opened} paper fills, {missed} missed")
            except OutOfTime:
                print("  time is used")
                lab.export(sims=first)
                break
            lab.export(sims=first)
            first = False
            if a.cmd == "paper":
                break
            nap = min(a.every, max(0, lab.left() - 20))
            if nap <= 0 or lab.left() - nap < 20:
                break
            time.sleep(nap)
        st = lab.paper.state()
        print(f"paper account {st['equity']:.2f} (start {st['start']:.0f}), {len(st['open'])} open, {len(st['closed'])} closed")
        return 0
    except LedgerBroken as e:
        print(f"STOP: the ledger does not check out: {e}", file=sys.stderr)
        return 2
    except ApiError as e:
        print(f"Kalshi did not answer: {e}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
