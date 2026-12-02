"""The next six weeks on the real dates (wave-calendar 2026-12-02): the December -> March roll, the CME holiday hours and the
Tier-1 news days the bot meets between Wed 2026-12-02 and Fri 2027-01-29. Read-only checks; temp dirs only.

    python -X utf8 -m tests.test_calendar_6wk

  A. every place that names the front contract agrees, day by day (orders engine/ninjatrader.nt_instrument for MNQ / NQ / MES /
     ES, engine/tradovate.front_month, the order-flow recorder engine/tickrec.front_names, roll_watch / roll_auto / ops_checks):
     12-26 (Z6) through Wed 12-09, 03-27 (H7) from Thu 12-10 00:00 ET, the 3rd-Friday expiry Fri 12-18 never traded; the
     LE_TickRec.cs twin keeps the same rule (8 days before, strict <).
  B. the CME hours: Thu 12-24 halt 13:15 (entries to 12:59, flat 13:10), Fri 12-25 and Fri 2027-01-01 closed from 18:00 ET the
     evening before to the Sunday 18:00 open, Thu 12-31 a full day (flat 15:55), Mon 2027-01-18 halt 13:00; every other weekday
     the 15:55 flat; live.market_open (FEED STALE / gap alarms) says the same.
  C. the Tier-1 days on file (NFP 12-04, FOMC 12-09, CPI 12-10 = roll day, FOMC minutes 12-30, NFP 01-08, CPI 01-13, FOMC 01-27),
     the bot's news switch OFF by default (LIT / ATLAS trade through news: research/writeups/news-playbook-2026-11-26.md), and
     the phone line no longer says "STAND DOWN" when nothing stands down.
"""
from __future__ import annotations

import datetime as dt
import os
import re
import sys
from zoneinfo import ZoneInfo

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

ET = ZoneInfo("America/New_York")
RESULTS = []
START, END = dt.date(2026, 12, 2), dt.date(2027, 1, 29)
ROLL = dt.date(2026, 12, 10)


def check(name, ok, detail=""):
    RESULTS.append((name, bool(ok)))
    print(f"  [{'PASS' if ok else 'FAIL'}] {name}" + ("" if ok else f"  -> {str(detail)[:600]}"), flush=True)


def ts(y, m, d, hh=0, mm=0):
    return int(dt.datetime(y, m, d, hh, mm, tzinfo=ET).timestamp())


def days():
    d = START
    while d <= END:
        yield d
        d += dt.timedelta(days=1)


