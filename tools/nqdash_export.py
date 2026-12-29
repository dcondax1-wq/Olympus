"""NQ DASH exports for the phone (night-nqdash2 2026-11-20): two small public copies of files the site did not publish yet.
  1. research/lab/payday_plan.json (tools/money/payday_plan.py) -> tools/web_public/business/payday.json: each account's "first payout"
     date range for the MFFU account center (business/mffu.html, ../nqdeep.js payout()). Only dates, $ and odds per account name.
  2. data/news/events.csv (the bot's own high-impact US calendar: BLS, Fed, ...) -> tools/web_public/nq/news_week.json: the events from
     7 days back to 28 days ahead, for the NQ page's "News this week" card (../nqdeep.js weekNews()).
No account ids, no balances, no network.

    python tools/nqdash_export.py            # rewrite both
    python tools/nqdash_export.py --check    # exit 1 when a public copy is out of date (the news copy is checked for the window of the day it was built)
"""
from __future__ import annotations

import csv
import datetime as dt
import json
import os
import sys
from zoneinfo import ZoneInfo

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(ROOT, "research", "lab", "payday_plan.json")
OUT = os.path.join(ROOT, "tools", "web_public", "business", "payday.json")
KEEP = ("name", "first_pay_p10", "first_pay_p25", "first_pay_med", "first_pay_p75", "first_pay_p90", "first_pay_usd", "first_pay_usd_p10",
        "p_by_dec31", "p_by_jan15", "p_by_jan31", "p_no_pay_6m", "p_lost_before_pay", "funded_med", "funded_p10", "p_funded_by_dec31")
ACCTS = ("Z50", "N25", "A25", "R25", "R2")        # R2 = Rapid EOD 25K #2 (payday_plan --asof live, night-payday 12-15)
NEWS_SRC = os.path.join(ROOT, "data", "news", "events.csv")
NEWS_OUT = os.path.join(ROOT, "tools", "web_public", "nq", "news_week.json")
MKT_OUT = os.path.join(ROOT, "tools", "web_public", "nq", "markets_daily.json")   # day-ascend-mkt: the Markets page's DAILY figures
DATA = os.path.join(ROOT, "data")


def build(plan: dict) -> dict:
    rows = {}
    for m, r in (plan.get("rows") or {}).items():
        acc = (r or {}).get("accounts") or {}
        rows[m] = {"accounts": {k: {f: acc[k].get(f) for f in KEEP if f in acc[k]} for k in ACCTS if isinstance(acc.get(k), dict)}}
    return {"v": 1, "src": "research/lab/payday_plan.json (tools/money/payday_plan.py), copied by tools/nqdash_export.py",
            "what": "ESTIMATES: the first payout date per account from 1,000 simulated runs of each market kind. Not a promise.",
            "date": plan.get("date"), **({"note": plan["note"]} if plan.get("note") else {}), "n": plan.get("n"), "markets": plan.get("markets") or {}, "rows": rows}


def news(path: str, today: dt.date) -> dict:
    lo, hi, ev = today - dt.timedelta(days=7), today + dt.timedelta(days=28), []
    with open(path, encoding="utf-8", newline="") as fh:
        for r in csv.DictReader(fh):
            try:
                d = dt.date.fromisoformat((r.get("date") or "").strip())
            except ValueError:
                continue
            if lo <= d <= hi and (r.get("impact") or "").strip().lower() == "high":
                ev.append({"date": d.isoformat(), "time": (r.get("time_et") or "").strip()[:5], "title": (r.get("event") or "").strip()[:70],
                           "impact": "high", "country": "USD"})
    ev.sort(key=lambda e: (e["date"], e["time"]))
    return {"v": 1, "src": "data/news/events.csv (the bot's high-impact US calendar), copied by tools/nqdash_export.py", "built": today.isoformat(),
            "from": lo.isoformat(), "to": hi.isoformat(), "events": ev}


def _csv_rows(path: str, keep: int = 60) -> list:
    try:
        with open(path, encoding="utf-8") as fh:
            rows = list(csv.DictReader(fh))
        return rows[-keep:]
    except (OSError, ValueError):
        return []


