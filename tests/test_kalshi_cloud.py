"""Kalshi K8 cloud PAPER runner (tools/kalshi_cloud.py) on recorded / fixture public answers and a fake clock. No network.

  a. calendar   am / pm legs in ET incl. DST (05:15 ET winter + summer, 06:15 ET on Mar 16, 2027), weekends, the PC's holiday skips
  b. same rules the PC's ClockLoop paper entry and kalshi_clock's walk / contracts / fee give the same row for the same book
  c. skips      price cap, thin book (read again at +30 / +40 s, then skipped), market not open, no ask
  d. stops      the $55 rule through kalshi_clock.check_order: 3 bets a day, day -$8, week -$13.75, -$19.25 from the best, one bet
                per market; the paper-only legs are never gated
  e. settle     won / lost $ (fee in) for UP and DOWN; not settled yet = stays open; a dead session's bet is settled next run
  f. network    a failed read = a 'nodata' row (404 = 'no market'), the run never raises
  g. runs       start early (sleeps to open + 20 s), run twice (idempotent), start late ('missed'), weekend / holiday = nothing
  h. safety     GET only, no auth header, no key, kalshi_live's Api never built, no order words in the code
  i. files      the site file (last 30 rows, totals, stops), --status, --commit builds its commit from ONLY the two files

  python -X utf8 -m tests.test_kalshi_cloud
"""
from __future__ import annotations

import datetime as dt
import json
import os
import re
import shutil
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from engine import kalshi_clock as C  # noqa: E402
from engine import kalshi_live as KL  # noqa: E402
from tools import kalshi_cloud as K  # noqa: E402

RES: list = []
CFG = C.load_config(state_dir=os.path.join(ROOT, "research", "kalshi_cloud"))[0]
DAY = dt.date(2026, 12, 10)            # a Thursday
NOADAPT = tempfile.mkdtemp(prefix="kcloud-noadapt-")


def check(name, cond, info=""):
    RES.append(bool(cond))
    print(f"[{'PASS' if cond else 'FAIL'}] {name}" + ("" if cond else f"  -> {str(info)[:600]}"), flush=True)
    return bool(cond)


def et(day, hh, mm, ss=0):
    return C.et_epoch(day, hh, mm, ss)


# ------------------------------------------------------------------ fixtures in Kalshi's public format (recorded shape)
def market_j(tk, status="active", close_ts=None, result=""):
    return {"market": {"ticker": tk, "event_ticker": tk.rsplit("-", 1)[0], "status": status, "result": result,
                       "close_time": dt.datetime.fromtimestamp(close_ts or 4e9, dt.timezone.utc).isoformat().replace("+00:00", "Z"),
                       "yes_sub_title": "Target Price: 4,200.00"}}


def book_j(yes, no):
    """yes / no BIDS as [(price $, size)]; Kalshi lists them cheapest first."""
    return {"orderbook_fp": {"yes_dollars": [[f"{p:.4f}", f"{s:.2f}"] for p, s in sorted(yes)],
                             "no_dollars": [[f"{p:.4f}", f"{s:.2f}"] for p, s in sorted(no)]}}


DEEP = book_j([(0.45, 300), (0.44, 500)], [(0.47, 300), (0.46, 500)])   # buy YES at 53c, NO at 55c


class Fake:
    """A fake clock + public Kalshi: books by ticker (optionally per read), results by ticker, failures by path."""

    def __init__(self, t0, books=None, results=None, fail=None, status=None):
        self.t, self.books, self.results, self.fail, self.status = t0, books or {}, results or {}, fail or {}, status or {}
        self.reads, self.calls = {}, []

    def clock(self):
        return self.t

    def sleep(self, s):
        self.t += max(0.0, s)

    def get(self, path):
        self.calls.append((round(self.t, 1), path))
        tk = path.split("/")[2]
        for frag, err in self.fail.items():
            if frag in path:
                raise err
        if path.endswith("/orderbook"):
            b = self.books.get(tk, DEEP)
            if isinstance(b, list):
                k = self.reads.get(tk, 0)
                self.reads[tk] = k + 1
                b = b[min(k, len(b) - 1)]
            return b
        res = self.results.get(tk)
        settled = res is not None and res[1] <= self.t
        close = tk_close(tk)
        return market_j(tk, status=self.status.get(tk, "active" if self.t < close else "closed"), close_ts=close,
                        result=res[0] if settled else "")