def t_contracts():
    print("A. the roll: one contract everywhere, switching Thu 2026-12-10 00:00 ET", flush=True)
    from engine.ninjatrader import nt_instrument
    from engine.tradovate import front_month
    from engine.tickrec import front_names
    from engine import ops_checks, roll_auto, roll_watch
    bad = []
    for d in days():
        old = d < ROLL
        mm = "12-26" if old else "03-27"
        want = {"MNQ": f"MNQ {mm}", "NQ": f"NQ {mm}", "MES": f"MES {mm}", "ES": f"ES {mm}"}
        got = {r: nt_instrument(r, d) for r in want}
        if got != want:
            bad.append((d, "nt_instrument", got))
        if front_month("MNQ", d) != ("MNQZ6" if old else "MNQH7") or front_month("NQ", d) != ("NQZ6" if old else "NQH7"):
            bad.append((d, "tradovate", front_month("MNQ", d)))
        if front_names(["NQ", "ES"], d) != [f"NQ {mm}", f"ES {mm}"]:
            bad.append((d, "tickrec", front_names(["NQ", "ES"], d)))
    check("Dec 2 .. Jan 29: orders (MNQ / NQ / MES / ES), Tradovate codes and the order-flow recorder all on 12-26 / Z6 through "
          "Wed 12-09 and on 03-27 / H7 from Thu 12-10", not bad, bad[:5])

    fri3 = dt.date(2026, 12, 1) + dt.timedelta(days=(4 - dt.date(2026, 12, 1).weekday()) % 7 + 14)
    check("expiry Fri 2026-12-18 (3rd Friday); the roll is 8 days before it, on Thu 12-10; no day from the roll to the expiry "
          "names the expiring contract",
          fri3 == dt.date(2026, 12, 18) and fri3 - dt.timedelta(days=8) == ROLL
          and all(nt_instrument("MNQ", ROLL + dt.timedelta(days=i)) == "MNQ 03-27" for i in range(0, 9)))

    nr = [roll_watch.next_roll(START), ops_checks.next_roll(START)]
    ok = all(x == (ROLL, "MNQ 12-26", "MNQ 03-27") for x in nr) and roll_auto.roll_day(START) == ROLL
    ok = ok and roll_auto.last_roll_day(dt.date(2026, 12, 11)) == ROLL and roll_watch.next_roll(ROLL)[0] == dt.date(2027, 3, 11)
    check("roll_watch / ops_checks / roll_auto all say Thu 2026-12-10 (MNQ 12-26 -> MNQ 03-27); the next one is Thu 2027-03-11",
          ok, (nr, roll_auto.roll_day(START)))

    # the boundary minute: the adapter's order contract follows the ET wall-clock date
    from engine import ninjatrader as NT
    ad = object.__new__(NT.NinjaTraderAdapter)
    ad.sym, ad.inst_override = "NQ", {"micro": None, "mini": None}
    clk = [ts(2026, 12, 9, 23, 59) + 59]
    ad.clock = lambda: clk[0]
    a = ad._instruments()["micro"]
    clk[0] = ts(2026, 12, 10, 0, 0)
    b = ad._instruments()["micro"]
    check("adapter: Wed 12-09 23:59:59 ET orders MNQ 12-26, Thu 12-10 00:00:00 ET orders MNQ 03-27 (no position is open then: "
          "LIT / ATLAS enter from 02:00 and are flat by 15:55)", (a, b) == ("MNQ 12-26", "MNQ 03-27"), (a, b))

    p = NT.contract_problem
    check("roll guard on the roll day: chart left on 12-26 -> no entry; chart on 03-27 -> entry; NQ chart on 03-27 with MNQ "
          "orders -> entry",
          p("MNQ 12-26", ["MNQ 03-27"]) and p("MNQ 03-27", ["MNQ 03-27"]) is None and p("NQ 03-27", ["MNQ 03-27"]) is None)

    cs = open(os.path.join(ROOT, "ninjatrader", "LE_TickRec.cs"), encoding="utf-8").read()
    m = re.search(r"public static string FrontName\(string root, DateTime d\)(.*?)\n        \}", cs, re.S)
    body = m.group(1) if m else ""
    check("LE_TickRec.cs FrontName keeps the Python rule (3rd Friday, switch ON the day 8 days before: d < fri3 - 8)",
          "AddDays(-8)" in body and "d.Date < fri3.AddDays(-8)" in body and "+ 14" in body, body[:300])


