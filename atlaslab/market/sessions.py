"""One row per NQ session, each column stamped with the ET time it is known (paper research only).

A session is the CME trading day D: 18:00 ET the evening before until 17:00 ET on D. Rows exist only for days the NYSE was open.
Prices: the bars are back-adjusted by adding the roll gaps, so point differences are right; percentages divide by the real
(unadjusted) price of that moment. ATR = mean true range of the 14 sessions BEFORE D.
knownAt "00:00" = known before the session opens (18:00 the evening before). A bar stamped 09:25 closes at 09:30, so it counts as
known at 09:30. `build()` is a pure function of its inputs: tests scramble the future and check nothing known earlier moves.
"""
from __future__ import annotations

import bisect
import datetime as dt
import json
import math
import os

import numpy as np
import pandas as pd

from . import cal

ROOT = cal.ROOT
DATA = os.path.join(ROOT, "data")
OUT = os.path.join(ROOT, "tools", "web_public", "atlaslab", "data")
VOL_SEAM = dt.date(2026, 10, 16)      # after this day the file holds MNQ volume (data/SEAMS.md): never compared across
T = lambda hh, mm=0: ((hh * 60 + mm) - 1080) % 1440      # minutes since 18:00 ET
O930, O1000, O1030, NOON, C1600, C1700 = T(9, 30), T(10), T(10, 30), T(12), T(16), T(17)

# id, label, unit, knownAt, group, how
F = []


def _f(i, label, unit, known, group, how):
    F.append(dict(id=i, label=label, unit=unit, knownAt=known, group=group, how=how,
                  role="outcome" if known >= "16:00" else "context"))


