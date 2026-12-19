"""Data hub 09, Earnings radar (day-1219-newhubs, tools/hubs/earnings_build.py -> nq/hubs/earnings.json). Offline: fixtures and a fake
fetcher, no network, no data files.
  a. SEC submissions -> release times: only 8-K item 2.02 accepted after the 16:00 ET close on a weekday (a pre-market 2.02, a 10-Q, a
     weekend filing are dropped); two 2.02s close together (TSLA's deliveries note + its print) keep the later; older than 3 years out
  b. the next print: the same quarter a year earlier + 52 weeks (most recent such print), never in the past; labelled "expected"
  c. NQ reaction from 1h bars: 16:00 ET -> 16:00 ET next trading day (a holiday skipped), the first hour, by 09:00, the range, and % on
     the UNADJUSTED price (roll gaps removed)
  d. build(): a company whose fetch fails keeps its last good release list ("kept old"); --offline fetches nothing; the older-page fetch
     happens only when the recent block stops short of 3 years; summary + baseline
  e. the output carries no $ amount, account word or bot name; the committed earnings.json (if any) passes the same and has id "earnings"
  f. static: a generic User-Agent (no name, no email), only data.sec.gov, never an account file, never the bot

  python -X utf8 -m tests.test_earnings_build        # < 1 s
"""
from __future__ import annotations

import datetime as dt
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from tools.hubs import earnings_build as E  # noqa: E402

RES = []
NOW = dt.datetime(2026, 12, 19, 20, 0, tzinfo=E.ET)
BANNED = re.compile(r"\$\s?\d|\bbalance|\bprofit|\bpayout|\bdrawdown|\bto pass\b|\bfunded\b|\beval\b|\baccount|\b(LIT|ATLAS|Zlarior|BLITZ|Rapid|EMA)\b", re.I)


def check(name, ok, detail=""):
    RES.append(bool(ok))
    print(f"[{'PASS' if ok else 'FAIL'}] {name}" + ("" if ok else f"  -> {str(detail)[:400]}"))


def sub(rows, files=None):
    """a submissions doc: rows = [(form, filingDate, acceptanceDateTime UTC 'Z', items)]"""
    return {"filings": {"recent": {"form": [r[0] for r in rows], "filingDate": [r[1] for r in rows],
                                   "acceptanceDateTime": [r[2] for r in rows], "items": [r[3] for r in rows]},
                        "files": files or []}}


def et_epoch(d: dt.date, hour: int) -> int:
    return int(dt.datetime(d.year, d.month, d.day, hour, tzinfo=E.ET).timestamp())


def bars_for(days, base=20000.0, adj=0.0, bump=None):
    """1h bars 09:00-16:00 ET on each day; close of the 15:00 bar = base + 10 * day index; bump {(day, hour): close}"""
    t, o, h, l, c, a = [], [], [], [], [], []
    for k, d in enumerate(days):
        for hr in range(9, 17):
            px = (bump or {}).get((d, hr), base + 10 * k + (hr - 15))
            t.append(et_epoch(d, hr)); o.append(px - 1); h.append(px + 5); l.append(px - 5); c.append(px); a.append(adj)
    return {"t": t, "o": o, "h": h, "l": l, "c": c, "adj": a}