def t_hours():
    print("B. CME hours Dec 2 .. Jan 29 (ET)", flush=True)
    from engine import cme_calendar as C
    from engine.live import market_open
    special = {dt.date(2026, 12, 24): (False, 795, 780, 790), dt.date(2026, 12, 25): (True, None, 955, 955),
               dt.date(2027, 1, 1): (True, None, 955, 955), dt.date(2027, 1, 18): (False, 780, 765, 775)}
    bad = []
    for d in days():
        if d.weekday() >= 5:
            continue
        r = C.route_limits(d, 955)
        want = special.get(d, (False, None, 955, 955))
        if (r["closed"], r["halt"], r["entry_cut"], r["flat"]) != want:
            bad.append((d, r))
    check("route_limits: Thu 12-24 halt 13:15 / last entry 12:59 / flat 13:10, Fri 12-25 + Fri 01-01 closed, Mon 01-18 halt 13:00 / "
          "flat 12:55, Thu 12-31 and every other weekday the 15:55 flat", not bad, bad)

    cases = [((2026, 12, 24, 13, 14), True), ((2026, 12, 24, 13, 15), False), ((2026, 12, 24, 18, 30), False),
             ((2026, 12, 25, 10, 0), False), ((2026, 12, 27, 17, 59), False), ((2026, 12, 27, 18, 0), True),
             ((2026, 12, 31, 15, 54), True), ((2026, 12, 31, 16, 59), True), ((2026, 12, 31, 18, 0), False),
             ((2027, 1, 1, 12, 0), False), ((2027, 1, 3, 18, 0), True), ((2027, 1, 18, 12, 59), True),
             ((2027, 1, 18, 13, 0), False), ((2026, 12, 10, 0, 0), True), ((2026, 12, 9, 17, 30), False)]
    bad = [(c, market_open(ts(*c))) for c, want in cases if market_open(ts(*c)) != want]
    check("market open/closed minute by minute at each edge: Christmas Eve halt 13:15, shut Thu 18:00 -> Sun 12-27 18:00, New Year's "
          "Eve full day then shut 18:00 -> Sun 01-03 18:00, MLK halt 13:00 (no false FEED STALE alarms)", not bad, bad)

    # the adapter's own entry gate and flat time (the one every lane routes through)
    from engine import ninjatrader as NT
    ad = object.__new__(NT.NinjaTraderAdapter)
    ad.flat_mod = 955
    fl = {d: ad._flat_today(dt.datetime(d.year, d.month, d.day, 12, 0, tzinfo=ET)) for d in
          (dt.date(2026, 12, 24), dt.date(2026, 12, 31), dt.date(2027, 1, 18), dt.date(2026, 12, 10))}
    ent = ad._flat_today(dt.datetime(2026, 12, 24, 12, 0, tzinfo=ET), entry=True)
    check("NinjaTrader adapter: flat 13:10 on 12-24, 15:55 on 12-31 and on the roll day, 12:55 on 01-18; entries stop 13:00 on 12-24",
          fl == {dt.date(2026, 12, 24): 790, dt.date(2026, 12, 31): 955, dt.date(2027, 1, 18): 775, dt.date(2026, 12, 10): 955}
          and ent == 780, (fl, ent))

    ip = C.idle_plan("2026-12-21", ts(2026, 12, 22, 9, 0))
    check("MFFU 7-day rule over Christmas: last trade Mon 12-21 -> sessions to the 12-27 deadline are Tue 12-22, Wed 12-23 and the "
          "half day Thu 12-24 (Fri 12-25 closed)", ip["sessions_left"] == 3 and ip["last_session"] == "2026-12-24" and ip["holiday"], ip)


