"""Data hub 10, Rates & Fed (day-1219-newhubs, tools/hubs/rates_build.py -> nq/hubs/rates.json). Offline: fixtures and a fake fetcher,
no network, no data files.
  a. Treasury CSV -> the curve: 11 maturities, oldest first, a blank cell filled from the nearest maturity, a short row dropped; the
     summary: 2s10s / 3m10s in bp, inverted flag, streak, the 10-year's week move
  b. the Fed's meeting calendar page -> decision days (the last day of each meeting, an "Apr/May 30-1" meeting in May, notation votes
     skipped, the year from its section)
  c. the statement redline: unchanged sentences stay "same"; a changed one is word-diffed (removed "-", added "+"); a brand-new sentence
     is "add", a dropped one "del"; the rate range and the action read from the text
  d. NQ on decision days from 1h bars: 14:00 -> 16:00 ET, its range, -> 16:00 next day; % on the unadjusted price; future days skipped
  e. build(): each failed source keeps its last good part ("kept old"); --offline fetches nothing; the next decision is the first
     calendar day from today
  f. the output carries no $ amount, account word or bot name; the committed rates.json (if any) passes the same and has id "rates"
  h. day-1220-hubs-rates: TIPS real yields (Treasury's real yield curve CSV) -> rows + the 10-year real yield and breakeven; the 2s10s
     in plain words (inverted / steepening / flattening / steady, bull or bear); "headline" + "story" (plain sentences, no $ / account /
     bot word); fomc.next_at = 2 PM ET of the next decision; data_day = the curve's last day; a failed real fetch keeps the old rows
  g. static: a generic User-Agent, only treasury.gov + federalreserve.gov, never an account file, never the bot

  python -X utf8 -m tests.test_rates_build        # < 1 s
"""
from __future__ import annotations

import datetime as dt
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from tools.hubs import rates_build as R  # noqa: E402

RES = []
NOW = dt.datetime(2026, 12, 19, 20, 0, tzinfo=R.ET)
BANNED = re.compile(r"\$\s?\d|\bbalance|\bprofit|\bpayout|\bdrawdown|\bto pass\b|\bfunded\b|\beval\b|\baccount|\b(LIT|ATLAS|Zlarior|BLITZ|Rapid|EMA)\b", re.I)
HEAD = 'Date,"1 Mo","1.5 Month","2 Mo","3 Mo","4 Mo","6 Mo","1 Yr","2 Yr","3 Yr","5 Yr","7 Yr","10 Yr","20 Yr","30 Yr"'


def check(name, ok, detail=""):
    RES.append(bool(ok))
    print(f"[{'PASS' if ok else 'FAIL'}] {name}" + ("" if ok else f"  -> {str(detail)[:400]}"))


def csv_text(days, y2=4.0, y10=4.2, blank=False):
    out = [HEAD]
    for k, d in enumerate(days):
        v = [3.9, 3.9, 3.9, 3.95, 3.95, 4.0, 4.0, y2, 4.05, 4.1, 4.15, y10 + 0.01 * k, 4.5, 4.6]
        cells = [f"{x:.2f}" for x in v]
        if blank and k == 0:
            cells[0] = ""                                                  # 1 Mo missing that day
        out.append(f"{d.month:02d}/{d.day:02d}/{d.year}," + ",".join(cells))
    out.append("12/31/2026,4.0,,,,,,,,,,,,")                               # a short row
    return "\n".join(out[:1] + list(reversed(out[1:])))                    # the Treasury file is newest first


RHEAD = 'Date,"5 YR","7 YR","10 YR","20 YR","30 YR"'


def real_text(days, r10=1.8, blank=False):
    out = [RHEAD]
    for k, d in enumerate(days):
        cells = [f"{x:.2f}" for x in (1.5, 1.6, r10 + 0.005 * k, 2.0, 2.1)]
        if blank and k == 0:
            cells[1] = ""
        out.append(f"{d.month:02d}/{d.day:02d}/{d.year}," + ",".join(cells))
    out.append("12/31/2026,1.5,1.6,,2.0,2.1")                                # no 10-year: dropped
    return "\n".join(out[:1] + list(reversed(out[1:])))