def a_releases():
    today = dt.date(2026, 12, 19)
    rows = [("8-K", "2026-10-28", "2026-10-28T20:05:00.000Z", "2.02,9.01"),      # 16:05 EDT: kept
            ("8-K", "2026-10-02", "2026-10-02T13:04:00.000Z", "2.02,9.01"),      # 09:04: a pre-market note, dropped
            ("8-K", "2026-10-06", "2026-10-06T20:40:00.000Z", "2.02,9.01"),      # 16:40 but 22 days before the print: the print wins
            ("10-Q", "2026-10-29", "2026-10-29T20:05:00.000Z", ""),              # not an 8-K
            ("8-K", "2026-08-01", "2026-08-01T20:05:00.000Z", "2.02"),           # a Saturday
            ("8-K", "2026-07-29", "2026-07-29T20:10:00.000Z", "2.02,9.01"),      # kept
            ("8-K", "2026-07-15", "2026-07-15T20:10:00.000Z", "5.02"),           # not 2.02
            ("8-K", "2026-01-28", "2026-01-28T21:04:00.000Z", "2.02,9.01"),      # 16:04 EST: kept
            ("8-K", "2022-01-26", "2022-01-26T21:04:00.000Z", "2.02,9.01")]      # older than 3 years
    got = E.releases([sub(rows)], today)
    check("a. after-close 2.02 8-Ks only, one a quarter, 3 years", [x[:10] for x in got] == ["2026-01-28", "2026-07-29", "2026-10-28"], got)
    check("a. times in ET (EST in January, EDT in October)", got[0].endswith("16:04-05:00") and got[2].endswith("16:05-04:00"), got)


def b_next():
    rel = ["2025-01-29T16:05", "2025-04-30T16:05", "2025-07-30T16:05", "2025-10-29T16:05", "2026-01-28T16:05", "2026-04-29T16:05",
           "2026-07-29T16:05", "2026-10-28T16:05"]
    n, basis = E.next_expected(rel, dt.date(2026, 12, 19))
    check("b. next = the same quarter last year + 52 weeks", n == "2027-01-27" and basis == "2026-01-28", (n, basis))
    n2, _ = E.next_expected(rel, dt.date(2027, 2, 10))
    check("b. never in the past", n2 and n2 >= "2027-02-10", n2)
    check("b. too few prints: no guess", E.next_expected(rel[:3], dt.date(2026, 12, 19)) == (None, None))


def c_reaction():
    d0, d1, d2 = dt.date(2026, 11, 25), dt.date(2026, 11, 27), dt.date(2026, 11, 30)           # Thanksgiving 11-26: no bars
    bars = bars_for([d0, d1, d2], base=20000.0, adj=-1000.0,
                    bump={(d0, 16): 20050.0, (d1, 9): 20120.0, (d1, 15): 20200.0})
    ix = E.index_et(bars)
    r = E.reaction(bars, ix, d0)
    check("c. next trading day after a holiday", r and r["nd"] == "2026-11-27", r)
    check("c. move = 16:00 -> next 16:00 in points", r and r["mv"] == 200.0, r)
    check("c. % on the unadjusted price (21000 before the roll gap)", r and abs(r["pct"] - 200.0 / 21000.0 * 100) < 1e-3 and r["pre"] == 21000.0, r)
    check("c. first hour and by-9:00 moves", r and r["ah"] == 50.0 and r["gap"] == 119.0, r)
    check("c. range covers every bar of the window", r and r["rng"] == (20200.0 + 5) - 20000.0, r)
    check("c. a missing 16:00 bar: no reaction", E.reaction(bars, ix, dt.date(2026, 11, 26)) is None)