def tk_close(tk):
    """the close epoch from a ticker like KXGOLD15M-26DEC101700-00 (ET)"""
    m = re.search(r"-(\d\d)([A-Z]{3})(\d\d)(\d\d)(\d\d)-", tk)
    y, mon, d, hh, mm = 2000 + int(m.group(1)), C.MON.index(m.group(2)) + 1, int(m.group(3)), int(m.group(4)), int(m.group(5))
    return et(dt.date(y, mon, d), hh, mm)


def runner(tmp, fake, name="ledger.json"):
    out = []
    r = K.Runner(ledger=os.path.join(tmp, name), site=os.path.join(tmp, "site.json"), cfg=CFG, clock=fake.clock, sleep=fake.sleep,
                 get=fake.get, say=out.append, state_dir=NOADAPT)
    r.out = out
    return r


# ================================================================================================ a. calendar
def part_calendar():
    def hm(day, half):
        return [(KL.et_dt(t).strftime("%H:%M"), ids) for t, ids in K.half_windows(day, half, CFG)]
    check("a1. Thu Dec 10 pm: 16:00 silver DOWN, 16:45 gold UP + silver UP",
          hm(DAY, "pm") == [("16:00", ["silver_1615_down"]), ("16:45", ["gold_1700_up", "silver_1700_up"])], hm(DAY, "pm"))
    check("a2. Thu Dec 10 am: 05:15 gold DOWN + silver DOWN", hm(DAY, "am") == [("05:15", ["gold_0530_down", "silver_0530_down"])], hm(DAY, "am"))
    check("a3. summer (Wed Jul 15, 2026, EDT + BST): still 05:15 ET", hm(dt.date(2026, 7, 15), "am")[0][0] == "05:15", hm(dt.date(2026, 7, 15), "am"))
    check("a4. Tue Mar 16, 2027 (US on summer time, UK not yet): 06:15 ET (London 10:15), pm still 16:00 / 16:45",
          hm(dt.date(2027, 3, 16), "am")[0][0] == "06:15" and [x[0] for x in hm(dt.date(2027, 3, 16), "pm")] == ["16:00", "16:45"],
          (hm(dt.date(2027, 3, 16), "am"), hm(dt.date(2027, 3, 16), "pm")))
    check("a5. Mon Nov 2, 2026 (both back on winter time): 05:15 ET", hm(dt.date(2026, 11, 2), "am")[0][0] == "05:15")
    check("a6. Sat / Sun: nothing", not hm(dt.date(2026, 12, 12), "am") and not hm(dt.date(2026, 12, 13), "pm"))
    check("a7. Thu Dec 24 (CME early close): pm skipped, am kept", not hm(dt.date(2026, 12, 24), "pm") and hm(dt.date(2026, 12, 24), "am"))
    check("a8. Fri Dec 25: both skipped; Mon Dec 28 (UK holiday): am skipped, pm kept",
          not hm(dt.date(2026, 12, 25), "am") and not hm(dt.date(2026, 12, 25), "pm") and not hm(dt.date(2026, 12, 28), "am")
          and hm(dt.date(2026, 12, 28), "pm"))
    check("a9. the half split equals kalshi_clock.windows for a month of days",
          all(K.half_windows(d, "am", CFG) + K.half_windows(d, "pm", CFG) == C.windows(d, CFG)
              for d in (dt.date(2026, 12, 1) + dt.timedelta(days=i) for i in range(120))))
    check("a10. tickers as the PC finds them", C.ticker("KXGOLD15M", et(DAY, 16, 45)) == "KXGOLD15M-26DEC101700-00"
          and C.ticker("KXSILVER15M", et(DAY, 16, 0)) == "KXSILVER15M-26DEC101615-15")
    check("a11. holiday note in plain words", "holiday" in K.skip_note(dt.date(2026, 12, 24), "pm", CFG)
          and "weekend" in K.skip_note(dt.date(2026, 12, 12), "am", CFG))


# ================================================================================================ b. same rules as the PC
class PubFake:
    def __init__(self, m, b):
        self.m, self.b = m, b

    def get(self, path, auth=False):
        assert auth is False
        return self.b if path.endswith("/orderbook") else self.m


