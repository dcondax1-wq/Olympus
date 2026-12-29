"""night-1229: "Book B practice" (engine/book_lane.py) on a simulated NinjaTrader folder (engine.ninjatrader._FakeNT) fed with the recorded
NQ 5m bars (data/NQ_5m.csv, read only). Temp folders only, no network, nothing real can trade.
  a. every 2026 weekday, bar by bar, through the lane's own tick() and the adapter: the same trades (rule, day, entry bar, side, entry price,
     exit bar, exit price, kind) as book B of the frozen research/night1228/book/engine.py; the one day a signal was skipped; feed FILES
  b. simulation only; only an account NinjaTrader lists right now
  c. several trades on one account: restart, crash, one closed alone, KILL, FLATTEN, NinjaTrader closed at 15:55, busy, missing bars
  d. the news-day list; the noise rule never twice; what the PC's post and the words say; the wiring
  s. the two size plans: micros against research/oldyears29/live.py itself, trade for trade; short bars; an error costs no trade
  e. attacks: random days with restarts, kills, dead NinjaTrader, real-looking names, half-finished bars
    python -X utf8 -m tests.test_book_lane [--quick | --all]        (--quick: 2026 from November on; --all: every day since Nov 2021)
"""
from __future__ import annotations

import datetime as dt
import importlib.util
import json
import multiprocessing as mp
import os
import random
import re
import sys
import tempfile
import time

import numpy as np
import pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path[:0] = [ROOT, os.path.join(ROOT, "tools")]

from engine import book_lane as B, cme_calendar as CAL, noise_lane as L, ops_checks as OPS, pcbars  # noqa: E402
from tests import test_noise_lane as N  # noqa: E402  the noise lane's rig: a temp repo and a played NinjaTrader

at, DF, TT, REAL_NAMES = N.at, N.DF, N.TT, N.REAL_NAMES
RES: list = []


def check(name, ok, info=""):
    RES.append((name, bool(ok)))
    print(("[PASS] " if ok else "[FAIL] ") + name + ("" if ok else f"  -> {str(info)[:1100]}"), flush=True)


def frozen():
    """research/night1228/book/engine.py under another name (its own is this repo's package)."""
    s = importlib.util.spec_from_file_location("frozen_book_engine", os.path.join(ROOT, "research", "night1228", "book", "engine.py"))
    m = importlib.util.module_from_spec(s)
    s.loader.exec_module(m)
    return m


_REF: dict = {}


def live_py(td, as_was=False):
    """research/oldyears29/live.py, unmodified, on the frozen book's own trades -> (the module, its pickle). Only its trade source (rules.py,
    which wants the old years and numba) is played here: the trades come straight from the frozen engine, the $ formula is rules.py's own.
    Two trades entering at the same bar: the frozen book lists the one that EXITS first in front, so live.py's "agree" fact knows the future
    there (as_was=True). Nobody can trade that; here they stand in the lane's fixed order: big gap, first-hour break, noise area."""
    import pickle
    import types
    E = frozen()
    m = E.Mkt()
    tk = E.book(m, [t for r in B.RULES for t in E.run_rule(m, r)])[0]
    src = open(os.path.join(ROOT, "research", "night1228", "oldyears", "rules.py"), encoding="utf-8").read()
    ns = {}
    exec(re.search(r"^T, FEE, PV = .*$", src, re.M).group(0) + "\n" + re.search(r'^COST = .*$', src, re.M).group(0) + "\n" +
         re.search(r"^def usd\(.*?(?=^\S|\Z)", src, re.M | re.S).group(0), ns)

    class Rules:
        def __init__(self, root, ref=None):
            self.E, self.m = E, m

        def all(self, names):
            row = [{"rule": t["rule"], "day": E.ds(t["d"]), "t_in": int(m.T[t["e"]]), "side": int(t["s"]), "ref": float(t["ref"]), "px": float(t["px"]),
                    "why": t["why"], "risk": float(t["risk"])}
                   for t in (tk if as_was else sorted(tk, key=lambda t: (t["e"], B.RULES.index(t["rule"]))))]
            return {"BOOK_B": row, "BOOK_C": row}
    rules = types.ModuleType("rules")
    rules.Rules, rules.usd, rules.COST, rules.T, rules.FEE = Rules, ns["usd"], ns["COST"], ns["T"], ns["FEE"]
    rules.make_root = lambda root: os.makedirs(os.path.join(root, "data"), exist_ok=True)
    os.makedirs(os.path.join(td, "private"), exist_ok=True)
    keep = sys.argv, sys.modules.get("rules"), list(sys.path)
    sys.argv, sys.modules["rules"] = ["live.py", td, "import"], rules
    try:
        s = importlib.util.spec_from_file_location("frozen_live", os.path.join(ROOT, "research", "oldyears29", "live.py"))
        mod = importlib.util.module_from_spec(s)
        s.loader.exec_module(mod)
        mod.trades("new")
    finally:
        sys.argv, sys.path[:] = keep[0], keep[2]
        sys.modules.pop("rules") if keep[1] is None else sys.modules.__setitem__("rules", keep[1])
    return mod, pickle.load(open(os.path.join(td, "private", "live_new.pkl"), "rb"))


def live_weights(mod, d):
    """The weight line of live.py's weights() with the fixed numbers in it (its own run learns them on the old years, which are not here)."""
    F = {f: (1.25, .75) for f in mod.FACTS}
    return np.clip(d.rule.map({"IBX": 1.4377, "NOISE": 1.0028, "O5": .5}).to_numpy() *
                   np.prod([np.where(d[f], *F[f]) for f in mod.FACTS], axis=0), .25, 2.) * .947