def a_curve():
    days = [dt.date(2026, 12, 1) + dt.timedelta(days=i) for i in range(30) if (dt.date(2026, 12, 1) + dt.timedelta(days=i)).weekday() < 5]
    rows = R.read_curve([csv_text(days, blank=True)])
    check("a. one row a day, oldest first, the short row dropped", [r[0] for r in rows] == [d.isoformat() for d in days], [r[0] for r in rows][:3])
    check("a. 11 maturities (1.5 / 2 / 4 month columns left out)", all(len(r) == 12 for r in rows) and rows[1][1:4] == [3.9, 3.95, 4.0], rows[1])
    check("a. a blank cell takes the nearest maturity", rows[0][1] == 3.95, rows[0][:3])
    s = R.curve_summary(rows)
    n = len(rows)
    check("a. 2s10s in bp, not inverted", s["s210"] == round((4.2 + 0.01 * (n - 1) - 4.0) * 100) and not s["inverted"], s)
    check("a. the 10-year's week move", s["bp10_wk"] == 5, s)
    inv = R.read_curve([csv_text(days, y2=4.6)])
    si = R.curve_summary(inv)
    check("a. an inverted curve: flag, inverted days, streak", si["inverted"] and si["inv_days"] == len(inv) and si["streak"] == len(inv), si)


CAL = """<h4><a id="1">2027 FOMC Meetings</a></h4>
<div class="fomc-meeting__month col"><strong>January</strong></div><div class="fomc-meeting__date col">26-27</div>
<div class="fomc-meeting__month col"><strong>March</strong></div><div class="fomc-meeting__date col">16-17*</div>
<h4><a id="2">2026 FOMC Meetings</a></h4>
<div class="fomc-meeting__month col"><strong>October</strong></div><div class="fomc-meeting__date col">27-28</div>
<div class="fomc-meeting__month col"><strong>December</strong></div><div class="fomc-meeting__date col">8-9*</div>
<h4><a id="3">2025 FOMC Meetings</a></h4>
<div class="fomc-meeting__month col"><strong>August</strong></div><div class="fomc-meeting__date col">22 (notation vote)</div>
<div class="fomc-meeting__month col"><strong>Apr/May</strong></div><div class="fomc-meeting__date col">30-1</div>
<div class="fomc-meeting__month col"><strong>December</strong></div><div class="fomc-meeting__date col">9-10*</div>"""


def b_calendar():
    days = R.fomc_calendar(CAL)
    check("b. decision days from the calendar, oldest first", days == ["2025-05-01", "2025-12-10", "2026-10-28", "2026-12-09", "2027-01-27", "2027-03-17"], days)


PREV = ["The Committee decided to maintain the target range for the federal funds rate at 3-3/4 to 4 percent.",
        "Inflation remains elevated.",
        "The accumulation of more information will help the Committee determine the policy stance."]
NEW = ["The Committee decided to raise the target range for the federal funds rate by 1/4 percentage point to 4 to 4-1/4 percent.",
       "Inflation remains elevated.",
       "Financial conditions have tightened sharply across many markets this autumn."]


def c_redline():
    r = R.redline(PREV, NEW)
    ks = [x["k"] for x in r["s"]]
    check("c. unchanged / changed / new / dropped sentences", ks.count("same") == 1 and ks.count("chg") == 1 and ks.count("add") == 1 and ks.count("del") == 1, ks)
    chg = next(x for x in r["s"] if x["k"] == "chg")
    rem = " ".join(w for op, w in chg["w"] if op == "-"); add = " ".join(w for op, w in chg["w"] if op == "+")
    check("c. word diff: 'maintain' removed, 'raise' added", "maintain" in rem and "raise" in add and "decided to" in " ".join(w for op, w in chg["w"] if op == "="), chg["w"])
    check("c. counts", r["n"] == {"same": 1, "chg": 1, "add": 1, "del": 1}, r["n"])
    check("c. rate range + action from the text", R.rate_range([NEW[0]]) == "4 to 4-1/4%" and R.rate_action([NEW[0]]) == "raised"
          and R.rate_action([PREV[0]]) == "held", (R.rate_range([NEW[0]]), R.rate_action([NEW[0]])))