def part_same_rules(tmp):
    t0 = et(DAY, 16, 45)
    books = [DEEP, book_j([(0.40, 2), (0.38, 1), (0.36, 50)], [(0.58, 1), (0.55, 2), (0.50, 40)]),
             book_j([(0.30, 100)], [(0.62, 100)]), book_j([(0.48, 3), (0.47, 100)], [(0.51, 3), (0.50, 100)])]
    same = []
    for i, bj in enumerate(books):
        sd = os.path.join(tmp, f"pc{i}")
        os.makedirs(sd, exist_ok=True)
        loop = C.ClockLoop(state_dir=sd, clock=lambda: t0 + 20, poster=lambda *a, **k: True, date_fn=lambda: (t0, None))
        loop.cfg = dict(CFG)
        for lid in ("gold_1700_up", "silver_1700_up"):
            tk = C.ticker(C.LEG[lid]["series"], t0)
            loop.pub = PubFake(market_j(tk, close_ts=t0 + 900), bj)
            loop.entry(t0, [lid], last=True)
            pc = [r for r in C.rows(loop.P["clock_paper"]) if r["leg"] == lid][-1]
            mine = K.decide(lid, t0, market_j(tk, close_ts=t0 + 900), bj, t0 + 20, CFG, [], last=True, state_dir=NOADAPT)
            keys = ("ticker", "side", "ask", "n", "price", "worst", "cost", "fee")
            a, b = {k: pc.get(k) for k in keys}, {k: mine.get(k) for k in keys}
            kind_ok = (pc["status"] == "open") == (mine["kind"] == "bet")
            same.append((a == b and kind_ok, a, b, pc.get("why"), mine.get("why")))
    check("b1. for 4 books x 2 legs the cloud row = the PC's ClockLoop paper row (ticker, side, ask, contracts, price, cost, fee)",
          all(s[0] for s in same), [s for s in same if not s[0]][:2])
    r = K.decide("gold_1700_up", t0, market_j("X", close_ts=t0 + 900), DEEP, t0 + 20, CFG, [], state_dir=NOADAPT)
    check("b2. $2.50 at a 53c ask = 4 contracts, $2.12 + Kalshi's fee 7c (= kalshi_clock.fee)",
          r["n"] == 4 and abs(r["cost"] - 2.12) < 1e-9 and r["fee"] == C.fee(0.53, 4) == 0.07 and r["risk"] == 2.19, r)
    d = K.decide("gold_0530_down", et(DAY, 5, 15), market_j("X", close_ts=et(DAY, 5, 30)), DEEP, et(DAY, 5, 15, 20), CFG, [], state_dir=NOADAPT)
    check("b3. a DOWN leg buys NO from the YES bids (ask 55c), 4 contracts", d["side"] == "no" and d["ask"] == 0.55 and d["n"] == 4, d)


# ================================================================================================ c. skips
def part_skips():
    t0 = et(DAY, 16, 45)
    cap = K.decide("gold_1700_up", t0, market_j("X", close_ts=t0 + 900), book_j([], [(0.25, 100)]), t0 + 20, CFG, [], state_dir=NOADAPT)
    check("c1. ask 75c > the 70c cap: skip with the reason", cap["kind"] == "skip" and "cap" in cap["why"], cap)
    thin = book_j([], [(0.47, 1)])
    w = K.decide("gold_1700_up", t0, market_j("X", close_ts=t0 + 900), thin, t0 + 20, CFG, [], last=False, state_dir=NOADAPT)
    s = K.decide("gold_1700_up", t0, market_j("X", close_ts=t0 + 900), thin, t0 + 40, CFG, [], last=True, state_dir=NOADAPT)
    check("c2. thin book: 'read again' before the last try, 'book too thin' on it", w is None and s["kind"] == "skip" and "thin" in s["why"], (w, s))
    c = K.decide("gold_1700_up", t0, market_j("X", status="closed", close_ts=t0 + 900), DEEP, t0 + 20, CFG, [], state_dir=NOADAPT)
    n = K.decide("gold_1700_up", t0, market_j("X", close_ts=t0 + 900), book_j([(0.4, 10)], []), t0 + 20, CFG, [], state_dir=NOADAPT)
    check("c3. market not open / no ask: skip", c["kind"] == "skip" and "not open" in c["why"] and n["kind"] == "skip" and n["why"] == "no ask", (c, n))