def t_news():
    print("C. Tier-1 news Dec .. Jan", flush=True)
    from engine import news, guards
    evs = {(e["date"], e["time_et"], e["event"][:4]) for e in news.historical_events(("high",))}
    want = [("2026-12-04", "08:30", "Non-"), ("2026-12-09", "14:00", "FOMC"), ("2026-12-10", "08:30", "CPI "),
            ("2026-12-30", "14:00", "FOMC"), ("2027-01-08", "08:30", "Non-"), ("2027-01-13", "08:30", "CPI "),
            ("2027-01-27", "14:00", "FOMC")]
    miss = [w for w in want if w not in evs]
    check("data/news/events.csv has NFP 12-04, FOMC 12-09 14:00, CPI 12-10 08:30 (the roll day), FOMC minutes 12-30, NFP 01-08, "
          "CPI 01-13, FOMC 01-27", not miss, miss)
    check("the bot's news entry block (guards.py 'news') is OFF by default: LIT and ATLAS trade through news days",
          guards.DEFAULTS["news"] is False)
    g = news.guard(now=ts(2026, 12, 10, 8, 25), params={}, vol={}, events=[
        {"t": ts(2026, 12, 10, 8, 30), "event": "CPI (consumer inflation)", "impact": "high"}])
    t_off, t_on, t_fomc = news.alert_text(g["reasons"], False), news.alert_text(g["reasons"], True), \
        news.alert_text(["FOMC day: no afternoon trades"], False)
    check("the news phone line: no 'STAND DOWN' when the bot keeps trading; says so; says 'block is ON' when guards 'news' is on; "
          "the FOMC line no longer claims 'no afternoon trades'; 'News window over' when it ends",
          g["reasons"] and "STAND DOWN" not in t_off and "keeps trading" in t_off and "CPI" in t_off and "block is ON" in t_on
          and "no afternoon" not in t_fomc and "FOMC day" in t_fomc and news.alert_text([], False) == "News window over",
          (t_off, t_on, t_fomc))
    # wave-calendar-rt: 12-30 is the FOMC MINUTES day: guard() says "FOMC day" from 13:00 (any event named FOMC), so the phone
    # line must not call it a rate decision
    g30 = news.guard(now=ts(2026, 12, 30, 13, 5), params={}, vol={}, events=[
        {"t": ts(2026, 12, 30, 14, 0), "event": "FOMC minutes (Dec meeting)", "impact": "high"}])
    t30 = news.alert_text(g30["reasons"], False)
    check("FOMC minutes day 12-30: the phone line says 'FOMC day' and the 14:00 ET release, never 'decision'",
          g30["reasons"] and "FOMC day" in t30 and "14:00 ET" in t30 and "decision" not in t30.lower(), t30)
    # wave-calendar-rt: drive the real LiveBot._refresh_guard (not only its source text): a reason change sends the honest line,
    # with "block is ON" only when this bot's guards "news" is on; a broken news feed never raises out of the poll
    from engine import live as L
    sent, errs = [], []
    keep = (news.background_refresh, news.ff_calendar, news.volatility, news.guard)
    try:
        news.background_refresh = lambda *a, **k: None
        news.ff_calendar = lambda *a, **k: []
        news.volatility = lambda *a, **k: {}
        news.guard = lambda now=None, params=None, **k: {"allowed": False, "reasons": ["News blackout: CPI at 08:30 ET"]}
        texts = []
        for gcfg in ({}, {"news": True}):
            b = object.__new__(L.LiveBot)
            b.cfg, b.state_path, b._guard_key = {"params": {}, "guards": gcfg}, "/nonexistent/state.json", "clear"
            b.clock = lambda: ts(2026, 12, 10, 8, 20)
            b._log = lambda *a, **k: None
            b._alert = lambda msg, kind=None, *a, **k: sent.append((msg, kind))
            b._note_error = lambda m: errs.append(m)
            b._refresh_guard()
            texts.append(sent[-1][0] if sent else "")
        news.guard = lambda *a, **k: (_ for _ in ()).throw(RuntimeError("feed down"))
        b._guard_key = "x"
        b._refresh_guard()
        ok = (len(sent) == 2 and all(k == "guard" for _, k in sent) and "keeps trading" in texts[0] and "block is ON" in texts[1]
              and "STAND DOWN" not in "".join(texts) and errs and "feed down" in errs[-1])
    except Exception as e:
        ok, texts = False, [repr(e)]
    finally:
        news.background_refresh, news.ff_calendar, news.volatility, news.guard = keep
    check("LiveBot._refresh_guard really sends it: info-only line with guards 'news' OFF, 'block is ON' with it ON; a news error "
          "goes to the error note, never out of the poll", ok, (texts, sent, errs))
    src = open(os.path.join(ROOT, "engine", "live.py"), encoding="utf-8").read()
    check("engine/live.py sends that line (no hard-coded 'STAND DOWN' left)", "news.alert_text(" in src and "STAND DOWN" not in src)


def main():
    for f in (t_contracts, t_hours, t_news):
        try:
            f()
        except Exception as e:
            import traceback
            traceback.print_exc()
            check(f"{f.__name__} crashed", False, e)
    n = sum(ok for _, ok in RESULTS)
    print(f"\ncalendar 6 weeks: {n}/{len(RESULTS)} checks passed")
    return 0 if n == len(RESULTS) else 1


if __name__ == "__main__":
    sys.exit(main())