P = "00:00"
_f("dow", "Weekday (1 = Monday)", "1-5", P, "calendar", "calendar")
_f("month", "Month", "1-12", P, "calendar", "calendar")
_f("tdm", "Trading day of the month", "days", P, "calendar", "NYSE trading days from the 1st, from the holiday rules")
_f("tdm_left", "Trading days left in the month", "days", P, "calendar", "NYSE trading days after this one, from the holiday rules")
_f("half_day", "Early close (13:00)", "0/1", P, "calendar", "day after Thanksgiving, Christmas Eve, July 3")
_f("after_holiday", "First session after a holiday", "0/1", P, "calendar", "a weekday holiday since the last session")
_f("opex_week", "Monthly options expiry week", "0/1", P, "calendar", "week of the third Friday")
_f("quad_week", "Quarterly expiry week", "0/1", P, "calendar", "week of the third Friday of Mar / Jun / Sep / Dec")
_f("roll_week", "Futures roll window", "0/1", P, "calendar", "3 to 10 days before the quarterly expiry Friday")
_f("ev_cpi", "CPI day", "0/1", P, "calendar", "BLS schedule, 08:30 ET")
_f("ev_nfp", "Jobs report day", "0/1", P, "calendar", "BLS schedule, 08:30 ET")
_f("ev_ppi", "PPI day", "0/1", P, "calendar", "BLS schedule, 08:30 ET; empty before Oct 2023")
_f("ev_fomc", "Fed decision day", "0/1", P, "calendar", "Federal Reserve calendar, 14:00 ET")
_f("ev_any", "CPI, jobs or Fed day", "0/1", P, "calendar", "any of the three")
_f("atr14_pts", "ATR 14", "points", P, "volatility", "mean true range of the 14 sessions before (18:00-17:00)")
_f("atr14_pct", "ATR 14, percent", "%", P, "volatility", "ATR 14 / the last close")
_f("rv20", "Realized volatility, 20 sessions", "% a year", P, "volatility", "standard deviation of 20 close-to-close % moves x sqrt(252)")
_f("rng5_20", "Range squeeze", "ratio", P, "volatility", "mean cash range of the last 5 sessions / the last 20; under 1 = quieter lately")
_f("vix_prev", "VIX, last close", "points", P, "volatility", "Cboe VIX close of the session before")
_f("vix_chg", "VIX change, last session", "%", P, "volatility", "last VIX close against the one before")
_f("vix_rank", "VIX rank, 1 year", "0-100", P, "volatility", "share of the last 252 closes at or below the last one")
_f("vxn_prev", "VXN, last close", "points", P, "volatility", "Cboe Nasdaq-100 volatility close of the session before")
_f("vxn_vix", "VXN / VIX", "ratio", P, "volatility", "last closes")
_f("vrp", "VXN minus realized", "points", P, "volatility", "last VXN close minus realized volatility of 20 sessions")
_f("vix_term", "VIX 9-day / 3-month", "ratio", P, "volatility", "Cboe closes of the session before; above 1 = stress now")
_f("dix_prev", "Dark-pool buying share", "ratio", "08:00", "positioning", "SqueezeMetrics DIX for the session before (published in the evening, treated as known 08:00)")
_f("gex_prev", "Dealer gamma", "$ billion", "08:00", "positioning", "SqueezeMetrics GEX for the session before (published in the evening, treated as known 08:00)")
_f("prev_ret_pct", "Last session, cash close to close", "%", P, "prior", "16:00 close against the 16:00 close before it")
_f("prev_rth_ret_atr", "Last session, open to close", "ATR", P, "prior", "09:30 open to 16:00 close / its own ATR 14")
_f("prev_rng_atr", "Last session's cash range", "ATR", P, "prior", "09:30-16:00 high minus low / its own ATR 14")
_f("prev_close_loc", "Where the last session closed", "0-1", P, "prior", "0 = at the low of the cash range, 1 = at the high")
_f("prev_eff", "Last session's trend efficiency", "0-1", P, "prior", "absolute open-to-close move / cash range")
_f("prev_inside", "Last session was an inside day", "0/1", P, "prior", "cash range inside the one before it")
_f("nr7", "Narrowest of 7 sessions", "0/1", P, "prior", "last cash range the smallest of the last 7")
_f("streak", "Closes in a row", "sessions", P, "prior", "+3 = three higher cash closes in a row, -2 = two lower")
_f("ret5", "5-session move", "%", P, "prior", "last cash close against 5 sessions earlier")
_f("ret20", "20-session move", "%", P, "prior", "last cash close against 20 sessions earlier")
_f("sma20_atr", "Distance from the 20-session average", "ATR", P, "prior", "last cash close minus mean of 20 cash closes")
_f("dd20_atr", "Below the 20-session high", "ATR", P, "prior", "highest cash high of 20 sessions minus the last close")
_f("asia_rng_atr", "Asia range", "ATR", "02:00", "overnight", "18:00-02:00 high minus low")
_f("asia_ret_atr", "Asia move", "ATR", "02:00", "overnight", "18:00 open to 02:00")
_f("ldn_rng_atr", "London range", "ATR", "08:30", "overnight", "02:00-08:30 high minus low")
_f("ldn_ret_atr", "London move", "ATR", "08:30", "overnight", "02:00 to 08:30")
_f("ldn_sweep", "London took Asia's range", "-1/0/1/2", "08:30", "overnight", "1 = only the Asia high, -1 = only the low, 2 = both, 0 = neither")
_f("news_ret_atr", "08:30 to the open", "ATR", "09:30", "overnight", "move from 08:30 to 09:30")
_f("on_rng_atr", "Overnight range", "ATR", "09:30", "overnight", "18:00-09:30 high minus low")
_f("on_ret_atr", "Overnight move", "ATR", "09:30", "overnight", "18:00 open to the last trade before 09:30")
_f("on_eff", "Overnight trend efficiency", "0-1", "09:30", "overnight", "absolute overnight move / overnight range")
_f("on_vol_rel", "Overnight volume", "x normal", "09:30", "overnight", "against the median of up to 20 sessions before; restarts at the Oct 2026 change of volume source")
_f("gap_atr", "Opening gap", "ATR", "09:30", "open", "09:30 open minus the last 16:00 cash close")
_f("gap_pct", "Opening gap, percent", "%", "09:30", "open", "09:30 open against the last 16:00 cash close")
_f("open_loc", "Open inside the overnight range", "0-1", "09:30", "open", "0 = at the overnight low, 1 = at the high")
_f("open_vs_prev", "Open against yesterday's cash range", "-1/0/1", "09:30", "open", "1 = above the high, -1 = below the low, 0 = inside")
_f("on_took_pdh", "Overnight traded above yesterday's high", "0/1", "09:30", "open", "overnight high above the last cash high")
_f("on_took_pdl", "Overnight traded below yesterday's low", "0/1", "09:30", "open", "overnight low below the last cash low")
_f("nq_es_on", "NQ minus ES overnight", "%", "09:30", "intermarket", "difference of the overnight % moves; ES history starts Apr 2025")
_f("smt_on", "NQ and ES disagree at yesterday's range", "-1/0/1", "09:30", "intermarket", "1 = exactly one of them took its own prior high, -1 = exactly one took its prior low, 0 = agree or both; from Apr 2025")
_f("or5_ret_atr", "First 5 minutes", "ATR", "09:35", "opening", "09:30 open to 09:35")
_f("or15_rng_atr", "First 15 minutes, range", "ATR", "09:45", "opening", "09:30-09:45 high minus low")
_f("or15_ret_atr", "First 15 minutes, move", "ATR", "09:45", "opening", "09:30 open to 09:45")
_f("or30_rng_atr", "First 30 minutes, range", "ATR", "10:00", "opening", "09:30-10:00 high minus low")
_f("or30_ret_atr", "First 30 minutes, move", "ATR", "10:00", "opening", "09:30 open to 10:00")
_f("or30_eff", "First 30 minutes, efficiency", "0-1", "10:00", "opening", "absolute move / range")
_f("or30_vol_rel", "First 30 minutes, volume", "x normal", "10:00", "opening", "against the median of up to 20 sessions before; restarts at the Oct 2026 change of volume source")
_f("or30_took_onh", "Overnight high taken by 10:00", "0/1", "10:00", "opening", "09:30-10:00 high above the overnight high")
_f("or30_took_onl", "Overnight low taken by 10:00", "0/1", "10:00", "opening", "09:30-10:00 low below the overnight low")
_f("ib_rng_atr", "First hour, range", "ATR", "10:30", "opening", "09:30-10:30 high minus low")
_f("ib_ret_atr", "First hour, move", "ATR", "10:30", "opening", "09:30 open to 10:30")
_f("ib_close_loc", "First hour, close location", "0-1", "10:30", "opening", "0 = at the first hour's low, 1 = at the high")
_f("am_ret_atr", "Morning move", "ATR", "12:00", "midday", "09:30 open to 12:00")
_f("am_rng_atr", "Morning range", "ATR", "12:00", "midday", "09:30-12:00 high minus low")
_f("am_eff", "Morning efficiency", "0-1", "12:00", "midday", "absolute move / range")
Z = "16:00"
_f("ret_atr", "Cash session move", "ATR", Z, "outcome", "09:30 open to the 16:00 close (13:00 on early closes)")
_f("ret_pct", "Cash session move, percent", "%", Z, "outcome", "09:30 open to the 16:00 close")
_f("ret_pts", "Cash session move, points", "points", Z, "outcome", "09:30 open to the 16:00 close; 1 NQ point = $20, 1 MNQ point = $2; no costs taken off")
_f("abs_ret_atr", "Size of the cash session move", "ATR", Z, "outcome", "absolute value of the move")
_f("up", "Closed above the open", "0/1", Z, "outcome", "16:00 close above the 09:30 open")
_f("cc_ret_pct", "Close to close", "%", Z, "outcome", "16:00 close against the last 16:00 close (holds overnight)")
_f("rth_rng_atr", "Cash session range", "ATR", Z, "outcome", "09:30-16:00 high minus low")
_f("rth_rng_pts", "Cash session range, points", "points", Z, "outcome", "09:30-16:00 high minus low")
_f("rth_eff", "Trend efficiency", "0-1", Z, "outcome", "absolute open-to-close move / range")
_f("close_loc", "Where it closed", "0-1", Z, "outcome", "0 = at the low of the cash range, 1 = at the high")
_f("trend_day", "Trend day", "0/1", Z, "outcome", "efficiency at least 0.6 and range at least the median of the 20 sessions before")
_f("reversal_day", "Reversal day", "0/1", Z, "outcome", "first-hour move of 0.15 ATR or more that ends with the close on the other side of the open")
_f("big_day", "Large directional day", "0/1", Z, "outcome", "absolute open-to-close move of 0.8 ATR or more")
_f("mfe_up_atr", "Highest above the open", "ATR", Z, "outcome", "cash high minus the 09:30 open")
_f("mfe_dn_atr", "Lowest below the open", "ATR", Z, "outcome", "09:30 open minus the cash low")
_f("hi_min", "When the high was made", "min after 09:30", Z, "outcome", "start of the 5-minute bar holding the cash high")
_f("lo_min", "When the low was made", "min after 09:30", Z, "outcome", "start of the 5-minute bar holding the cash low")
_f("gap_filled", "Gap filled", "0/1", Z, "outcome", "traded back to the last cash close; empty when the gap is under 0.05 ATR")
_f("took_pdh", "Yesterday's high traded", "0/1", Z, "outcome", "cash high at or above the last cash high")
_f("took_pdl", "Yesterday's low traded", "0/1", Z, "outcome", "cash low at or below the last cash low")
_f("rest1000_atr", "10:00 to the close", "ATR", Z, "outcome", "10:00 price to the 16:00 close")
_f("rest1030_atr", "10:30 to the close", "ATR", Z, "outcome", "10:30 price to the 16:00 close")
_f("pm_ret_atr", "Noon to the close", "ATR", Z, "outcome", "12:00 price to the 16:00 close; empty on early closes")
_f("last_hr_atr", "Last hour", "ATR", Z, "outcome", "15:00 price to the 16:00 close; empty on early closes")
_f("brk_dir", "First break of the 30-minute range", "-1/0/1", Z, "outcome", "first side of the 09:30-10:00 range traded through after 10:00; 0 = none or both in one bar")
_f("brk_min", "When it broke", "min after 09:30", Z, "outcome", "start of the 5-minute bar that broke it")
_f("brk_ok", "The break held", "0/1", Z, "outcome", "16:00 close still beyond the broken side")
_f("es_ret_pct", "ES cash session move", "%", Z, "outcome", "ES 09:30 open to the 16:00 close; from Apr 2025")
_f("px_open", "NQ price at 09:30", "points", "09:30", "open", "real front-contract price (roll gaps taken out)")
F[-1]["role"] = "label"
_f("regime", "Market environment", "state 0-4", P, "volatility", "hidden Markov model fitted on earlier sessions only, state after the last finished session; 0 = calmest, names in regimes.json; empty for the first year")
COLS = ["date"] + [f["id"] for f in F]
KNOWN = {f["id"]: f["knownAt"] for f in F}