# ================================================================================================ d. stops
def bet(day, lid, pnl=None, cost=2.12, fee=0.07, t=None, res=None):
    open_t = C.leg_open(C.LEG[lid], dt.date.fromisoformat(day))
    key = f"{day}:{lid}"
    rows = [{"key": key, "kind": "bet", "day": day, "leg": lid, "name": C.LEG[lid]["name"], "live_leg": lid in CFG["live_legs"],
             "ticker": C.ticker(C.LEG[lid]["series"], open_t), "side": C.LEG[lid]["side"], "open_t": open_t, "t": open_t + 20,
             "ask": 0.53, "n": 4, "price": cost / 4, "worst": 0.53, "cost": cost, "fee": fee, "risk": round(cost + fee, 2)}]
    if pnl is not None:
        rows.append({"key": key + ":result", "kind": "result", "of": key, "day": day, "leg": lid, "result": res or ("won" if pnl > 0 else "lost"),
                     "pnl": pnl, "t": open_t + 960})
    return rows


def part_stops():
    t0 = et(DAY, 16, 45)
    mk = market_j("X", close_ts=t0 + 900)
    three = bet("2026-12-10", "gold_0530_down", 1.81) + bet("2026-12-09", "gold_1700_up", 1.81)
    # 3 bets today: the 05:15 gold + two fake extra rows on other tickers
    today3 = bet("2026-12-10", "gold_0530_down", 1.81)
    x = bet("2026-12-10", "silver_1700_up")
    x[0].update(key="2026-12-10:x1", ticker="KXSILVER15M-26DEC101000-00")
    y = bet("2026-12-10", "silver_1700_up")
    y[0].update(key="2026-12-10:x2", ticker="KXSILVER15M-26DEC101100-00")
    r = K.decide("gold_1700_up", t0, mk, DEEP, t0 + 20, CFG, today3 + x + y, state_dir=NOADAPT)
    check("d1. 3 bets already today: BETS_DAY skip", r["kind"] == "skip" and r.get("code") == "BETS_DAY", r)
    loss = bet("2026-12-10", "gold_0530_down", -6.0)
    r = K.decide("gold_1700_up", t0, mk, DEEP, t0 + 20, CFG, loss, state_dir=NOADAPT)
    check("d2. -$6 today: a $2.19 bet could reach -$8.19: DAY_STOP (-$8)", r["kind"] == "skip" and r.get("code") == "DAY_STOP", r)
    wk = bet("2026-12-07", "gold_1700_up", -6.0) + bet("2026-12-08", "gold_1700_up", -6.0)
    r = K.decide("gold_1700_up", t0, mk, DEEP, t0 + 20, CFG, wk, state_dir=NOADAPT)
    check("d3. -$12 this week: WEEK_STOP (-$13.75)", r["kind"] == "skip" and r.get("code") == "WEEK_STOP", r)
    dd = bet("2026-12-01", "gold_1700_up", 3.0) + bet("2026-12-02", "gold_1700_up", -9.0) + bet("2026-12-03", "gold_1700_up", -9.0)
    r = K.decide("gold_1700_up", t0, mk, DEEP, t0 + 20, CFG, dd, state_dir=NOADAPT)
    check("d4. -$18 from the best + $2.19 = -$20.19: DD_STOP (-$19.25)", r["kind"] == "skip" and r.get("code") == "DD_STOP", r)
    same = bet("2026-12-10", "gold_1700_up")
    same[0]["key"] = "2026-12-10:other"
    r = K.decide("gold_1700_up", t0, mk, DEEP, t0 + 20, CFG, same, state_dir=NOADAPT)
    check("d5. already a bet on this market: ONE_BET", r["kind"] == "skip" and r.get("code") == "ONE_BET", r)
    r = K.decide("silver_1615_down", et(DAY, 16, 0), market_j("X", close_ts=et(DAY, 16, 15)), DEEP, et(DAY, 16, 0, 20), CFG, loss + wk, state_dir=NOADAPT)
    check("d6. the paper-only silver 16:00 leg is never gated (as the PC's paper ledger)", r["kind"] == "bet" and not r["live_leg"], r)
    v = K.gate_view(K.clock_rows(K.fold(three)), CFG, t0)
    check("d7. the gate's view: $55 + settled - open = balance, bets today counted", v["balance"] == round(55 + 3.62, 2) and v["bets_today"] == 1, v)
    st = K.stops(loss + wk, CFG, t0 + 30)
    check("d8. stops in plain numbers (kalshi_clock.kill_distances): today $6 of $8, week $18 of $13.75",
          st["day"]["used"] == 6.0 and st["day"]["stop"] == 8 and st["week"]["used"] == 18.0, st)


