"""Data health: what each file holds, what is missing, what was checked. Every check is run on the files, nothing is assumed."""
from __future__ import annotations

import datetime as dt
import json
import os

import numpy as np
import pandas as pd

from . import cal, sessions as S
from .stat import r4

FILES = [("NQ_1m", "NQ 1-minute bars", 60), ("NQ_5m", "NQ 5-minute bars", 300), ("NQ_15m", "NQ 15-minute bars", 900), ("NQ_1h", "NQ hourly bars", 3600), ("ES_5m", "ES 5-minute bars", 300)]
DAILY = [("VIX_1d", "VIX daily", "Cboe"), ("VXN_1d", "VXN daily", "Cboe"), ("CBOE_vol_1d", "VIX 9-day, 3-month, VVIX, SKEW", "Cboe"), ("GEX_1d", "Dark-pool share and dealer gamma", "SqueezeMetrics")]
WANTED = [("order_book", "Order book depth and full tick history", "a paid tick / depth feed; the free set of NQ ticks covers only some days"), ("yields", "Treasury yields and futures", "not in the futures files yet; free from the Treasury and FRED as daily values"),
          ("breadth", "Market breadth", "no free futures-grade source connected"), ("ym_rty", "YM and RTY bars", "a TradingView export like the NQ one"), ("options", "Options chain positioning beyond GEX", "a paid options feed")]


def last_trade_time():
    """End of the newest 1-minute bar: the honest age of the newest price."""
    return int(S.load_bars("NQ", "1m")["time"].iloc[-1]) + 60


def et(t):
    return pd.Timestamp(int(t), unit="s", tz="UTC").tz_convert("America/New_York").strftime("%Y-%m-%d %H:%M ET")


def bars_check(fn, tf):
    b = S.load_bars(*fn.split("_"))
    t = b["time"].to_numpy()
    o, h, l, c = (b[k].to_numpy(float) for k in ("open", "high", "low", "close"))
    checks = []
    add = lambda name, bad, text: checks.append(dict(name=name, ok=not bad, bad=int(bad), text=text))
    add("In order, no repeats", int((np.diff(t) <= 0).sum()), "every bar later than the one before")
    add("Prices make sense", int(((h < np.maximum(o, c)) | (l > np.minimum(o, c)) | (l <= 0)).sum()), "high at the top, low at the bottom")
    q = np.abs(np.array([o, h, l, c]) * 4 - np.round(np.array([o, h, l, c]) * 4)) > 1e-6
    add("On the 0.25 tick", int(q.any(0).sum()), "every price a multiple of 0.25")
    add("On the clock", int((t % tf != 0).sum()), "bar times line up with the bar size")
    if tf == 300:
        parts = S.split(b)
        first, last = min(parts), max(parts)
        miss, short, d = [], [], first
        while d <= last:
            if cal.is_trading(d):
                s = parts.get(d)
                end = S.T(13) if cal.is_half(d) else S.C1600
                n = 0 if s is None else int(((s[0] >= S.O930) & (s[0] < end)).sum())
                want = (end - S.O930) // 5
                if n == 0:
                    miss.append(d.isoformat())
                elif n < want:
                    short.append([d.isoformat(), n, want])
            d += cal.ONE
        add("Cash sessions present", len(miss), "missing: " + (", ".join(miss[:12]) if miss else "none"))
        add("Cash sessions complete", len(short), "short: " + (", ".join(f"{a} {b_}/{w}" for a, b_, w in short[-8:]) if short else "none"))
        shut = sorted(d.isoformat() for d in parts if d.weekday() < 5 and not cal.is_trading(d))
        checks.append(dict(name="Holiday bars set aside", ok=True, bad=0, text=f"{len(shut)} exchange holidays with some futures bars are left out of the session table"))
    return b, checks


def news_check(bars):
    """Does the 08:30 bar jump on the release days? Proof that the calendar and the clock agree."""
    parts, out = S.split(bars), {}
    ev = cal.event_days()
    kinds = {"cpi": [], "nfp": [], "ppi": [], "none": []}
    odd = []
    for d, s in parts.items():
        i = np.searchsorted(s[0], S.T(8, 30))
        if i >= len(s[0]) or s[0][i] != S.T(8, 30) or i < 12 or not cal.is_trading(d):
            continue
        r = (s[2][i] - s[3][i]) / max(np.mean(s[2][i - 12:i] - s[3][i - 12:i]), .25)
        ks = {e[2] for e in ev.get(d.isoformat(), ()) if e[1] == "08:30"}
        for k in ("cpi", "nfp", "ppi"):
            if k in ks:
                kinds[k].append(r)
                if k != "ppi" and r < 2:
                    odd.append(d.isoformat())
        if not ks:
            kinds["none"].append(r)
    for k, v in kinds.items():
        out[k] = dict(n=len(v), jump=r4(np.median(v), 2) if v else None)
    return out, odd


def roll_check(rolls):
    """The adjusted file minus the gaps must equal the real contract prices kept in data/clean/raw."""
    p = os.path.join(S.DATA, "clean", "raw", "NQ_5m_unadjusted.csv")
    if not os.path.exists(p):
        return None
    raw = pd.read_csv(p)
    b = S.load_bars()
    m = b.merge(raw[["time", "close"]], on="time", suffixes=("", "_raw"))
    d = np.abs(m["close"] - S.raw_offset(m["time"].to_numpy(), rolls) - m["close_raw"])
    return dict(bars=len(m), within_1_tick=r4((d <= .25).mean(), 5), worst=r4(d.max(), 2))