def et_epoch(d, hour):
    return int(dt.datetime(d.year, d.month, d.day, hour, tzinfo=R.ET).timestamp())


def bars_for(days, bump=None, adj=-500.0):
    t, o, h, l, c, a = [], [], [], [], [], []
    for d in days:
        for hr in range(9, 17):
            px = (bump or {}).get((d, hr), 20000.0)
            t.append(et_epoch(d, hr)); o.append(px); h.append(px + 4); l.append(px - 4); c.append(px); a.append(adj)
    return {"t": t, "o": o, "h": h, "l": l, "c": c, "adj": a}


def d_moves():
    d, nd = dt.date(2026, 12, 9), dt.date(2026, 12, 10)
    bars = bars_for([dt.date(2026, 12, 8), d, nd], bump={(d, 14): 20080.0, (d, 15): 20060.0, (nd, 15): 19900.0})
    from tools.hubs import earnings_build as E
    ix = E.index_et(bars)
    mv = R.fomc_moves(bars, ix, ["2026-12-08", "2026-12-09", "2027-01-27"], dt.date(2026, 12, 19))
    m = next((x for x in mv if x["d"] == "2026-12-09"), None)
    check("d. 14:00 -> 16:00 ET move in points", m and m["mv"] == 60.0, m)
    check("d. range of the 2 hours (from the 14:00 price)", m and m["rng"] == 20084.0 - 20000.0, m)
    check("d. next day 16:00", m and m["nx"] == -100.0, m)
    check("d. % on the unadjusted price", m and m["pre"] == 20500.0 and abs(m["pct"] - 60 / 20500 * 100) < 1e-3, m)
    check("d. a future decision day is skipped", all(x["d"] < "2026-12-19" for x in mv), [x["d"] for x in mv])