# ================================================================================================ e. settle
def part_settle(tmp):
    t0 = et(DAY, 16, 45)
    r = bet("2026-12-10", "gold_1700_up")[0]
    won = K.result_row(r, market_j(r["ticker"], status="finalized", result="yes"), t0 + 1000)
    lost = K.result_row(r, market_j(r["ticker"], status="finalized", result="no"), t0 + 1000)
    check("e1. UP bet, result yes: won 4 x $1 - $2.12 - $0.07 = +$1.81; result no: -$2.19",
          won["result"] == "won" and won["pnl"] == 1.81 and lost["result"] == "lost" and lost["pnl"] == -2.19, (won, lost))
    d = bet("2026-12-10", "gold_0530_down")[0]
    w2 = K.result_row(d, market_j(d["ticker"], result="no"), t0)
    check("e2. DOWN bet (bought NO), result no: won", w2["result"] == "won" and w2["pnl"] == 1.81, w2)
    check("e3. no result yet: None (stays open)", K.result_row(r, market_j(r["ticker"], status="closed"), t0 + 1000) is None)
    # a bet left open by a dead session: the next run settles it from the public result
    fake = Fake(et(DAY + dt.timedelta(days=1), 4, 58), results={r["ticker"]: ("yes", 0)})
    ru = runner(tmp, fake, "dead.json")
    K.save(bet("2026-12-10", "gold_1700_up"), ru.ledger)
    ru.run("am")
    f = K.fold(K.load(ru.ledger))
    g = [x for x in f if x["key"] == "2026-12-10:gold_1700_up"][0]
    check("e4. yesterday's open bet (session died) is settled by the next morning's run", g["result"] == "won" and g["pnl"] == 1.81, g)


# ================================================================================================ f. network failure
def part_network(tmp):
    t0 = et(DAY, 16, 0)
    fake = Fake(t0 - 300, fail={"KXSILVER15M-26DEC101615-15": K.NoData("URLError: timed out")})
    ru = runner(tmp, fake, "net.json")
    ok = True
    try:
        ru.window(t0, ["silver_1615_down"])
    except Exception as e:  # noqa: BLE001
        ok = e
    rs = K.load(ru.ledger)
    check("f1. a timeout on every try: one 'nodata' row, no exception", ok is True and len(rs) == 1 and rs[0]["kind"] == "nodata"
          and "no data" in rs[0]["why"], (ok, rs))
    check("f2. it tried at +20, +30 and +40 s", sorted({round(c[0] - t0) for c in fake.calls}) == [20, 30, 40], fake.calls)
    fake = Fake(t0 - 5, fail={"/markets/KXSILVER15M": K.NoData("HTTP 404", 404)})
    ru = runner(tmp, fake, "404.json")
    ru.window(t0, ["silver_1615_down"])
    rs = K.load(ru.ledger)
    check("f3. HTTP 404: a 'skip' row 'no market'", rs and rs[0]["kind"] == "skip" and "no market" in rs[0]["why"], rs)
    # the real http_get on a dead network: NoData, never a raise of anything else
    import urllib.request as U
    real = U.urlopen
    U.urlopen = lambda *a, **k: (_ for _ in ()).throw(OSError("network unreachable"))
    try:
        try:
            K.http_get("/markets/X")
            got = None
        except K.NoData as e:
            got = e
    finally:
        U.urlopen = real
    check("f4. http_get on a dead network raises NoData (logged as no data)", isinstance(got, K.NoData), got)
    # settle with the network down: stays open, no crash
    fake = Fake(et(DAY, 17, 0, 30), fail={"/markets/": K.NoData("URLError")})
    ru = runner(tmp, fake, "netsettle.json")
    K.save(bet("2026-12-10", "gold_1700_up"), ru.ledger)
    ru.settle(until=fake.t + 120)
    f = K.fold(K.load(ru.ledger))
    check("f5. settling with the network down: the bet stays open, no crash", f[0]["result"] is None, f)