def markets_daily(now: dt.datetime | None = None) -> dict:
    """day-ascend-mkt (PROJECT ASCEND 3.4): nq/markets_daily.json for the public Markets page: DAILY closes only, every session
    COMPLETE (NQ / ES after 17:10 ET of their day, CBOE indexes after 16:30 ET): no intraday, no real-time CME figure (licensing:
    docs/NQ_PRICE_TRUTH.md). Sources: data/NQ_1d.csv + ES_1d.csv (TradingView NQ1! / ES1! exports + the PC's bars), data/VIX_1d.csv,
    VXN_1d.csv, CBOE_vol_1d.csv (CBOE, free). NQ ATR(14) = the mean true range of the last 14 complete sessions."""
    now = now or dt.datetime.now(ZoneInfo("America/New_York"))
    today = now.date()
    late = now.hour * 60 + now.minute

    def done_fut(d: dt.date) -> bool:
        return d < today or (d == today and late >= 17 * 60 + 10)

    def done_idx(d: dt.date) -> bool:
        return d < today or (d == today and late >= 16 * 60 + 30)

    out = {"v": 1, "kind": "markets-daily", "built": now.strftime("%Y-%m-%d %H:%M ET"), "delayed": "daily closes of complete sessions only",
           "src": {"nq": "data/NQ_1d.csv (TradingView CME NQ1! + the PC's NinjaTrader bars)", "es": "data/ES_1d.csv (TradingView CME ES1!)",
                   "vix": "data/VIX_1d.csv (CBOE)", "vxn": "data/VXN_1d.csv (CBOE)", "vix3m": "data/CBOE_vol_1d.csv (CBOE)"}}
    for key, fn in (("nq", "NQ_1d.csv"), ("es", "ES_1d.csv")):
        rows = []
        for r in _csv_rows(os.path.join(DATA, fn), 40):
            try:
                d = dt.datetime.fromtimestamp(int(float(r["time"])), dt.timezone.utc).date()
                o, h, lo, c = (round(float(r[k]), 2) for k in ("open", "high", "low", "close"))
            except (KeyError, ValueError):
                continue
            if done_fut(d) and h >= lo > 0:
                rows.append([d.isoformat(), o, h, lo, c])
        rows = rows[-30:]
        blk = {"rows": rows}
        if len(rows) >= 15:
            trs = [max(rows[i][2] - rows[i][3], abs(rows[i][2] - rows[i - 1][4]), abs(rows[i][3] - rows[i - 1][4])) for i in range(1, len(rows))]
            blk["atr14"] = round(sum(trs[-14:]) / 14, 2)
            blk["atr_prev"] = round(sum(trs[-15:-1]) / 14, 2)
            blk["last_tr"] = round(trs[-1], 2)
            blk["atr20_mean"] = round(sum(trs[-20:]) / len(trs[-20:]), 2)
        out[key] = blk
    for key, fn, col in (("vix", "VIX_1d.csv", "close"), ("vxn", "VXN_1d.csv", "close"), ("vix3m", "CBOE_vol_1d.csv", "vix3m")):
        rows = []
        for r in _csv_rows(os.path.join(DATA, fn), 40):
            try:
                d = dt.date.fromisoformat(r["date"])
                v = float(r[col])
            except (KeyError, ValueError, TypeError):
                continue
            if done_idx(d):
                rows.append([d.isoformat(), round(v, 2)])
        out[key] = {"rows": rows[-30:]}
    return out


def _write(path: str, obj: dict, check: bool) -> bool:
    text = json.dumps(obj, indent=1, ensure_ascii=False) + "\n"
    cur = open(path, encoding="utf-8").read() if os.path.exists(path) else ""
    name = os.path.relpath(path, ROOT)
    if check:
        print(f"{name} is current" if cur == text else f"{name} is OUT OF DATE: run python tools/nqdash_export.py")
        return cur == text
    with open(path, "w", encoding="utf-8") as fh:
        fh.write(text)
    print(f"wrote {name} ({len(text)} bytes)")
    return True


def newer_kept(path: str, obj: dict) -> bool:
    """True (and says so) when the file on disk was made on a later day than obj: it must not be replaced."""
    try:
        with open(path, encoding="utf-8") as fh:
            cur = str(json.load(fh).get("date") or "")
    except (OSError, ValueError, AttributeError):
        return False
    if cur <= str(obj.get("date") or ""):
        return False
    print(f"{os.path.relpath(path, ROOT)} kept: it is of {cur}, the plan here only of {obj.get('date')}")
    return True


def main(argv: list[str]) -> int:
    check = "--check" in argv
    if not check:
        try:                                              # day-ascend-mkt: the Markets page's daily figures (never blocks the rest)
            _write(MKT_OUT, markets_daily(), False)
        except Exception as e:  # noqa: BLE001
            print(f"markets_daily skipped: {e.__class__.__name__}: {e}")
    with open(SRC, encoding="utf-8") as fh:
        new = build(json.load(fh))
    # 12-28: a publish from a machine whose plan was of Dec 18 put that over the forecast made the same night: a newer copy always stays
    ok = True if newer_kept(OUT, new) else _write(OUT, new, check)
    today = dt.datetime.now(ZoneInfo("America/New_York")).date()
    if check:
        # the news window moves every day and the publish build rewrites it (tools/build_web_dashboard.py): --check asks "is the copy
        # what the source gives for the day it was built", so a calendar edit not exported is caught, and a new day alone is not a red
        try:
            with open(NEWS_OUT, encoding="utf-8") as fh:
                today = dt.date.fromisoformat(json.load(fh)["built"])
        except (OSError, ValueError, KeyError, TypeError):
            pass
    ok = _write(NEWS_OUT, news(NEWS_SRC, today), check) and ok
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