def load_bars(sym="NQ", tf="5m", path=None) -> pd.DataFrame:
    p = path or os.path.join(DATA, f"{sym}_{tf}.csv")
    return pd.read_csv(p)


def load_rolls(sym="NQ"):
    p = os.path.join(DATA, f"{sym}_rolls.json")
    if not os.path.exists(p):
        return []
    return sorted((int(r["switch_t"]), float(r["gap"])) for r in json.load(open(p))["rolls"])


def load_daily():
    """{name: (sorted dates, {col: values})} for the Cboe / SqueezeMetrics daily files."""
    out = {}
    for name, fn in (("vix", "VIX_1d"), ("vxn", "VXN_1d"), ("cboe", "CBOE_vol_1d"), ("gex", "GEX_1d")):
        p = os.path.join(DATA, fn + ".csv")
        if os.path.exists(p):
            out[name] = pd.read_csv(p)
    return out


def raw_offset(t, rolls):
    """Points to take off a back-adjusted price at time t to get the real contract price."""
    ts = np.array([r[0] for r in rolls], float)
    cum = np.concatenate([np.cumsum([r[1] for r in rolls][::-1])[::-1], [0.0]]) if rolls else np.zeros(1)
    return cum[np.searchsorted(ts, t, side="right")]


def split(bars: pd.DataFrame) -> dict:
    """{date: (smin, o, h, l, c, v, t)}: bars grouped by CME trading day, smin = minutes since 18:00 ET (daylight saving handled)."""
    b = bars.drop_duplicates("time").sort_values("time")
    et = pd.to_datetime(b["time"].to_numpy(), unit="s", utc=True).tz_convert("America/New_York")
    mod = et.hour.to_numpy() * 60 + et.minute.to_numpy()
    base = et.tz_localize(None).normalize().to_numpy().astype("datetime64[D]")
    day = base + (mod >= 1080).astype("timedelta64[D]")
    smin = (mod - 1080) % 1440
    A = [b[k].to_numpy(float) for k in ("open", "high", "low", "close", "volume")]
    t = b["time"].to_numpy()
    cuts = np.flatnonzero(np.diff(day.astype(np.int64))) + 1
    out = {}
    for idx in np.split(np.arange(len(t)), cuts):
        if len(idx):
            out[day[idx[0]].astype(object)] = (smin[idx], *[a[idx] for a in A], t[idx])
    return out