def d_build():
    days, d = [], dt.date(2024, 1, 2)
    while d <= dt.date(2026, 12, 18):
        if d.weekday() < 5:
            days.append(d)
        d += dt.timedelta(days=1)
    bars = bars_for(days)
    quarters = ["2024-01-31", "2024-04-30", "2024-07-31", "2024-10-30", "2025-01-29", "2025-04-30", "2025-07-30", "2025-10-29",
                "2026-01-28", "2026-04-29", "2026-07-29", "2026-10-28"]
    rows = [("8-K", q, q + "T21:30:00.000Z", "2.02,9.01") for q in quarters]     # 16:30 EST / 17:30 EDT
    calls = []

    def fetcher(url):
        calls.append(url)
        if "CIK0001318605" in url and "submissions-001" not in url:
            raise OSError("boom")                                                   # TSLA fails tonight
        if "CIK0000320193.json" in url:                                                # AAPL: the recent block stops in 2025, one older page
            return json.dumps(sub(rows[5:], files=[{"name": "CIK0000320193-submissions-001.json"}])).encode()
        if "submissions-001" in url:
            return json.dumps({"form": [r[0] for r in rows[:5]], "filingDate": [r[1] for r in rows[:5]],
                               "acceptanceDateTime": [r[2] for r in rows[:5]], "items": [r[3] for r in rows[:5]]}).encode()
        return json.dumps(sub(rows)).encode()
    old = {"cos": [{"tick": "TSLA", "releases": ["2025-10-22T16:41", "2026-01-28T16:41", "2026-04-22T16:41", "2026-07-22T16:41"]}]}
    import time as _t
    sl, _t.sleep = _t.sleep, (lambda s: None)
    try:
        res = E.build(old, now=NOW, fetcher=fetcher, bars=bars)
        off = E.build(res, offline=True, now=NOW, fetcher=lambda u: (_ for _ in ()).throw(AssertionError("fetched offline")), bars=bars)
    finally:
        _t.sleep = sl
    cos = {c["tick"]: c for c in res["cos"]}
    check("d. 8 companies built", len(res["cos"]) == 8, list(cos))
    check("d. a failed fetch keeps the last good releases", res["sources"]["TSLA"].startswith("kept old") and cos["TSLA"]["releases"] == old["cos"][0]["releases"], res["sources"]["TSLA"])
    check("d. the older page only when the recent block is short", sum("submissions-001" in u for u in calls) == 1 and cos["AAPL"]["prints"] == 12, (calls, cos["AAPL"]["prints"]))
    check("d. NQ moves on every print with bars", cos["NVDA"]["prints"] == 12 and cos["NVDA"]["abs_pts"] == 10.0, cos["NVDA"].get("abs_pts"))
    check("d. next print labelled expected", cos["NVDA"]["next"] == "2027-01-27" and cos["NVDA"]["next_label"] == "expected", cos["NVDA"]["next"])
    s = res["summary"]
    check("d. summary: prints, baseline of the other nights, the soonest print", s["prints"] == 12 * 7 + 4 and s["base"]["n"] > 400
          and s["next"]["d"] == "2027-01-27" and s["next"]["label"] == "expected", s)
    check("d. --offline fetches nothing and keeps every release list", all(v.startswith("offline") for v in off["sources"].values())
          and [c["releases"] for c in off["cos"]] == [c["releases"] for c in res["cos"]])
    return res


def e_clean(res):
    txt = json.dumps(res, ensure_ascii=False)
    check("e. built output: no $ amount, account word or bot name", not BANNED.search(txt), (BANNED.search(txt) or [""])[0])
    p = os.path.join(ROOT, "tools", "web_public", "nq", "hubs", "earnings.json")
    if os.path.exists(p):
        with open(p, encoding="utf-8") as fh:
            raw = fh.read()
        d = json.loads(raw)
        check("e. committed earnings.json: id, 8 companies, clean", d.get("id") == "earnings" and len(d.get("cos", [])) == 8 and not BANNED.search(raw),
              (BANNED.search(raw) or [""])[0])


def f_static():
    src = open(os.path.join(ROOT, "tools", "hubs", "earnings_build.py"), encoding="utf-8").read()
    check("f. generic User-Agent, no name or email", E.UA.startswith("olympus-scout/") and "@" not in E.UA and "demet" not in E.UA.lower())
    hosts = set(re.findall(r"https://([\w.-]+)/", src))
    check("f. only free public hosts", hosts <= {"data.sec.gov"}, hosts)
    check("f. never an account file, never the bot", not re.search(r"trades\.json|money/|truth\.json|accounts\.json|board\.json|engine\.|import engine|live_model", src))


def main():
    a_releases(); b_next(); c_reaction(); res = d_build(); e_clean(res); f_static()
    print(f"{sum(RES)}/{len(RES)} passed")
    return 0 if all(RES) else 1


if __name__ == "__main__":
    sys.exit(main())