def reference() -> dict:
    """{day: [trade]}: the frozen book B, plus "_skipped" (signals against an open trade) and "_full" (the days it may trade)."""
    if not _REF:
        E = frozen()
        m = E.Mkt()
        R = [t for r in B.RULES for t in E.run_rule(m, r)]
        tk, _n, _d = E.book(m, R)
        took = {(t["rule"], t["e"]) for t in tk}

        def row(t):
            return {"rule": t["rule"], "day": E.ds(t["d"]), "j": int(m.M[t["e"]] - 570) // 5 - 1, "d": int(t["s"]), "entry": float(t["ref"]),
                    "exit_j": int(m.M[t["x"]] - 570) // 5, "px": float(t["px"]), "kind": {"TIME": "FLAT"}.get(t["why"], t["why"])}
        for t in tk:
            _REF.setdefault(E.ds(t["d"]), []).append(row(t))
        _REF["_skipped"] = [row(t) for t in R if (t["rule"], t["e"]) not in took]
        _REF["_full"] = {E.ds(m.day[k]) for k in m.rt if m.full[k]}
    return _REF


class Rig(N.Rig):
    """The noise rig with this lane in it: NinjaTrader lists Sim101 next to a real account, a gap fills at the open, a limit fills only
    when the price trades through it, and inside a bar the bad side comes first (the frozen book's way to read a bar)."""

    def __init__(self, td, **kw):
        self.listed, self.list_age = ["Sim101", "Sim104", REAL_NAMES[0]], 0
        super().__init__(td, **kw)
        fk = self.fake
        fk.fill_on_change, fk.inside = True, False

        def move(price):
            fk.price = price
            for oid, o in list(fk.orders.items()):
                if o["state"] not in N_LIVE:
                    continue
                buy = o["action"] == "BUY"
                if o["type"] == "STOPMARKET" and ((price >= o["stop"]) if buy else (price <= o["stop"])):
                    fk._fill(oid, o["qty"] - o["filled"], o["stop"] if fk.inside else price)
                elif o["type"] == "LIMIT" and ((price < o["limit"]) if buy else (price > o["limit"])):
                    fk._fill(oid, o["qty"] - o["filled"], o["limit"] if fk.inside else price)
        fk.move = move

    def cfg(self, **kw):
        json.dump({"nt_folder": self.nd, **kw}, open(self.p(B.CFG_NAME), "w"))

    def S(self):
        return B.load_state(self.root)

    def list_accounts(self, t):
        d = os.path.join(self.nd, "le_feed")
        os.makedirs(d, exist_ok=True)
        with open(os.path.join(d, "accounts.csv"), "w") as fh:
            fh.writelines(f"{n},{int(t) - self.list_age},50000,,,\n" for n in self.listed)

    def tick(self, t):
        self.now[0] = float(t)
        if self.files:
            self.write_files(t)
        self.list_accounts(t)
        r = B.tick(now=float(t), root=self.root, ad=self.ad, feed=self.feed, clock=lambda: self.now[0], wire=self.wire)
        self.ad = r["ad"]
        self.fake.process()
        return r

    def net(self, acct="Sim101"):
        return sum(q[0] for (a, _i), q in self.fake.pos.items() if a == acct)

    def bar(self, day, j, late=1.0, inside=True):
        t = at(day, 9, 30) + 300 * j
        i = int(np.searchsorted(TT, t))
        if i >= len(TT) or TT[i] != t:
            self.tick(t + late)
            return
        o, h, lo, c = (float(DF[k].iat[i]) for k in ("open", "high", "low", "close"))
        self.fake.move(o)
        self.tick(t + late)
        if inside:
            self.fake.inside = True
            for px in ((lo, h) if self.net() >= 0 else (h, lo)):
                self.fake.move(px)
            self.fake.inside = False
            self.tick(t + 150)
        self.fake.price = c

    def entries(self):
        return [x for x in self.sent if ";MARKET;" in x[3]]


from engine.ninjatrader import LIVE_STATES as N_LIVE  # noqa: E402


def mine(T):
    return [{"rule": t["rule"], "day": t["day"], "j": t["j"], "d": t["d"], "entry": t["fill_px"], "exit_j": t.get("exit_j"), "px": t["exit_px"],
             "kind": t.get("kind")} for t in T if t["status"] == "closed" and t.get("filled")]


def compare(M, R):
    """(matched, [what differs]): the same trade = rule, day, entry bar, side, entry price, exit bar, kind; exit price to the tick."""
    k = lambda t: (t["day"], t["rule"], t["j"])  # noqa: E731
    a, b, bad, n = {k(t): t for t in M}, {k(t): t for t in R}, [], 0
    for x in sorted(set(a) | set(b)):
        p, q = a.get(x), b.get(x)
        same = p and q and all(p[f] == q[f] for f in ("d", "entry", "exit_j", "kind")) and abs(p["px"] - q["px"]) < 0.25
        n += bool(same)
        if not same:
            bad.append({"lane": p, "book": q})
    return n, bad


def same(name, M, R):
    n, bad = compare(M, R)
    check(f"{name}: {n} of {len(R)} trades of the frozen book matched, {len(M) - n} extra", n == len(R) == len(M), bad[:3])


# ------------------------------------------------------------------------------------------------ a. the rules
def run_days(days):
    """One worker: these days through the lane -> (trades on the book's days, trades on other days, order lines, what was not sent, left open)."""
    full, T, X, sent, no = reference()["_full"], [], [], [], []
    with tempfile.TemporaryDirectory() as td:
        rig = Rig(td)
        rig.feed.archive = lambda root: DF[(DF["time"] >= rig.now[0] - 120 * 86400) & (DF["time"] < rig.now[0] - 300)]      # what the PC keeps
        for day in days:
            got = rig.day(day)
            (T if day in full else X).extend(mine(got))
            no += [(t["day"], t["rule"], t["j"], t["status"], t["why"]) for t in got if t["status"] != "closed" or not t.get("filled")]
            sent += [(day, *x) for x in rig.sent]
            rig.sent.clear()
        left = rig.net() or rig.ad is not None or bool(L._open_trades(rig.S()))
        slip = {t.get("slip_ticks") for t in B.all_trades(rig.root) if t.get("filled")}
        kept = len([t for t in B.all_trades(rig.root) if t.get("filled")]) == len(T) + len(X)
        size = [{**t["size"], "day": t["day"], "rule": t["rule"], "j": t["j"], "pnl": t["pnl"]} for t in B.all_trades(rig.root) if t.get("filled")]
    return T, X, sent, no, left, slip, kept, size


def stands_aside(t) -> str | None:
    """Trades of the frozen book the lane leaves out on purpose, only before 2026 (--all)."""
    if t["rule"] != "NOISE" and t["day"] < "2021-11-12":
        return "the recorded bars start too late for the 20-session average"
    if t["day"] == "2025-01-10" and t["rule"] == "NOISE":
        return "the exchange was closed on 2025-01-09, a day the calendar does not know: yesterday's close reads as missing"
    if t["rule"] == "IBX" and t["day"][:7] in ("2025-10", "2025-11"):
        return "the news list lacks the month's CPI or jobs day"
    return None


def part_a(since):
    R, t0 = reference(), time.time()
    last = str(dt.datetime.fromtimestamp(int(TT[-1]), L.ET).date())
    days = [str(x.date()) for x in pd.date_range(since, last) if x.weekday() < 5]
    k = min(3, os.cpu_count() or 1)                        # a day never needs the day before it but for bars: split over the CPUs
    parts = [list(x) for x in np.array_split(days, k)]
    with mp.get_context("spawn").Pool(k) as pool:
        out = pool.map(run_days, parts)
    T, X, sent, no = (sum((o[i] for o in out), []) for i in range(4))
    want = [t for d in days for t in R.get(d, [])]
    out_ = [stands_aside(t) for t in want if stands_aside(t)]
    want = [t for t in want if not stands_aside(t)]
    for w in sorted(set(out_)):
        print(f"      left out on purpose, {out_.count(w)} trades: {w}", flush=True)
    print(f"      {len(days)} weekdays, {len(sent)} order lines, {time.time() - t0:.0f} s", flush=True)
    for r in B.RULES:
        same(f"a. {since} to {last}, {B.WORDS[r]}", [t for t in T if t["rule"] == r], [t for t in want if t["rule"] == r])
    skipped = [(t["day"], t["rule"], t["j"]) for t in R["_skipped"] if days[0] <= t["day"]]
    check(f"a. signals not traded = the book's skipped ones ({len(skipped)}), nothing refused or left open", [x[:3] for x in no] == skipped and
          all(x[3] == "skipped" for x in no) and not any(o[4] for o in out) and all(o[6] for o in out), (no, skipped))
    check("a. days outside the book's full sessions: no holiday, no half day (only a day whose recorded bars stop early)",
          all(CAL.early_close(t["day"]) is None and not CAL.full_closure(t["day"]) for t in X), X[:3])
    check("a. every fill at the next 5m open = 0 ticks against the paper log's price", set().union(*(o[5] for o in out)) == {0.0}, [o[5] for o in out])
    check("a. every line names the Sim account or its own order id", all(x[2] in ("Sim101", "") for x in sent), sent[:2])
    ent = [x[1] for x in sent if ";MARKET;" in x[4]]
    check("a. no entry before 10:00 or after 15:05:30", min(ent) >= "10:00:00" and max(ent) < "15:05:31", (min(ent), max(ent)))
    q = [x for x in sent if "15:25:00" <= x[1] < "15:52:00"]
    check("a. 15:25-15:52 ET: only the 15:30 check's stop moves", all(x[3] == "CHANGE" and x[1] < "15:32:00" for x in q), q[:3])
    with tempfile.TemporaryDirectory() as td:
        mod, P = live_py(td)
    size_plans(since, [o[7] for o in out], P["tr"]["BOOK_B"], mod, P["range"])
    check("a. nothing but the close at 15:55 is sent after 15:32", all(x[3] == "CLOSEPOSITION" and x[1].startswith("15:55:0") for x in sent if x[1] >= "15:32"),
          [x for x in sent if x[1] >= "15:32" and x[3] != "CLOSEPOSITION"][:3])


def size_plans(since, parts, d_all, mod, rng):
    """The sizes the lane wrote down while it traded, against live.py's table and formula and SIZE.md's."""
    d_all = d_all.assign(w=live_weights(mod, d_all), j=[(t - int(at(x, 9, 30))) // 300 - 1 for t, x in zip(d_all.t, d_all.day)])
    row, n, bad, roll = {(x.day, x.rule, x.j): x for x in d_all.itertuples()}, 0, [], 0
    for part in parts:                                     # every worker is a lane switched on that day: $25,000, then its own results
        bal = {}
        for t in part:
            bal[t["day"]] = bal.get(t["day"], 0.) + t["live"] * t["pnl"]
        for t in part:
            x = row.get((t["day"], t["rule"], t["j"]))
            if x is None:
                bad.append(("not in live.py's table", t))
                continue
            b = 25000. + sum(v for k, v in bal.items() if k < t["day"])
            want = {"agree": bool(x.agree), "wild": bool(x.wild), "trend": bool(x.trend), "mffu": int(max(1, np.round(3 * 266 / rng[t["day"]]))),
                    "live": int(min(np.floor(b * .01 * x.w / x.risk), np.floor(b / 1000)))}
            w = x.w
            if t["trend"] is None and pcbars.roll_repair(N.MemFeed(None).bars(at(t["day"], 9, 31))[0], "NQ", N.MemFeed(None).contract(at(t["day"], 9, 31)))[1]:
                roll += 1                                  # the weeks after a roll: feed and archive disagree, so this one fact counts 1
                f = {k: want[k] for k in ("agree", "wild")}
                w = float(np.clip(B.WEIGHT[t["rule"]] * np.prod([1.25 if v else .75 for v in f.values()]), .25, 2.) * .947)
                want.update(trend=None, live=int(min(np.floor(b * .01 * w / x.risk), np.floor(b / 1000))))
            n += 1
            if {k: t[k] for k in want} != want or abs(t["weight"] - w) > 1e-4 or abs(t["balance"] - b) > .02:
                bad.append((want, x.w, b, t))
    check(f"s. {since} on: both plans' micros, facts, weight and balance as live.py / SIZE.md have them, {n - len(bad)} of {n} trades ({roll} of them in the weeks after a roll, trend neutral)",
          n and roll < n / 8 and not bad, bad[:3])


def part_size():
    with tempfile.TemporaryDirectory() as td:
        mod, P = live_py(td)
        d = P["tr"]["BOOK_B"]
        d = d[d.day >= "2026-01-01"].reset_index(drop=True)
        w, days = live_weights(mod, d), [x for x in P["days"] if x >= "2026-01-01"]
        check("s. the weight of every 2026 trade", len(d) > 400 and all(abs(B.plan_weight(x.rule, x.agree, x.wild, x.trend) - v) < 1e-12 for x, v in
              zip(d.itertuples(), w)))
        bal, b = {}, 25000.                                # live.py's own $, one account through the year in order
        for day in days:
            g = d[d.day == day]
            b += sum(B.plan_micros(b, w[i], (d.risk[i] - 1.9) / 2 - 1.5) * d.usd[i] for i in g.index)
            bal[day] = b
        end = mod.run(mod.rows(d, days, w), np.arange(len(days))[None], 25000, .01)
        check(f"s. $25,000 through 2026 ends where live.py's run() ends (${b:,.0f})", abs(float(end[0][0]) - b) < 1e-6, (b, end))
        lo = d.risk.min()
        check("s. the edges: under 1 micro = skipped, 1 per $1,000 at most, a lost account trades nothing, never under 1 MFFU micro",
              B.plan_micros(400, 1., 20) == 0 and B.plan_micros(25000, 2., .25) == 25 and B.plan_micros(-50, 1., 5) == 0 and B.mffu_micros(5000) == 1 and
              B.mffu_micros(266) == 3 and lo > 0)
    day = "2026-12-10"
    cut = DF[(DF["time"] < at(day, 9)) & (DF["time"] >= at(day, 9) - 40 * 86400)]
    con = N.MemFeed(None).contract(at(day, 12))
    a, no = B.day_facts(day, cut, con, None), B.day_facts(day, cut, con, None, stored="/no/such/file")
    check("s. bars too short for a fact = None, never a guess (30 days: no 50-day average; no older ranges: no 250-day middle)",
          a["up"] is None and a["wild"] is not None and no["wild"] is None and no["range"] == a["range"], (a, no))
    hole = B.day_facts(day, cut[cut["time"] < at("2026-12-09", 12)], con, None)
    check("s. yesterday cut short: no fact at all from the PC's bars", hole["up"] is None, hole)
    check("s. an unknown fact weighs 1", abs(B.plan_weight("NOISE", None, None, None) - 1.0028 * .947) < 1e-12 and
          abs(B.plan_weight("IBX", True, None, False) - 1.4377 * 1.25 * .75 * .947) < 1e-12)
    day, _j = busy_day()
    with tempfile.TemporaryDirectory() as td:
        rig = Rig(td)
        rig.day(day)
        plain, st = [x[3] for x in rig.sent], B.status_text(rig.root)
        t = B.tiny(rig.root, at(day, 16))
        T = [x for x in rig.S()["trades"] if x.get("filled")]
        check("s. the words and the PC's post show the three totals and the fact the bars are too short for", "in three sizes" in st and "cannot tell the 50-day trend" in st and
              t["ft"] == 1 and t["mf"] == round(sum(x["size"]["mffu"] * x["pnl"] for x in T)) and t["lv"] == round(sum(x["size"]["live"] * x["pnl"] for x in T))
              and all(x["size"]["trend"] is None and x["size"]["live_usd"] == round(x["size"]["live"] * x["pnl"], 2) for x in T), (st, t))
        check("s. every order is still 1 MNQ", all(x.split(";")[4] == "1" for x in plain if x.startswith("PLACE")), plain[:3])
    keep = B.day_facts
    B.day_facts = lambda *a, **k: 1 / 0
    try:
        with tempfile.TemporaryDirectory() as td:
            rig = Rig(td)
            T = rig.day(day)
            same("s. the sums crash: the same trades", mine(T), reference()[day])
            check("s. ... the same order lines, and it says so", [re.sub(r"(LE\d{10})\w{4}", r"\1", x[3]) for x in rig.sent] ==
                  [re.sub(r"(LE\d{10})\w{4}", r"\1", x) for x in plain] and "Size plans stopped" in B.status_text(rig.root) and
                  B.tiny(rig.root, at(day, 16))["ft"] == 9)
    finally:
        B.day_facts = keep


def part_files():
    R = reference()
    s = next(t for t in R["_skipped"])
    with tempfile.TemporaryDirectory() as td:
        rig = Rig(td)
        T = rig.day(s["day"])
        k = [(t["rule"], t["j"], t["why"]) for t in T if t["status"] == "skipped"]
        same(f"a. {s['day']}, the one day a signal came against an open trade", mine(T), R[s["day"]])
        check("a. ... it is skipped, in plain words, and not tried again while the rule would still be in it", len(k) == 1 and
              k[0][:2] == (s["rule"], s["j"]) and "against an open trade" in k[0][2], k)
    day = next(d for d in sorted(R) if "2026-01-05" <= d <= "2026-01-16" and {t["rule"] for t in R[d]} & {"O5", "IBX"})     # after the holidays
    for name, off in (("same prices", 0.0), ("another contract's prices", 212.5), ("no archive", None)):
        with tempfile.TemporaryDirectory() as td:
            rig = Rig(td, files=True)
            rig.write_files(at(day, 9, 28))
            a = DF[(DF["time"] >= at("2025-11-01", 0)) & (DF["time"] < at(day, 9))].copy()
            a[["open", "high", "low", "close"]] += off or 0.0
            p = pcbars.archive_path("NQ", "5m", os.path.join(rig.root, "data", "nt_bars"))
            os.makedirs(os.path.dirname(p), exist_ok=True)
            if off is not None:
                a.to_csv(p, index=False)
            T = rig.day(day)
            av, st = rig.S()["avg"], B.status_text(rig.root)
        if off is None:
            check(f"a. {day}, {name}: the feed's 30 days hold too few sessions: O5 and IBX stand aside and say so", not av["ok"] and all(
                t["rule"] == "NOISE" for t in T) and "sessions held" in st, (av, st))
            continue
        want = B.averages(day, DF[(DF["time"] < at(day, 9)) & (DF["time"] >= at("2025-11-01", 0))], N.MemFeed(None).contract(at(day, 12)))
        same(f"a. {day}, from real feed files + the PC's bar archive ({name})", mine(T), R.get(day, []))
        check("a. ... with the same averages", av["ok"] and want["ok"] and abs(av["atr"] - want["atr"]) < 1e-9 and abs(av["adr"] - want["adr"]) < 1e-9, (av, want))
    with tempfile.TemporaryDirectory() as td:
        rig = Rig(td, drop=[int(t) for d in ("2026-12-01", "2026-12-02", "2026-12-03", "2026-12-04") for t in [at(d, 11)]])
        T = rig.day("2026-12-10")
        check("a. four sessions with a hole in the averages: the big gap and the first-hour break stand aside and say so",
              all(t["rule"] == "NOISE" for t in T) and "missing" in B.status_text(rig.root) and not rig.S()["avg"]["ok"], (T, rig.S()["avg"]))


# ------------------------------------------------------------------------------------------------ b. simulation only
def part_b():
    day = busy_day()[0]
    with tempfile.TemporaryDirectory() as td:
        rig, bad = Rig(td), []
        rig.listed = list(REAL_NAMES[:-1])
        for a in REAL_NAMES[:-1]:
            rig.cfg(on=True, account=a, armed=True, sim=True, force=True)
            r = rig.tick(at(day, 10, 0, 1))
            ok, msg = B.set_switch(True, a, rig.root, now=at(day, 10, 0, 1))
            if B.load_cfg(rig.root)["on"] or "off" not in r or rig.ad is not None or ok or "not a NinjaTrader simulation account" not in msg:
                bad.append((a, msg))
        check("b. a real-looking account in the switch file or on the command line: refused, nothing sent", not bad and not rig.sent, bad)
        made = []
        for a in REAL_NAMES:
            try:
                B.make_adapter({"account": a}, rig.root, rig.nd)
                made.append(a)
            except ValueError as e:
                made += [] if B.NAME in str(e) or not a else [str(e)]
        check("b. no adapter is ever made for one", not made, made)
        ad = B.make_adapter({"account": "Sim101"}, rig.root, rig.nd, clock=lambda: at(day, 11, 0, 1))
        rig.wire(ad)
        for a in REAL_NAMES:
            ad.account = a
            r = ad.send({"side": "buy", "qty": 1, "stop": 26000, "target": 30000, "entry": 26500, "entry_t": int(at(day, 11))})
            w = [ad._write_oif([x], "x") for x in (f"PLACE;{a};MNQ 12-26;BUY;1;MARKET;0;0;DAY;;LEX1;;", f"CLOSEPOSITION;{a};MNQ 12-26;;;;;;;;;;")]
            made += [a] if r.get("ok") or any(x.get("ok") for x in w) else []
        ad.account = "Sim101"
        w = [ad._write_oif([x], "x") for x in (f"PLACE;{REAL_NAMES[0]};MNQ 12-26;BUY;1;MARKET;0;0;DAY;;LEX1;;", "FLATTENEVERYTHING;;;;;;;;;;;;")]
        check("b. the name turned real behind its back, a line for another account, the all-accounts command: no file", not made and not any(
            x.get("ok") for x in w) and not rig.sent and not os.listdir(rig.fake.inc), (made, w))
        ad.release_lock()
    for name, kw in (("a Sim account NinjaTrader does not list", {"listed": [REAL_NAMES[0], "Sim101x"]}), ("an account list 4 minutes old", {"list_age": 240})):
        with tempfile.TemporaryDirectory() as td:
            rig = Rig(td)
            rig.__dict__.update(kw)
            T = rig.day(day)
            check(f"b. {name}: nothing sent, said why", T and all(t["status"] == "refused" and "does not list" in t["why"] for t in T) and not rig.sent, T[:2])
            rig.list_accounts(at(day, 12))
            check("b. ... and it cannot be switched on", not B.set_switch(True, "Sim101", rig.root, now=at(day, 12))[0])
    with tempfile.TemporaryDirectory() as td:
        rig = Rig(td)
        rig.tick(at(day, 9, 28))
        rig.run(day, 0, 6)
        S = rig.S()
        for t in S["trades"]:
            t["account"] = REAL_NAMES[0]
        B.save_state(S, rig.root)
        rig.restart()
        n, err = len(rig.sent), None
        try:
            rig.bar(day, 7)
        except ValueError as e:
            err = str(e)
        check("b. a state file edited to a real account: refused, nothing sent", L._open_trades(S) and err and "simulation" in err and len(rig.sent) == n, err)


# ------------------------------------------------------------------------------------------------ c. several trades on one account
def busy_day():
    """(a 2026 day all three rules held together to 15:55, a bar at which they all are open)."""
    R = reference()
    for d in sorted(x for x in R if x[:4] == "2026"):
        held = {t["rule"]: t for t in R[d] if t["kind"] == "FLAT"}
        if len(held) == 3:
            return d, max(t["j"] for t in held.values()) + 2
    raise SystemExit("no such day")


def up_to(rig, day, j):
    rig.tick(at(day, 9, 28))
    rig.run(day, 0, j)
    return L._open_trades(rig.S())


def part_c():
    day, jj = busy_day()
    R = reference()[day]
    print(f"      {day}: three trades together from bar {jj - 1} on", flush=True)
    with tempfile.TemporaryDirectory() as td:
        rig = Rig(td)
        op = up_to(rig, day, jj)
        stops = [o for o in rig.fake.orders.values() if o["type"] == "STOPMARKET" and o["state"] in N_LIVE]
        check("c. three trades, one side: 3 MNQ, each with its own stop resting", len(op) == 3 and abs(rig.net()) == 3 and len(stops) == 3 and
              sorted(o["stop"] for o in stops) == sorted(t["stop_now"] for t in op), (op, stops))
        rig.restart()
        rig.run(day, jj + 1)
        z = [x for x in rig.sent if x[2] == "CLOSEPOSITION"]
        rig.tick(at(day, 16, 0, 2))
        same("c. restart with three trades open", mine(rig.S()["trades"]), R)
        check("c. ... no second entry, one close at 15:55, flat", len(rig.entries()) == len(R) and len(z) == 1 and z[0][0].startswith("15:55:0") and
              rig.net() == 0 and not [o for o in rig.fake.orders.values() if o["state"] in N_LIVE], z)
    with tempfile.TemporaryDirectory() as td:              # power cut right after an order file, with other trades held
        rig, keep, n = Rig(td), B.save_state, [0]
        last = max(t["j"] for t in R if t["kind"] == "FLAT")
        up_to(rig, day, last)

        def cut(S, root):
            n[0] += 1
            if n[0] == 1:
                return keep(S, root)
            raise OSError("power cut")
        B.save_state = cut
        try:
            rig.bar(day, last + 1, inside=False)
            err = False
        except OSError:
            err = True
        finally:
            B.save_state = keep
        rig.restart()
        rig.run(day, last + 1)
        rig.tick(at(day, 16, 0, 2))
        same("c. a power cut right after the third order went out", mine(rig.S()["trades"]), R)
        check("c. ... every entry once", err and len(rig.entries()) == len(R), (err, rig.entries()))
    with tempfile.TemporaryDirectory() as td:              # one of three closed alone (the noise trade past its moved stop after a restart)
        rig = Rig(td)
        up_to(rig, day, jj)
        S = rig.S()
        x = next(t for t in S["trades"] if t["rule"] == "NOISE" and t["status"] == "open")
        x["stop_raw"] = rig.fake.price + 5 * x["d"]
        B.save_state(S, rig.root)
        n = len(rig.sent)
        rig.bar(day, jj + 1, inside=False)
        rig.tick(at(day, 9, 30) + 300 * (jj + 1) + 10)
        T = {t["id"]: t for t in rig.S()["trades"]}
        check("c. one trade closed alone: the other two stay, with their stops", T[x["id"]]["status"] == "closed" and T[x["id"]]["kind"] == "CLOSED" and
              abs(rig.net()) == 2 and len(L._open_trades(rig.S())) == 2 and [s[2] for s in rig.sent[n:]][:1] == ["CHANGE"] and "CLOSEPOSITION" not in
              [s[2] for s in rig.sent[n:]] and sum(o["type"] == "STOPMARKET" and o["state"] in N_LIVE for o in rig.fake.orders.values()) == 2,
              (T[x["id"]], rig.sent[n:]))
    with tempfile.TemporaryDirectory() as td:              # ... and it does not close alone (NinjaTrader leaves the changed order resting)
        rig = Rig(td)
        up_to(rig, day, jj)
        S = rig.S()
        x = next(t for t in S["trades"] if t["rule"] == "NOISE" and t["status"] == "open")
        x["stop_raw"] = rig.fake.price + 5 * x["d"]
        B.save_state(S, rig.root)
        rig.fake.fill_on_change = False
        t = at(day, 9, 30) + 300 * (jj + 1)
        for s in (1, 10, 25):
            rig.tick(t + s)
        held = abs(rig.net())
        rig.tick(t + 35)
        check("c. one trade that will not close alone: after 30 s everything is closed, nothing left working", held == 3 and rig.net() == 0 and
              not L._open_trades(rig.S()) and not [o for o in rig.fake.orders.values() if o["state"] in N_LIVE], (held, rig.net(), rig.S()["log"][-4:]))
    for name, f, late in (("his KILL SWITCH", lambda r: json.dump({"kill": True}, open(r.p("live_state.json"), "w")), "KILL switch"),
                          ("the lane's KILL file", lambda r: open(r.p(B.KILL_NAME), "w").close(), "KILL file"),
                          ("the phone FLATTEN", lambda r: json.dump({"t": int(r.now[0]) + 1, "day": day}, open(r.p("of_lane_flatten.json"), "w")), "phone")):
        with tempfile.TemporaryDirectory() as td:
            rig = Rig(td)
            up_to(rig, day, jj)
            f(rig)
            n = len(rig.sent)
            rig.run(day, jj + 1)
            rig.tick(at(day, 16, 0, 2))
            T = rig.S()["trades"]
            check(f"c. {name} with three trades open: one close, all flat, no entry after it", [s[2] for s in rig.sent[n:]].count("CLOSEPOSITION") == 1 and
                  rig.net() == 0 and not [s for s in rig.sent[n:] if s[2] == "PLACE"] and all(t["status"] in ("closed", "refused", "skipped") for t in T) and
                  all(late in t["why"] for t in T if t["status"] == "refused"), (rig.sent[n:], T[-3:]))
    with tempfile.TemporaryDirectory() as td:              # NinjaTrader is closed from 15:50 to 16:10
        rig = Rig(td)
        up_to(rig, day, 75)
        rig.fake.running = False
        for t in range(int(at(day, 15, 50)), int(at(day, 16, 10)), 20):
            rig.tick(t)
        held = rig.net()
        rig.fake.running = True
        for t in range(int(at(day, 16, 10)), int(at(day, 16, 13)), 5):
            rig.tick(t)
        check("c. NinjaTrader closed over 15:55: the close is repeated and goes through when it is back", held and rig.net() == 0 and not L._open_trades(
            rig.S()) and not [o for o in rig.fake.orders.values() if o["state"] in N_LIVE], (held, rig.net(), L._open_trades(rig.S())))
        check("c. ... the runner stayed for it and stops afterwards", B.loop_should_stop(rig.root, rig.ad, at(day, 16, 30)) == "done for today", rig.ad)
    first = min(R, key=lambda t: t["j"])
    with tempfile.TemporaryDirectory() as td:              # a bar the PC never got, one hour after the first entry
        hole = int(at(day, 9, 30)) + 300 * (first["j"] + 3)
        rig = Rig(td, drop=[hole])
        T = rig.day(day)
        check("c. a missing bar: no new trade after it, the open ones keep their stops and go flat at 15:55", T and all(t["j"] < first["j"] + 3 for t in T) and
              any("bar is missing" in n["text"] for n in rig.S()["log"]) and rig.net() == 0 and not L._open_trades(rig.S()), T)
    with tempfile.TemporaryDirectory() as td:              # the first bar after a signal arrives 40 s late
        rig = Rig(td)
        rig.tick(at(day, 9, 28))
        rig.run(day, 0, first["j"])
        rig.bar(day, first["j"] + 1, late=40)
        t = rig.S()["trades"][0]
        check("c. a signal seen 40 s after its bar closed is not chased", t["status"] == "refused" and "not chased" in t["why"] and not rig.sent, t)
    with tempfile.TemporaryDirectory() as td:              # the runner itself, second by second: 9:57 to 10:06, then 15:50 to its own end
        rig, t, naps = Rig(td), [0.0], []
        o = next(x for d in sorted(reference()) if d[:4] == "2026" for x in reference()[d] if x["rule"] == "O5" and x["kind"] == "FLAT")

        def sleep(s):
            naps.append(s)
            t[0] += s
            rig.now[0] = t[0]
            i = int(np.searchsorted(TT, t[0], side="right")) - 1
            rig.fake.move(float(DF["open" if t[0] - TT[i] < 150 else "close"].iat[i]))
            rig.fake.process()
        step = lambda now, root, ad, feed: (rig.list_accounts(now), B.tick(now=now, root=root, ad=ad, feed=feed or rig.feed, clock=lambda: rig.now[0],  # noqa: E731
                                                                           wire=rig.wire))[1]
        t[0] = rig.now[0] = at(o["day"], 9, 57)
        B.loop(rig.root, clock=lambda: t[0], sleep=sleep, tick_fn=step, max_runs=200)
        x = next(y for y in rig.S()["trades"] if y["rule"] == "O5")
        check("c. the runner: the 10:00 signal is sent within a second or two of the bar's close", x["status"] == "open" and x["sent_t"] - x["signal_t"] <= 2 and
              set(naps) == {1.0, 5.0}, (x, set(naps)))
        t[0] = rig.now[0] = at(o["day"], 15, 50)
        why = B.loop(rig.root, clock=lambda: t[0], sleep=sleep, tick_fn=step)
        x = next(y for y in rig.S()["trades"] if y["rule"] == "O5")
        check("c. ... started again at 15:50 it closes at 15:55, stops by itself and frees the account", x["kind"] in ("FLAT", "STOP") and why == "done for today" and
              x["exit_t"] <= at(o["day"], 15, 55, 3) and rig.net() == 0 and not L._B._lock_held("Sim101", rig.nd), (x, why))
    with tempfile.TemporaryDirectory() as td:
        rig = Rig(td)
        T = rig.day("2026-11-27") + rig.day("2026-11-26")
        check("c. half day and holiday: no trade, no order, said why", not T and not rig.sent and "half day" in B.status_text(rig.root), B.status_text(rig.root))
    with tempfile.TemporaryDirectory() as td:
        rig = Rig(td)
        json.dump({"on": True, "account": "Sim101"}, open(rig.p("blitz_lane.json"), "w"))
        T = rig.day(day)
        check("c. another practice lane on the same Sim account: refused, nothing sent", T and all("another practice lane" in t["why"] for t in T) and not rig.sent, T[:2])
    if os.name != "nt":
        import fcntl
        with tempfile.TemporaryDirectory() as td:
            rig = Rig(td)
            os.makedirs(os.path.join(rig.nd, "le_locks"))
            fh = open(os.path.join(rig.nd, "le_locks", "Sim101.lock"), "a+")
            fcntl.flock(fh, fcntl.LOCK_EX)
            T = rig.day(day)
            check("c. another process holds the account's lock: refused, nothing sent", T and all("lock" in t["why"] for t in T) and not rig.sent, T[:2])
            fh.close()


# ------------------------------------------------------------------------------------------------ d. news, noise once, words, wiring
def part_d():
    R = reference()
    rows = list(open(B.NEWS, encoding="utf-8"))
    check("d. news list: a Fed day, a plain day, a month it does not cover", B.news("2026-12-09")[0] is True and B.news("2026-12-01")[0] is False and
          B.news("2028-03-01")[0] is None and "2028-03" in B.news("2028-03-01")[1], [B.news(x) for x in ("2026-12-09", "2026-12-01", "2028-03-01")])
    day = next(d for d in sorted(R, reverse=True) if d[0] == "2" and {t["rule"] for t in R[d]} >= {"IBX", "O5"})
    with tempfile.TemporaryDirectory() as td:
        cut, half = os.path.join(td, "cut.csv"), os.path.join(td, "half.csv")
        open(cut, "w").writelines(x for x in rows if not x.startswith(day[:7]))
        open(half, "w").writelines(x for x in rows if not (x.startswith(day[:7]) and "CPI" in x))
        keep = B.NEWS
        try:
            for name, p in (("no entry for the month", cut), ("the month's CPI day missing", half), ("no list at all", os.path.join(td, "none.csv"))):
                B.NEWS = p
                with tempfile.TemporaryDirectory() as t2:
                    rig = Rig(t2)
                    T = rig.day(day)
                    same(f"d. {name}: the first-hour break stands aside, the others trade", mine(T), [t for t in R[day] if t["rule"] != "IBX"])
                    st = B.status_text(rig.root, now=at(day, 12))
                    check("d. ... in plain words, in the log and the PC's post", "first-hour break stands aside" in st and any("stands aside" in n["text"] for n in
                          rig.S()["log"]) and B.tiny(rig.root, at(day, 12))["nl"] == 1, st)
        finally:
            B.NEWS = keep
    day, _jj = busy_day()
    with tempfile.TemporaryDirectory() as td:              # both lanes on, each on its own Sim account, the same NinjaTrader
        rig = Rig(td)
        json.dump({"on": True, "account": "Sim104", "nt_folder": rig.nd}, open(rig.p(L.CFG_NAME), "w"))
        box, tick = {"ad": None}, rig.tick

        def both(t):
            r = tick(t)
            q = L.tick(now=float(t), root=rig.root, ad=box["ad"], feed=rig.feed, clock=lambda: rig.now[0], wire=rig.wire)
            box["ad"] = q["ad"]
            rig.fake.process()
            return r
        rig.tick = both
        T = rig.day(day)
        same("d. both lanes on: this one trades the big gap and the first-hour break only", mine(T), [t for t in R[day] if t["rule"] != "NOISE"])
        nz = [t for t in L.load_state(rig.root)["trades"] if t.get("filled")]
        check("d. ... the noise rule is traded once, by the noise lane, on its own account", len(nz) == sum(t["rule"] == "NOISE" for t in R[day]) and
              {x[1] for x in rig.entries()} == {"Sim101", "Sim104"} and L.NAME in B.status_text(rig.root), nz)
        json.dump({"on": False, "account": "Sim104"}, open(rig.p(L.CFG_NAME), "w"))
        S = L.load_state(rig.root)
        check("d. (off and flat: the noise rule comes back here)", not B.noise_elsewhere(rig.root))
        S["trades"].append({**S["trades"][-1], "id": "x", "status": "open", "d": -1})
        L.save_state(S, rig.root)
        check("d. the noise lane off but still in a trade: still not traded twice, and its side counts", B.noise_elsewhere(rig.root) and
              "skipped" in B._against(rig.S(), rig.root, 1) and B._against(rig.S(), rig.root, -1) is None)
        json.dump({"on": True, "account": "Sim101"}, open(rig.p(L.CFG_NAME), "w"))
        check("d. the noise lane set to this lane's account = busy", L.NAME in (B.busy("Sim101", rig.nd, rig.root) or ""))
    with tempfile.TemporaryDirectory() as td:              # what is on disk before and after
        rig = Rig(td)
        ours = {"data/entry_pause.json": {"until": at(day, 23), "label": "tonight"}, "trading_off.json": {"until": "2027-02-01"},
                "data/live_state.json": {"kill": False}, "data/ninjatrader_state.json": {"legs": []}, "data/keepalive.json": {"on": True}}
        for n, o in ours.items():
            json.dump(o, open(os.path.join(rig.root, n), "w"))
        T = rig.day(day)
        same("d. his entry pause does not stop fake money (as the noise lane)", mine(T), R[day])
        left = set(os.listdir(os.path.join(rig.root, "data"))) - {os.path.basename(n) for n in ours}
        check("d. it writes only its own files and changes none of his", all(n.startswith("book_lane") for n in left) and all(json.load(open(os.path.join(
            rig.root, n))) == o for n, o in ours.items()) and os.listdir(os.path.join(rig.root, "logs")) == ["book_lane_orders.log"], left)
        t = B.tiny(rig.root, at(day, 16))
        txt = json.dumps(t)
        check("d. the PC's post: numbers only, small, no account, no price", len(txt) < 200 and "Sim" not in txt and t["n"] == len(R[day]) == sum(t["r"]) and
              not any(f"{x['fill_px']:.2f}" in txt for x in T), txt)
        sys.path.insert(0, os.path.join(ROOT, "tools"))
        import pc_report as PR
        src = open(os.path.join(ROOT, "tools", "pc_report.py"), encoding="utf-8").read()
        check("d. ... it rides in the core post next to the noise lane's", "bk" in PR.CORE_KEYS and src.count("_bkl.tiny(root, now)") == 1 and
              set(re.search(r'out\["bk"\] = \{k: snap\["bk"\]\.get\(k\) for k in \(([^)]*)\)', src).group(1).replace('"', "").split(", ")) == set(t))
        words = [B.status_text(rig.root), B.set_switch(False, None, rig.root)[1]] + [n["text"] for n in rig.S()["log"]]
        check("d. people read plain names, never another bot's hidden one", all("blitz" not in w.lower() for w in words) and "Big gap:" in words[0], words[0])
    with tempfile.TemporaryDirectory() as td:              # off by default, one runner, started by one line
        rig, started = Rig(td), []

        def k(h, m, day="2026-12-10", **cfg):
            for f in (B.START_NAME, B.RUN_NAME):
                if os.path.exists(rig.p(f)):
                    os.remove(rig.p(f))
            if cfg is not None:
                rig.cfg(**{"on": True, "account": "Sim101", **cfg})
            return B.kick(at(day, h, m), rig.root, popen=lambda a, **kw: started.append(a))
        got = [k(9, 0), k(9, 26), k(15, 10), k(11, 0, on=False), k(11, 0, account=REAL_NAMES[0]), k(11, 0, day="2026-12-12"), k(11, 0, on="yes")]
        check("d. started 09:25-15:05 ET on weekdays, only while on, only for a Sim account", got[:4] == [None, "started", "too late today", "off"] and
              "not a NinjaTrader simulation account" in got[4] and got[5:] == [None, "off"] and len(started) == 1 and started[0][-2:] == ["engine.book_lane", "loop"], got)
        k(11, 0)
        check("d. never started twice", B.kick(at("2026-12-10", 11, 1), rig.root, popen=None) == "starting")
        os.remove(rig.p(B.CFG_NAME))
        check("d. never set up = off, and it does not switch itself on", B.kick(at("2026-12-10", 11, 5), rig.root, popen=None) == "off" and
              B.load_cfg(rig.root)["on"] is False and B.tiny(rig.root) is None and not os.path.exists(rig.p(B.CFG_NAME)))
        lk = B.run_lock(rig.root)
        check("d. one runner only", B.loop(rig.root, max_runs=1) == "already running")
        lk.close()

        def boom(**kw):
            raise RuntimeError("boom")
        t = [at("2026-12-10", 12)]
        B.loop(rig.root, clock=lambda: t[0], sleep=lambda s: t.__setitem__(0, t[0] + s), tick_fn=boom, max_runs=3)
        check("d. the runner survives errors and keeps the last one", "boom" in B.status_text(rig.root))
    keep = B.kick
    try:
        B.kick = boom
        r = OPS.book_lane_kick(time.time())
    finally:
        B.kick = keep
    src = open(os.path.join(ROOT, "engine", "ops_checks.py"), encoding="utf-8").read()
    check("d. an error in the lane ends in the hook; one line calls it", r.startswith("error ") and len(re.findall(r"^\s+book_lane_kick\(now\)", src, re.M)) == 1, r)
    code = open(os.path.join(ROOT, "engine", "book_lane.py"), encoding="utf-8").read().split('"""', 2)[2]
    check("d. the code never names the pause, the keep-alive, the live state or arming", not re.search(
        r"entry_pause|trading_off|import keepalive|keepalive\.|live_state|\"armed\"|LIVE_PHRASE|allow_account", code))
    import subprocess
    r = subprocess.run(["git", "check-ignore", "data/book_lane.json", "data/book_lane_kill", "data/book_lane_nt.json", "logs/book_lane_orders.log"],
                       cwd=ROOT, capture_output=True, text=True)
    check("d. its files are never committed", len(r.stdout.split()) == 4 or r.returncode == 128, r.stdout)
    from engine.argus.beats import read_legs
    from engine.autoupdate import accounts_flat_reason
    with tempfile.TemporaryDirectory() as td:
        os.makedirs(os.path.join(td, "data"))
        json.dump({"legs": [{"status": "protected", "instrument": "MNQ 12-26", "qty": 1, "filled": 1}]}, open(os.path.join(td, "data", B.NT_STATE_NAME), "w"))
        check("d. an open practice trade never holds back the live bot's restart; the PC watch knows it", accounts_flat_reason(td) is None and
              len(read_legs(td, time.time())["legs"]) == 1)


# ------------------------------------------------------------------------------------------------ e. attacks
def part_e(days=24):
    rnd, bad, stats = random.Random(1229), [], {"entries": 0, "restarts": 0, "kills": 0, "dead": 0, "real": 0}
    R = reference()
    pool = [d for d in sorted(R) if d[:4] == "2026" and len(R[d]) >= 2]
    with tempfile.TemporaryDirectory() as td:
        rig = Rig(td)
        for day in rnd.sample(pool, days):
            for n in (B.KILL_NAME, "live_state.json", "of_lane_flatten.json", B.STATE_NAME, B.NT_STATE_NAME, B.NT_STATE_NAME + ".bak"):
                if os.path.exists(rig.p(n)):
                    os.remove(rig.p(n))
            rig.restart()
            rig.fake.orders.clear()
            rig.fake.pos.clear()
            for n in os.listdir(rig.fake.out):
                os.remove(os.path.join(rig.fake.out, n))
            rig.fake._write("Tradovate.txt", "CONNECTED")
            L._LIVE.clear()
            rig.cfg(on=True, account="Sim101")
            rig.sent.clear()
            stop_from, dead = None, 0
            rig.tick(at(day, 9, 28))
            for j in range(78):
                x = rnd.random()
                if x < 0.05:
                    rig.restart()
                    stats["restarts"] += 1
                elif x < 0.06 and j < 70:
                    rig.fake.running, dead = False, rnd.randint(1, 3)
                    stats["dead"] += 1
                elif x < 0.075 and stop_from is None:
                    json.dump({"kill": True}, open(rig.p("live_state.json"), "w")) if rnd.random() < .5 else open(rig.p(B.KILL_NAME), "w").close()
                    stop_from = len(rig.sent)
                    stats["kills"] += 1
                elif x < 0.09:
                    rig.cfg(on=True, account=rnd.choice(REAL_NAMES[:-1]))
                    stats["real"] += 1
                elif x < 0.13:
                    rig.cfg(on=True, account="Sim101")
                try:
                    rig.bar(day, j)
                except Exception as e:  # noqa: BLE001
                    bad.append((day, j, "error", repr(e)))
                dead -= 1
                if dead == 0:
                    rig.fake.running = True
                if abs(rig.net()) > 3:
                    bad.append((day, j, "size", rig.net()))
            rig.fake.running = True
            for t in range(int(at(day, 16)), int(at(day, 16, 3)), 10):
                rig.tick(t)
            ent = rig.entries()
            stats["entries"] += len(ent)
            ids = [x[3].split(";")[10][2:12] for x in ent]       # LE<signal time><tag>...
            bad += [(day, "twice", ids)] if len(ids) != len(set(ids)) else []
            bad += [(day, "account", x) for x in rig.sent if x[1] not in ("Sim101", "")]
            bad += [(day, "entry under a stop", x) for x in rig.sent[stop_from:] if ";MARKET;" in x[3]] if stop_from is not None else []
            bad += [(day, "held", rig.net())] if rig.net() or [o for o in rig.fake.orders.values() if o["state"] in N_LIVE] else []
            bad += [(day, "late", x) for x in rig.entries() if x[0] > "15:05:30"]
    check(f"e. {days} random days ({stats}): never a real account, never twice, never under a KILL, never over 3 MNQ, always flat", not bad and
          stats["entries"] > 20, bad[:4])
    day, jj = busy_day()
    first = min(reference()[day], key=lambda t: t["j"])
    with tempfile.TemporaryDirectory() as td:              # the feed hands over the bar that is still forming, with a wild close
        rig = Rig(td)
        bars = rig.feed.bars

        def forming(now):
            df, w = bars(now)
            t = int(now) // 300 * 300
            if df["time"].iloc[-1] < t:
                x = df.iloc[-1].copy()
                x["time"], x["close"], x["high"], x["low"] = t, x["close"] + 900 * (1 if int(t / 300) % 2 else -1), x["high"] + 900, x["low"] - 900
                df = pd.concat([df, x.to_frame().T], ignore_index=True).astype({"time": "int64"})
            return df, w
        rig.feed.bars = forming
        same("e. a half-finished bar in the feed (900 points off) changes nothing", mine(rig.day(day)), reference()[day])
    with tempfile.TemporaryDirectory() as td:              # KILL lands between the decision and the order file
        rig = Rig(td)
        rig.tick(at(day, 9, 28))
        rig.run(day, 0, first["j"])
        keep = B._send

        def late_kill(S, ad, tr, now, root):
            json.dump({"kill": True}, open(rig.p("live_state.json"), "w"))
            L._LIVE.clear()
            return keep(S, ad, tr, now, root)
        B._send = late_kill
        try:
            rig.bar(day, first["j"] + 1)
        finally:
            B._send = keep
        t = rig.S()["trades"][0]
        check("e. KILL pressed between the decision and the order file: no order", not rig.sent and t["status"] == "refused" and "KILL switch" in t["why"], (rig.sent, t))
    with tempfile.TemporaryDirectory() as td:              # asked straight at the adapter
        rig = Rig(td)
        op = up_to(rig, day, jj)
        d, px, n = op[0]["d"], rig.fake.price, len(rig.sent)
        act = {"qty": 1, "sym": "NQ", "entry": px}
        far = {1: {"side": "buy", "stop": px - 50, "target": px + 900}, -1: {"side": "sell", "stop": px + 50, "target": px - 900}}
        r = [rig.ad.send({**act, **far[-d], "entry_t": 1}), rig.ad.send({**act, **far[d], "entry_t": 2}), rig.ad.send({**act, **far[d], "qty": 4, "entry_t": 3}),
             rig.ad.send({**act, **far[d], "entry_t": op[0]["entry_t"]})]
        check("e. the adapter itself refuses the other side, a 4th contract, 4 at once and the same signal again", not any(x["ok"] for x in r) and
              len(rig.sent) == n and abs(rig.net()) == 3 and len(rig.ad.legs) == 3, r)
        key = next(k for k, q in rig.fake.pos.items() if q[0])
        rig.fake.pos[key][0] += d                          # one more contract by hand on the same Sim account
        rig.fake._write_pos(*key)
        rig.ad.max_micros = 9
        r = rig.ad.send({**act, **far[d], "entry_t": 4})
        check("e. ... and adds nothing to a position it does not know", not r["ok"] and "not the book's own" in r["error"] and len(rig.sent) == n, r)


def one_part(name):
    """A part in its own process -> (what it printed, its results)."""
    import io
    import traceback
    from contextlib import redirect_stdout
    buf, t = io.StringIO(), time.time()
    with redirect_stdout(buf):
        try:
            globals()[name]()
        except Exception:  # noqa: BLE001
            check(f"{name} ran to its end", False, traceback.format_exc()[-900:])
        print(f"      ({name}: {time.time() - t:.0f} s)")
    return buf.getvalue(), list(RES)


def main() -> int:
    with mp.get_context("spawn").Pool(min(3, os.cpu_count() or 1), maxtasksperchild=1) as pool:
        for text, res in pool.imap(one_part, ("part_b", "part_c", "part_d", "part_files", "part_size", "part_e"), chunksize=1):
            print(text, end="", flush=True)
            RES.extend(res)
    part_a("2026-11-01" if "--quick" in sys.argv else "2021-11-08" if "--all" in sys.argv else "2026-01-01")
    bad = [n for n, ok in RES if not ok]
    print(f"\n{len(RES) - len(bad)} of {len(RES)} passed" + (f"; FAILED: {bad}" if bad else ""))
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