# ================================================================================================ g. whole runs
def part_runs(tmp):
    t16, t1645 = et(DAY, 16, 0), et(DAY, 16, 45)
    res = {"KXSILVER15M-26DEC101615-15": ("no", t16 + 905), "KXGOLD15M-26DEC101700-00": ("yes", t1645 + 905),
           "KXSILVER15M-26DEC101700-00": ("no", t1645 + 905)}
    fake = Fake(et(DAY, 15, 50), results=res)
    ru = runner(tmp, fake, "run.json")
    ru.run("pm")
    f = K.fold(K.load(ru.ledger))
    t_reads = sorted({round(t - t16) for t, p in fake.calls if p.endswith("15-15/orderbook")})
    check("g1. started 15:50: the 16:00 leg read at exactly +20 s, the 16:45 legs at 16:45:20", t_reads == [20]
          and sorted({round(t - t1645) for t, p in fake.calls if "1700-00/orderbook" in p}) == [20], (t_reads, fake.calls[:6]))
    check("g2. 3 paper bets, all settled: silver DOWN won, gold UP won, silver UP lost",
          [(x["leg"], x["kind"], x["result"]) for x in f] == [("silver_1615_down", "bet", "won"), ("gold_1700_up", "bet", "won"),
                                                              ("silver_1700_up", "bet", "lost")], [(x["leg"], x["kind"], x["result"], x.get("why")) for x in f])
    check("g3. the 16:00 bet settled before the 16:45 entry", [x for x in f if x["leg"] == "silver_1615_down"][0]["settled_t"] < t1645, f[0])
    n = len(K.load(ru.ledger))
    f2 = Fake(et(DAY, 16, 44), results=res)
    ru2 = runner(tmp, f2, "run.json")
    ru2.run("pm")
    check("g4. run twice: nothing bet again, the ledger unchanged", len(K.load(ru.ledger)) == n
          and any("already in the ledger" in x for x in ru2.out), ru2.out)
    check("g5. the second run does not even read the books again", not any(p.endswith("/orderbook") for _, p in f2.calls), f2.calls)
    late = Fake(et(DAY, 16, 50), results=res)
    ru3 = runner(tmp, late, "late.json")
    ru3.run("pm")
    f3 = K.fold(K.load(ru3.ledger))
    check("g6. started at 16:50: every pm leg is a 'missed' skip (no late bet at a stale price)",
          len(f3) == 3 and all(x["kind"] == "skip" and "missed" in x["why"] for x in f3), f3)
    wk = Fake(et(dt.date(2026, 12, 12), 15, 50))
    ru4 = runner(tmp, wk, "weekend.json")
    ru4.run("pm")
    check("g7. Saturday: nothing read, nothing written, says why", not wk.calls and not K.load(ru4.ledger)
          and any("weekend" in x for x in ru4.out), ru4.out)
    far = Fake(et(DAY, 0, 30))
    ru5 = runner(tmp, far, "far.json")
    ru5.run("am")
    check("g8. --run am started at 00:30 (5 h early): does not sit waiting, says so", not far.calls and any("start nearer" in x for x in ru5.out), ru5.out)
    a, b = K.load(ru.ledger), bet("2026-12-11", "gold_1700_up", 1.81)
    m = K.merge(a, b + a + K.load(ru3.ledger))
    check("g9. merge of two ledgers keeps every row once, the first copy of a key wins (a bet is never replaced by a later 'missed')",
          len(m) == len(a) + 2 and [x["kind"] for x in m if x["key"] == "2026-12-10:gold_1700_up"] == ["bet"], [x["key"] for x in m])


# ================================================================================================ h. safety
def part_safety(tmp):
    src = open(os.path.join(ROOT, "tools", "kalshi_cloud.py"), encoding="utf-8").read()
    code = "\n".join(line for line in src.splitlines() if not line.strip().startswith("#"))
    bad = [w for w in ("POST", "method=", "Authorization", "KALSHI-ACCESS", "private_key", "load_key", ".sign(", "KL.Api", "C.ClockLoop",
                       "arm_state", "KL.arm", "PHRASE", "/portfolio", "/orders", "live_api", "send(") if w in code]
    check("h1. the code has no POST, no auth header, no key, no order endpoint, no live switch", not bad, bad)
    import urllib.request as U
    seen = []

    class R:
        def __init__(self, b):
            self.b = b

        def read(self):
            return self.b

        def __enter__(self):
            return self

        def __exit__(self, *a):
            return False
    real = U.urlopen
    U.urlopen = lambda req, timeout=None: (seen.append(req), R(json.dumps(DEEP).encode()))[1]
    built = []
    real_api = KL.Api
    KL.Api = lambda *a, **k: built.append(1)
    try:
        ru = K.Runner(ledger=os.path.join(tmp, "safe.json"), site=os.path.join(tmp, "safe_site.json"), cfg=CFG,
                      clock=Fake(et(DAY, 16, 0, 20)).clock, sleep=lambda s: None, say=lambda *_: None, state_dir=NOADAPT)
        ru.window(et(DAY, 16, 0), ["silver_1615_down"])
    finally:
        U.urlopen = real
        KL.Api = real_api
    hdrs = [{k.lower() for k in r.headers} for r in seen]
    check("h2. every request is a plain GET to Kalshi's public API, no auth / signature header",
          seen and all(r.get_method() == "GET" and r.data is None and r.full_url.startswith(KL.API_BASE + "/markets/") for r in seen)
          and all(not ({"authorization", "kalshi-access-key", "kalshi-access-signature", "cookie"} & h) for h in hdrs), [(r.get_method(), r.full_url, r.headers) for r in seen])
    check("h3. kalshi_live's Api (the order client) is never built", not built)