def e_build():
    days = [dt.date(2025, 12, 1) + dt.timedelta(days=i) for i in range(400) if (dt.date(2025, 12, 1) + dt.timedelta(days=i)).weekday() < 5]
    days = [x for x in days if x <= dt.date(2026, 12, 18)]
    t25 = csv_text([x for x in days if x.year == 2025]); t26 = csv_text([x for x in days if x.year == 2026])
    r25 = real_text([x for x in days if x.year == 2025]); r26 = real_text([x for x in days if x.year == 2026])
    feed = ("<rss><item><title>Federal Reserve issues FOMC statement</title><link><![CDATA[https://www.federalreserve.gov/newsevents/pressreleases/monetary20261209a.htm]]></link></item>"
            "<item><title>Federal Reserve issues FOMC statement</title><link>https://www.federalreserve.gov/newsevents/pressreleases/monetary20261028a.htm</link></item></rss>")
    page = lambda paras: ('<div id="article">' + "".join(f"<p>{p}</p>" for p in paras) + "<p>For media inquiries, call.</p></div>")
    calls = []

    def fetcher(url):
        calls.append(url)
        if "daily_treasury_real_yield_curve" in url:
            return (r25 if "/2025/" in url else r26).encode()
        if "daily-treasury-rates" in url:
            return (t25 if "/2025/" in url else t26).encode()
        if "fomccalendars" in url:
            return CAL.encode()
        if url.endswith("press_monetary.xml"):
            return feed.encode()
        if "monetary20261209a" in url:
            return page(NEW).encode()
        if "monetary20261028a" in url:
            return page(PREV).encode()
        raise OSError("unexpected " + url)
    bars = bars_for(days)
    import time as _t
    sl, _t.sleep = _t.sleep, (lambda s: None)
    try:
        res = R.build(None, now=NOW, fetcher=fetcher, bars=bars)
        bad = R.build(res, now=NOW, fetcher=lambda u: (_ for _ in ()).throw(OSError("down")), bars=bars)
        off = R.build(res, offline=True, now=NOW, fetcher=lambda u: (_ for _ in ()).throw(AssertionError("fetched offline")), bars=bars)
    finally:
        _t.sleep = sl
    check("e. every source ok, only the expected hosts", all(v == "ok" for v in res["sources"].values()) and len(calls) == 8, (res["sources"], calls))
    check("e. curve kept to the last 260 sessions, newest last", len(res["curve"]) == min(260, len(days)) and res["curve"][-1][0] == "2026-12-18", len(res["curve"]))
    check("e. the next decision: the first calendar day from today", res["fomc"]["next"] == "2027-01-27", res["fomc"]["next"])
    check("e. the statement redline + range + action", res["fomc"]["latest"] == "2026-12-09" and res["fomc"]["prev"] == "2026-10-28"
          and res["fomc"]["red"]["n"]["chg"] == 1 and res["fomc"]["range"] == "4 to 4-1/4%" and res["fomc"]["action"] == "raised", res["fomc"])
    check("e. NQ moves on past decision days in the bars", [m["d"] for m in res["nq"]["moves"]] == ["2025-12-10", "2026-10-28", "2026-12-09"], res["nq"]["moves"])
    check("e. a failed fetch keeps every last good part", all(v.startswith("kept old") for v in bad["sources"].values())
          and bad["curve"] == res["curve"] and bad["fomc"]["red"] == res["fomc"]["red"] and bad["fomc"]["days"] == res["fomc"]["days"], bad["sources"])
    check("e. --offline fetches nothing", all(v.startswith("offline") for v in off["sources"].values()) and off["curve"] == res["curve"])
    check("h. real yields kept to 260 sessions, newest last, with a summary", len(res["real"]["rows"]) == min(260, len(days))
          and res["real"]["rows"][-1][0] == "2026-12-18" and res["real"]["summary"]["r10"] == res["real"]["rows"][-1][3], res.get("real", {}).get("summary"))
    rs = res["real"]["summary"]
    check("h. breakeven = nominal 10-year - real 10-year", abs(rs["be10"] - (res["summary"]["y10"] - rs["r10"])) < 1e-6, rs)
    check("h. a failed real fetch keeps the old rows", bad["real"]["rows"] == res["real"]["rows"] and bad["sources"]["real"].startswith("kept old"), bad["sources"])
    check("h. next_at = 2 PM ET on the next decision day", res["fomc"]["next_at"] == "2027-01-27T14:00:00-05:00" and res["fomc"]["upcoming"][0] == "2027-01-27", res["fomc"].get("next_at"))
    check("h. data_day = the curve's last day", res["data_day"] == "2026-12-18", res.get("data_day"))
    check("h. headline + story: plain sentences", isinstance(res.get("headline"), str) and res["headline"].startswith("The yield curve is ")
          and res["headline"].endswith(".") and res["story"].startswith("The curve says ") and "Jan 27" in res["headline"], (res.get("headline"), res.get("story")))
    return res