class Win:
    """Bars of one window [a, b) of a session, or falsy when under 80% of them exist."""
    def __init__(self, s, a, b, tf=5):
        self.ok = False
        if s is None:
            return
        i, j = np.searchsorted(s[0], [a, b])
        if j - i < 0.8 * (b - a) / tf or s[0][i] > a + 15 or s[0][j - 1] < b - 15 - tf:
            return
        self.ok, self.m = True, s[0][i:j]
        self.o, self.h, self.l, self.c = s[1][i], s[2][i:j].max(), s[3][i:j].min(), s[4][j - 1]
        self.v, self.H, self.L = s[5][i:j].sum(), s[2][i:j], s[3][i:j]
        self.t = s[6][i]
        self.rng = self.h - self.l

    def __bool__(self):
        return self.ok


def _daily_lookup(df, col):
    if df is None:
        return lambda d, k=1: None
    v = df[["date", col]].dropna()
    ds, vs = v["date"].tolist(), v[col].tolist()

    def get(d, k=1):
        """k-th newest value dated strictly before d; None when the newest is over 6 days old."""
        i = bisect.bisect_left(ds, d.isoformat()) - k
        if i < 0 or (d - dt.date.fromisoformat(ds[i])).days > 6 + k:
            return None
        return vs[i]
    get.ds, get.vs = ds, vs
    return get