# ================================================================================================ i. files
def part_files(tmp):
    ru = runner(tmp, Fake(et(DAY, 17, 30)), "files.json")
    rs = []
    for i in range(20):
        d = (dt.date(2026, 11, 2) + dt.timedelta(days=i)).isoformat()
        rs += bet(d, "gold_1700_up", 1.81 if i % 3 else -2.19) + bet(d, "silver_1615_down", -2.19)
    K.save(rs, ru.ledger)
    out = K.write_site(rs, CFG, et(DAY, 17, 30), ru.site)
    blob = json.dumps(out)
    check("i1. site file: last 30 rows, totals for the live legs and all legs, the stops",
          len(out["rows"]) == 30 and out["live_legs"]["bets"] == 20 and out["all_legs"]["bets"] == 40 and "day" in out["stops"], out["live_legs"])
    check("i2. site file is public-safe (no key / account / order id fields)",
          not re.search(r"order_id|key_id|account|member|private", blob, re.I), re.findall(r"order_id|key_id|account|member|private", blob, re.I))
    lines = K.status_lines(rs, CFG, et(DAY, 17, 30))
    check("i3. --status in plain words: bets, won %, net $, stops", "won (" in lines[1] and "Stops:" in lines[3], lines)
    calls = []

    class P:
        def __init__(self, rc=0, out=""):
            self.returncode, self.stdout, self.stderr = rc, out, ""

    def fake_run(cmd, **kw):
        calls.append((cmd, kw.get("env", {}).get("GIT_INDEX_FILE") if kw.get("env") else None))
        a = cmd[3:]
        if a[:1] == ["rev-parse"]:
            return P(0, "basesha" if a[1] == "FETCH_HEAD" else "oldtree")
        if a[:1] == ["show"]:
            return P(128)
        if a[:1] == ["write-tree"]:
            return P(0, "newtree")
        if a[:1] == ["hash-object"]:
            return P(0, "blob" + str(len(calls)))
        if a[:1] == ["commit-tree"]:
            return P(0, "newcommit")
        if a[:1] == ["diff"]:
            return P(0, " 2 files changed")
        return P(0, "")
    led, site = os.path.join(ROOT, "research", "kalshi_cloud", "t_ledger.json"), os.path.join(ROOT, "research", "kalshi_cloud", "t_site.json")
    try:
        K.save(rs, led)
        said = []
        ok = K.commit(dry=False, say=said.append, run=fake_run, ledger=led, site=site, cfg=CFG)
        upd = [c for c, _ in calls if c[3:4] == ["update-index"]]
        push = [c for c, _ in calls if c[3:4] == ["push"]]
        check("i4. --commit: fetch pc, a scratch index with ONLY the two files, commit on top of pc, push <commit>:pc",
              ok and len(upd) == 2 and {u[-1].split(",")[-1] for u in upd} == {"research/kalshi_cloud/t_ledger.json", "research/kalshi_cloud/t_site.json"}
              and push and push[0][-1] == "newcommit:refs/heads/pc" and push[0][-2] == K.REPO_URL
              and all(ix for c, ix in calls if c[3:4] in (["read-tree"], ["update-index"], ["write-tree"], ["commit-tree"])), (calls, said))
        calls.clear()
        said = []
        ok = K.commit(dry=True, say=said.append, run=fake_run, ledger=led, site=site, cfg=CFG)
        check("i5. --commit --dry-run: shows the commit, never commits or pushes", ok and not [c for c, _ in calls if c[3:4] in (["commit-tree"], ["push"])]
              and any("DRY RUN" in s for s in said), said)
        calls.clear()

        def refuse_first(cmd, **kw):
            r = fake_run(cmd, **kw)
            if cmd[3:4] == ["push"] and sum(1 for c, _ in calls if c[3:4] == ["push"]) == 1:
                return P(1)
            return r
        ok = K.commit(dry=False, say=lambda *_: None, run=refuse_first, ledger=led, site=site, cfg=CFG)
        a1 = K.run_lock("selftest")
        a2 = K.run_lock("selftest")
        check("i7. a second --run of the same half on this machine does not start (lock)", a1 is not None and a2 is None, (a1, a2))
        if hasattr(a1, "close"):
            a1.close()
        import email.utils
        import time as _t
        fast = K.synced_clock(date_fn=lambda: (_t.time(), email.utils.formatdate(_t.time() - 12, usegmt=True)), say=lambda *_: None)
        same = K.synced_clock(date_fn=lambda: (_t.time(), email.utils.formatdate(_t.time(), usegmt=True)), say=lambda *_: None)
        down = K.synced_clock(date_fn=lambda: (_ for _ in ()).throw(OSError("down")), say=lambda *_: None)
        check("i8. the clock: 12 s fast is corrected by Kalshi's Date header (as the PC), in sync / no answer = as is",
              11 <= _t.time() - fast() <= 13.5 and same is _t.time and down is _t.time, _t.time() - fast())
        check("i6. a refused push (pc moved): fetched again and retried once", ok and sum(1 for c, _ in calls if c[3:4] == ["fetch"]) == 2
              and sum(1 for c, _ in calls if c[3:4] == ["push"]) == 2, calls)
    finally:
        for p in (led, site):
            try:
                os.remove(p)
            except OSError:
                pass