def h_notes():
    base = dt.date(2026, 9, 1)
    days = [base + dt.timedelta(days=i) for i in range(120) if (base + dt.timedelta(days=i)).weekday() < 5]

    def rows(f2, f10):
        return [[d.isoformat()] + [4.0, 4.0, 4.0, 4.0, f2(k), 4.0, 4.0, 4.0, f10(k), 4.5, 4.6] for k, d in enumerate(days)]
    n = len(days)
    st = R.curve_note(rows(lambda k: 4.0, lambda k: 4.2 + (0.003 * (k - (n - 22)) if k >= n - 22 else 0)))
    check("h. 10-year up faster: steepening, bear steepener", st["state"] == "steepening" and st["kind"] == "bear steepener" and st["bp_1m"] >= 5, st)
    fl = R.curve_note(rows(lambda k: 4.0, lambda k: 4.3 - (0.004 * (k - (n - 22)) if k >= n - 22 else 0)))
    check("h. 10-year down faster: flattening, bull flattener", fl["state"] == "flattening" and fl["kind"] == "bull flattener", fl)
    bs = R.curve_note(rows(lambda k: 4.0 - (0.005 * (k - (n - 22)) if k >= n - 22 else 0), lambda k: 4.2))
    check("h. 2-year down faster: steepening, bull steepener", bs["state"] == "steepening" and bs["kind"] == "bull steepener", bs)
    iv = R.curve_note(rows(lambda k: 4.6, lambda k: 4.2))
    check("h. 2-year above the 10-year: inverted", iv["state"] == "inverted" and iv["s210"] == -40 and "Inverted" in iv["text"], iv)
    sd = R.curve_note(rows(lambda k: 4.0, lambda k: 4.2))
    check("h. no change: steady", sd["state"] == "steady" and sd["kind"] == "", sd)
    summ = R.curve_summary(rows(lambda k: 4.6, lambda k: 4.2))
    head, story = R.curve_story(summ, iv, {"r10": 1.9, "be10": 2.3}, "2027-01-27", {"abs_mv": 150.0, "base": {"abs_mv": 60.0}}, dt.date(2027, 1, 27))
    check("h. inverted story + Fed-day headline", "inverted" in head and "the Fed decides today" in head and "2.5x" in story and "1.90%" in story, (head, story))
    txt = head + " " + story + " " + " ".join(x["text"] + x["why"] for x in (st, fl, bs, iv, sd))
    check("h. notes carry no $ amount, account word or bot name", not BANNED.search(txt), (BANNED.search(txt) or [""])[0])
    rr = R.read_real([real_text(days[:5], blank=True)])
    check("h. real CSV: oldest first, a row without the 10-year dropped, a blank cell takes the nearest maturity",
          [r[0] for r in rr] == [d.isoformat() for d in days[:5]] and rr[0][2] in (1.5, 1.8) and all(len(r) == 6 for r in rr), rr[:2])


def f_clean(res):
    txt = json.dumps(res, ensure_ascii=False)
    check("f. built output: no $ amount, account word or bot name", not BANNED.search(txt), (BANNED.search(txt) or [""])[0])
    p = os.path.join(ROOT, "tools", "web_public", "nq", "hubs", "rates.json")
    if os.path.exists(p):
        with open(p, encoding="utf-8") as fh:
            raw = fh.read()
        d = json.loads(raw)
        check("f. committed rates.json: id, curve, clean", d.get("id") == "rates" and len(d.get("curve", [])) >= 30 and not BANNED.search(raw),
              (BANNED.search(raw) or [""])[0])


def g_static():
    src = open(os.path.join(ROOT, "tools", "hubs", "rates_build.py"), encoding="utf-8").read()
    check("g. generic User-Agent, no name or email", R.UA.startswith("olympus-scout/") and "@" not in R.UA)
    hosts = set(re.findall(r"https://([\w.-]+)/", src))
    check("g. only free public hosts", hosts <= {"home.treasury.gov", "www.federalreserve.gov"}, hosts)
    check("g. never an account file, never the bot", not re.search(r"trades\.json|money/|truth\.json|accounts\.json|board\.json|engine\.|import engine|live_model", src))


def main():
    a_curve(); b_calendar(); c_redline(); d_moves(); res = e_build(); f_clean(res); h_notes(); g_static()
    print(f"{sum(RES)}/{len(RES)} passed")
    return 0 if all(RES) else 1


if __name__ == "__main__":
    sys.exit(main())