def _cl(x):
    if x is None:
        return None
    x = float(x)
    return None if not math.isfinite(x) else (int(x) if x == int(x) and abs(x) < 1e9 else round(x, 4))


def build(bars, rolls=(), es=None, es_rolls=(), daily=None, tf=5, upcoming=None):
    """-> list of row dicts. `upcoming` adds an extra row for a session with no bars yet (only 00:00 / 08:00 columns filled)."""
    daily = daily or {}
    S, E = split(bars), split(es) if es is not None else {}
    vix, vxn = _daily_lookup(daily.get("vix"), "close"), _daily_lookup(daily.get("vxn"), "close")
    v9, v3 = _daily_lookup(daily.get("cboe"), "vix9d"), _daily_lookup(daily.get("cboe"), "vix3m")
    dix, gex = _daily_lookup(daily.get("gex"), "dix"), _daily_lookup(daily.get("gex"), "gex")
    days = [d for d in sorted(S) if cal.is_trading(d)]
    if upcoming and upcoming not in days:
        days.append(upcoming)
    hist, rows, e_prev = [], [], None      # hist: finished sessions, facts used by later ones
    for d in days:
        s, half = S.get(d), cal.is_half(d)
        end = T(13) if half else C1600
        r = dict.fromkeys(COLS)
        r["date"] = d.isoformat()
        r["dow"], r["month"] = d.weekday() + 1, d.month
        r["tdm"], r["tdm_left"] = cal.month_pos(d)
        r["half_day"] = int(half)
        pt = cal.prev_trading(d)
        r["after_holiday"] = int(any((pt + cal.ONE * i).weekday() < 5 for i in range(1, (d - pt).days)))
        r["opex_week"], r["quad_week"], r["roll_week"] = cal.opex_week(d), cal.quad_week(d), cal.roll_week(d)
        ks = {e[2] for e in cal.event_days().get(r["date"], ())}
        for k in ("cpi", "nfp", "ppi", "fomc"):
            r["ev_" + k] = int(k in ks)
        if d < dt.date(2023, 10, 1):
            r["ev_ppi"] = None
        r["ev_any"] = int(bool(ks & {"cpi", "nfp", "fomc"}))
        # --- the days before
        full = [x for x in hist if x["tr"] is not None][-14:]
        atr = float(np.mean([x["tr"] for x in full])) if len(full) == 14 else None
        p1 = hist[-1] if hist and hist[-1]["d"] == pt and hist[-1]["c"] is not None else None
        H = [x for x in hist if x["c"] is not None]
        if atr:
            r["atr14_pts"] = atr
            r["atr14_pct"] = atr / H[-1]["raw"] * 100 if H else None
        if len(H) >= 21:
            cc = [x["cc"] for x in H[-20:] if x["cc"] is not None]
            if len(cc) >= 18:
                r["rv20"] = float(np.std(cc, ddof=1)) * math.sqrt(252)
            if p1:
                last = p1["c"]
                r["ret5"], r["ret20"] = [(last - H[-1 - k]["c"]) / H[-1 - k]["raw"] * 100 for k in (5, 20)]
                r["rng5_20"] = np.mean([x["rng"] for x in H[-5:]]) / np.mean([x["rng"] for x in H[-20:]])
                if atr:
                    r["sma20_atr"] = (last - np.mean([x["c"] for x in H[-20:]])) / atr
                    r["dd20_atr"] = (max(x["h"] for x in H[-20:]) - last) / atr
        a, b = vix(d), vix(d, 2)
        r["vix_prev"], r["vix_chg"] = a, (a / b - 1) * 100 if a and b else None
        if a:
            i = bisect.bisect_left(vix.ds, r["date"])
            if i >= 200:
                w = vix.vs[max(0, i - 252):i]
                r["vix_rank"] = 100 * sum(x <= a for x in w) / len(w)
        n = vxn(d)
        r["vxn_prev"], r["vxn_vix"] = n, n / a if n and a else None
        r["vrp"] = n - r["rv20"] if n and r["rv20"] else None
        r["vix_term"] = v9(d) / v3(d) if v9(d) and v3(d) else None
        g = gex(d)
        r["dix_prev"], r["gex_prev"] = dix(d), g / 1e9 if g is not None else None
        if p1:
            r["prev_ret_pct"], r["prev_close_loc"], r["prev_eff"] = p1["cc"], p1["loc"], p1["eff"]
            r["prev_rth_ret_atr"], r["prev_rng_atr"] = p1["ret_atr"], p1["rng_atr"]
            if len(H) >= 7:
                r["prev_inside"] = int(H[-1]["h"] <= H[-2]["h"] and H[-1]["l"] >= H[-2]["l"])
                r["nr7"] = int(H[-1]["rng"] <= min(x["rng"] for x in H[-7:]))
                k, sg = 0, np.sign(H[-1]["c"] - H[-2]["c"])
                for i in range(len(H) - 1, 0, -1):
                    if sg == 0 or np.sign(H[i]["c"] - H[i - 1]["c"]) != sg:
                        break
                    k += 1
                r["streak"] = int(k * sg)
        # --- tonight and today
        vh = [x for x in hist if (x["d"] > VOL_SEAM) == (d > VOL_SEAM)][-20:]
        W = lambda a, b: Win(s, a, b, tf)
        asia, ldn, on, news = W(0, T(2)), W(T(2), T(8, 30)), W(0, O930), W(T(8, 30), O930)
        o5, o15, o30, ib, am = [W(O930, x) for x in (T(9, 35), T(9, 45), O1000, O1030, NOON)]
        day, pm, lh = W(O930, end), W(NOON, C1600), W(T(15), C1600)
        full_s = W(0, end) if half else W(0, C1700)
        if asia and atr:
            r["asia_rng_atr"], r["asia_ret_atr"] = asia.rng / atr, (asia.c - asia.o) / atr
        if ldn and atr:
            r["ldn_rng_atr"], r["ldn_ret_atr"] = ldn.rng / atr, (ldn.c - ldn.o) / atr
        if ldn and asia:
            u, dn = ldn.h > asia.h, ldn.l < asia.l
            r["ldn_sweep"] = 2 if u and dn else 1 if u else -1 if dn else 0
        if news and atr:
            r["news_ret_atr"] = (news.c - news.o) / atr
        op = None
        if s is not None:                       # the 09:30 print itself is known at 09:30
            i = np.searchsorted(s[0], O930)
            if i < len(s[0]) and s[0][i] == O930:
                op = float(s[1][i])
                r["px_open"] = op - raw_offset(s[6][i], rolls)
        if on:
            if atr:
                r["on_rng_atr"], r["on_ret_atr"] = on.rng / atr, (on.c - on.o) / atr
            r["on_eff"] = abs(on.c - on.o) / on.rng if on.rng else None
            vs = [x["von"] for x in vh if x["von"]]
            if len(vs) >= 10:
                r["on_vol_rel"] = on.v / np.median(vs)
            if p1:
                r["on_took_pdh"], r["on_took_pdl"] = int(on.h > p1["h"]), int(on.l < p1["l"])
            if op is not None and on.rng:
                r["open_loc"] = min(1.0, max(0.0, (op - on.l) / on.rng))
        if op is not None and p1:
            r["gap_pct"] = (op - p1["c"]) / p1["raw"] * 100
            r["gap_atr"] = (op - p1["c"]) / atr if atr else None
            r["open_vs_prev"] = 1 if op > p1["h"] else -1 if op < p1["l"] else 0
        es_s = E.get(d)
        eon, eday = Win(es_s, 0, O930, tf), Win(es_s, O930, end, tf)
        if eon and on:
            r["nq_es_on"] = ((on.c - on.o) / (on.o - raw_offset(on.t, rolls)) -
                             (eon.c - eon.o) / (eon.o - raw_offset(eon.t, es_rolls))) * 100
            if p1 and e_prev and e_prev[0] == pt:
                hi, lo = (on.h > p1["h"]) != (eon.h > e_prev[1]), (on.l < p1["l"]) != (eon.l < e_prev[2])
                r["smt_on"] = 1 if hi and not lo else -1 if lo and not hi else 0
        if atr:
            if o5:
                r["or5_ret_atr"] = (o5.c - o5.o) / atr
            for w, k in ((o15, "or15"), (o30, "or30"), (ib, "ib"), (am, "am")):
                if w:
                    r[k + "_rng_atr"], r[k + "_ret_atr"] = w.rng / atr, (w.c - w.o) / atr
        if o30:
            r["or30_eff"] = abs(o30.c - o30.o) / o30.rng if o30.rng else None
            vs = [x["v30"] for x in vh if x["v30"]]
            if len(vs) >= 10:
                r["or30_vol_rel"] = o30.v / np.median(vs)
            if on:
                r["or30_took_onh"], r["or30_took_onl"] = int(o30.h > on.h), int(o30.l < on.l)
        if ib:
            r["ib_close_loc"] = (ib.c - ib.l) / ib.rng if ib.rng else None
        if am:
            r["am_eff"] = abs(am.c - am.o) / am.rng if am.rng else None
        # --- how it ended
        x = dict(d=d, tr=None, c=None, von=on.v if on else None, v30=o30.v if o30 else None)
        if day:
            mv, raw_o = day.c - day.o, day.o - raw_offset(day.t, rolls)
            r["ret_pts"], r["ret_pct"], r["up"] = mv, mv / raw_o * 100, int(mv > 0)
            r["rth_rng_pts"], r["rth_eff"] = day.rng, abs(mv) / day.rng if day.rng else None
            r["close_loc"] = (day.c - day.l) / day.rng if day.rng else None
            r["hi_min"], r["lo_min"] = int(day.m[day.H.argmax()] - O930), int(day.m[day.L.argmin()] - O930)
            if len(H) >= 20 and r["rth_eff"] is not None:
                r["trend_day"] = int(r["rth_eff"] >= .6 and day.rng >= np.median([y["rng"] for y in H[-20:]]))
            if p1:
                r["cc_ret_pct"] = (day.c - p1["c"]) / p1["raw"] * 100
                r["took_pdh"], r["took_pdl"] = int(day.h >= p1["h"]), int(day.l <= p1["l"])
                if atr and abs(day.o - p1["c"]) >= .05 * atr:
                    r["gap_filled"] = int(day.l <= p1["c"] <= day.h)
            if atr:
                r["ret_atr"], r["abs_ret_atr"], r["rth_rng_atr"] = mv / atr, abs(mv) / atr, day.rng / atr
                r["big_day"] = int(abs(mv) >= .8 * atr)
                r["mfe_up_atr"], r["mfe_dn_atr"] = (day.h - day.o) / atr, (day.o - day.l) / atr
                if o30:
                    r["rest1000_atr"] = (day.c - o30.c) / atr
                if ib:
                    r["rest1030_atr"] = (day.c - ib.c) / atr
                    fm = ib.c - ib.o
                    r["reversal_day"] = int(abs(fm) >= .15 * atr and fm * mv < 0)
                if not half and pm:
                    r["pm_ret_atr"] = (pm.c - pm.o) / atr
                if not half and lh:
                    r["last_hr_atr"] = (lh.c - lh.o) / atr
            if o30:
                r["brk_dir"] = 0
                for m, h, l in zip(day.m, day.H, day.L):
                    if m >= O1000 and (h > o30.h or l < o30.l):
                        if h > o30.h and l < o30.l:
                            break
                        r["brk_dir"], r["brk_min"] = (1 if h > o30.h else -1), int(m - O930)
                        r["brk_ok"] = int(day.c > o30.h if h > o30.h else day.c < o30.l)
                        break
            if eday:
                r["es_ret_pct"] = (eday.c - eday.o) / (eday.o - raw_offset(eday.t, es_rolls)) * 100
            raw_c = day.c - raw_offset(s[6][-1], rolls)
            x.update(c=day.c, h=day.h, l=day.l, rng=day.rng, raw=raw_c, cc=r["cc_ret_pct"], loc=r["close_loc"], eff=r["rth_eff"],
                     ret_atr=r["ret_atr"], rng_atr=r["rth_rng_atr"])
            if full_s:
                lc = hist[-1]["last"] if hist and hist[-1].get("last") is not None else None
                x["tr"] = full_s.rng if lc is None else max(full_s.h, lc) - min(full_s.l, lc)
                x["last"] = full_s.c
        if eday:
            e_prev = (d, eday.h, eday.l)
        if s is not None:
            hist.append(x)
        rows.append({k: v if k == "date" else _cl(v) for k, v in r.items()})
    return rows