def part_pages(tmp):
    """j. the live site's copy: only kalshi/cloud_paper.json, a refused push retried once, a failed clone never raises."""
    site = os.path.join(tmp, "site_copy.json")
    with open(site, "w", encoding="utf-8") as f:
        f.write('{"v": 1, "rows": []}')
    calls = []

    class P:
        def __init__(self, rc=0, out=""):
            self.returncode, self.stdout, self.stderr = rc, out, ""

    def fake(refuse=0, clone_rc=0, changed=True):
        pushes = []

        def run(cmd, **kw):
            calls.append(cmd)
            if cmd[1] == "clone":
                os.makedirs(cmd[-1], exist_ok=True)
                return P(clone_rc)
            a = cmd[3:]
            if a[:1] == ["diff"]:
                return P(0, K.PAGES_REL + "\n" if changed else "")
            if a[:1] == ["push"]:
                pushes.append(1)
                return P(1 if len(pushes) <= refuse else 0)
            return P(0, "")
        return run
    said = []
    ok = K.pages_push(site, say=said.append, run=fake())
    adds = [c for c in calls if c[3:4] == ["add"]]
    commits = [c for c in calls if "commit" in c]
    check("j1. --commit also puts ONLY kalshi/cloud_paper.json on the live site (sparse clone of the site repo, add/commit that path, push)",
          ok and calls[0][1] == "clone" and K.PAGES_URL in calls[0] and "--sparse" in calls[0]
          and adds == [adds[0]] and adds[0][-1] == K.PAGES_REL and commits and commits[0][-1] == K.PAGES_REL, (calls, said))
    calls.clear()
    ok = K.pages_push(site, say=said.append, run=fake(refuse=1))
    check("j2. a refused site push: pull --rebase, pushed once more", ok and sum(1 for c in calls if c[3:4] == ["push"]) == 2
          and any(c[3:5] == ["pull", "--rebase"] for c in calls), calls)
    calls.clear()
    said = []
    ok = K.pages_push(site, say=said.append, run=fake(clone_rc=128))
    check("j3. no access to the site repo: one plain line, False, nothing pushed, never raises",
          ok is False and not [c for c in calls if c[3:4] == ["push"]] and "clone failed" in said[-1], said)
    calls.clear()
    ok = K.pages_push(site, say=said.append, run=fake(changed=False))
    check("j4. the site already has these rows: no commit, no push", ok and not [c for c in calls if "commit" in c or c[3:4] == ["push"]], calls)


def main():
    tmp = tempfile.mkdtemp(prefix="kalshicloud-")
    try:
        part_calendar()
        part_same_rules(tmp)
        part_skips()
        part_stops()
        part_settle(tmp)
        part_network(tmp)
        part_runs(tmp)
        part_safety(tmp)
        part_files(tmp)
        part_pages(tmp)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
        shutil.rmtree(NOADAPT, ignore_errors=True)
    bad = RES.count(False)
    print(f"\n{len(RES) - bad}/{len(RES)} passed")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