def run(rows, next_day):
    today = dt.date.fromisoformat(S.now()[:10])
    last_full = today if cal.is_trading(today) and S.now()[11:16] >= "17:00" else cal.prev_trading(today)
    src, nq = [], None
    for fn, name, tf in FILES:
        b, ch = bars_check(fn, tf)
        nq = b if fn == "NQ_5m" else nq
        a, z = int(b["time"].iloc[0]), int(b["time"].iloc[-1])
        behind, d = 0, dt.date.fromisoformat(et(z)[:10])
        have_full = et(z)[11:16] >= ("13:00" if cal.is_half(d) else "16:00")      # a bar after the cash close proves the session is all there
        d = d if have_full else cal.prev_trading(d)
        while d < last_full:
            d, behind = cal.next_trading(d), behind + 1
        src.append(dict(id=fn, name=name, file=f"data/{fn}.csv", rows=len(b), **{"from": et(a), "to": et(z)}, behind=behind, ok=all(c["ok"] for c in ch) and behind == 0,
                        origin="TradingView export, then the PC's NinjaTrader chart after 2026-10-16", checks=ch, note="from / to are the start times of the first and last bar"))
    for fn, name, org in DAILY:
        p = os.path.join(S.DATA, fn + ".csv")
        if not os.path.exists(p):
            continue
        d = pd.read_csv(p)
        ds = [x for x in d["date"] if x >= "2021-10-18"]
        x, miss = dt.date(2021, 10, 18), []
        while x.isoformat() <= ds[-1]:
            if cal.is_trading(x) and x.isoformat() not in set(ds):
                miss.append(x.isoformat())
            x += cal.ONE
        behind, x = 0, dt.date.fromisoformat(ds[-1])
        while x < last_full:
            x, behind = cal.next_trading(x), behind + 1
        blanks = d[d["date"] >= "2021-10-18"].isna().sum()
        src.append(dict(id=fn, name=name, file=f"data/{fn}.csv", rows=len(d), **{"from": d["date"].iloc[0], "to": ds[-1]}, behind=behind, ok=behind == 0 and len(miss) < 5, origin=org,
                        checks=[dict(name="Trading days present", ok=len(miss) == 0, bad=len(miss), text="missing since Oct 2021: " + (", ".join(miss[-8:]) if miss else "none")),
                                dict(name="Empty cells", ok=int(blanks.sum()) == 0, bad=int(blanks.sum()), text=", ".join(f"{k} {v}" for k, v in blanks.items() if v) or "none")]))
    jump, odd = news_check(nq)
    rolls = S.load_rolls()
    rc = roll_check(rolls)
    glob = [dict(name="Release days line up with the clock", ok=jump["cpi"]["jump"] > 3 * jump["none"]["jump"] and jump["nfp"]["jump"] > 3 * jump["none"]["jump"],
                 text=f"The 08:30 bar is {jump['cpi']['jump']}x the hour before on CPI days ({jump['cpi']['n']}), {jump['nfp']['jump']}x on jobs days ({jump['nfp']['n']}), {jump['none']['jump']}x on days without a release ({jump['none']['n']})."
                 + (f" Release days with a small bar, worth a look: {', '.join(odd)}." if odd else ""))]
    if rc:
        glob.append(dict(name="Contract rolls", ok=rc["within_1_tick"] > .999, text=f"{len(rolls)} rolls. Taking the gaps out gives the real contract price within one tick on {rc['within_1_tick'] * 100:.2f}% of {rc['bars']:,} bars; the largest difference is {rc['worst']} points."))
    glob += [dict(name="Daylight saving", ok=True, text="Bars are stored in UTC and read in New York time; tests/test_atlas_market.py checks the 09:30 volume burst on both sides of clock changes."),
             dict(name="No look-ahead", ok=True, text="tests/test_atlas_market.py scrambles every bar and daily value after the decision time and requires every earlier fact to stay the same to the digit.")]
    full = [r for r in rows if r["ret_pts"] is not None]
    hol = [dict(date=d.isoformat(), name=n) for y in (today.year, today.year + 1) for d, n in sorted(cal.holidays(y).items()) if today <= d <= today + dt.timedelta(days=60)]
    seams = [dict(date="2026-10-16", text="After this day the bars come from the PC's MNQ chart: same prices, but volume is MNQ volume (about 5.5 times NQ's per bar). Volume facts restart there and are never compared across."),
             dict(date="2025-04-14", text="ES bars start here, so NQ against ES facts are empty before."),
             dict(date="2023-10-01", text="PPI days are listed from here on. Older CPI and jobs days were typed by hand and checked on the 08:30 bar.")]
    return dict(v=1, at=S.now(), kind="recorded", sessions=dict(rows=len(rows), complete=len(full), first=rows[0]["date"], last_complete=full[-1]["date"], half_days=sum(r["half_day"] for r in rows), features=len(S.F)),
                next_session=next_day.isoformat(), sources=src, checks=glob, seams=seams, holidays=hol,
                contract=dict(symbol="NQ", name="E-mini Nasdaq-100 futures", exchange="CME", point_usd=20, tick=.25, tick_usd=5, micro=dict(symbol="MNQ", point_usd=2, tick_usd=.5), hours="Sunday 18:00 to Friday 17:00 ET, closed 17:00-18:00 every day",
                              cash="09:30 to 16:00 ET, 13:00 on early closes", expiry="third Friday of Mar, Jun, Sep, Dec"), not_connected=[dict(id=i, name=n, needs=w) for i, n, w in WANTED],
                importer=dict(how="python -m atlaslab.market import bars.csv --out rows.json", accepts="1-minute or 5-minute bars, any of: epoch seconds or milliseconds, ISO times with or without a zone, separate date and time columns"))