def load_all():
    return dict(bars=load_bars(), rolls=load_rolls(), es=load_bars("ES"), es_rolls=load_rolls("ES"), daily=load_daily())


def write(name, obj):
    os.makedirs(OUT, exist_ok=True)
    p = os.path.join(OUT, name)
    with open(p + ".tmp", "w", encoding="utf-8") as f:
        json.dump(obj, f, separators=(",", ":"), ensure_ascii=False, allow_nan=False)
    os.replace(p + ".tmp", p)
    return os.path.getsize(p)


def now():
    import zoneinfo
    return dt.datetime.now(zoneinfo.ZoneInfo("America/New_York")).strftime("%Y-%m-%d %H:%M ET")


def export(rows):
    write("sessions.json", {"v": 1, "at": now(), "kind": "recorded", "source": "TradingView NQ1! / ES1! 5-minute exports, PC bars after 2026-10-16, Cboe, SqueezeMetrics",
                            "note": "one row a session, oldest first; null = not known or not enough bars; exclude half_day = 1 for clean statistics",
                            "cols": COLS, "rows": [[r[c] for c in COLS] for r in rows]})
    write("features.json", {"v": 1, "at": now(), "features": F,
                            "note": "knownAt = ET time on the session day; 00:00 = before the session opens the evening before. A test may only use features with knownAt at or before its decision time."})
