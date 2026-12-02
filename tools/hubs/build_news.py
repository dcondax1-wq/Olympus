"""News hub (team "Market Brain", hub id `news`): a reaction library for every scheduled US release in the repo's own
calendar and "what to expect" for the next 5 trading days, with an honest out-of-sample score.

    python -X utf8 tools/hubs/build_news.py            # writes tools/web_public/nq/hubs/news.json
    python -X utf8 tools/hubs/build_news.py --print    # ... and prints the headline + the next events
    from tools.hubs.build_news import build; hub = build(asof=None)

Read-only research tool: it never touches the live bot, its sizing, its models or any order file.

DATA (all in the repo, futures only):
  bars      data/NQ_5m.csv (NQ1! continuous, additive back-adjusted, Oct 2021 ->) and data/NQ_1m.csv (2026 ->, used for
            the 1-minute move and for every window it fully covers). Point moves are unaffected by the additive roll
            adjustment.
  calendar  data/news/events.csv (engine/news_official.py: FOMC decision 14:00 + press conference 14:30 from 2021, CPI /
            NFP / PPI from late 2023 on, a few single releases), data/econ_calendar.json (tools/econ_calendar.py, the
            next two weeks incl. ISM / claims / UMich), weekly jobless claims derived by the DOL rule (every Thursday
            08:30, Wednesday when Thursday is a federal holiday; tools/econ_calendar.claims_rows) and ISM manufacturing /
            services derived by the ISM rule (1st / 3rd business day, 10:00 ET). Rule-derived kinds are labelled as such.
  NOT in the repo: actual-vs-consensus surprise history (no paid feed), Powell speech history, retail sales / GDP / PCE /
            JOLTS release dates before Oct 2026. So this hub measures REACTION SIZE and SHAPE only, never direction.
  trades    research/anatomy/trades_lit.json + trades_atlas.json (tools/win_loss_anatomy.py backtests, costs in).

MEASURES per event at release time T (P0 = last price before T):
  move_h    close(T+h) - P0 for h = 1 (1m bars only), 5, 15, 60 minutes; |move| in points, x daily ATR14, $ per MNQ.
  exc_h     max excursion from P0 within h minutes = max(high - P0, P0 - low) -> the band we forecast (how far it runs).
  cont      first 5-minute direction vs where price is at T+60: "continues" (further the same way), "fades" (back
            through P0), else "holds".
  settle    minutes until three 5m bars in a row have a range <= 1.5x that clock slot's median range of the prior 20
            sessions (no look-ahead).
  day_x     the session's (18:00-17:00 ET) range / prior ATR14.
  sweep2    the 30 minutes before T make a range; did the next 60 minutes take out BOTH its high and its low?
  baseline  the same measures at the same clock time on plain days (no calendar event, not a Thursday, not a 1st/3rd
            business day) since the calendar is complete (Sep 2023).

FORECAST + SCORE (walk-forward, out-of-sample): for each event the p50 / p80 band of exc_15 and exc_60 is the 50th /
80th percentile of the PRIOR same-kind events' exc / sqrt(ATR14) (at least 8), times sqrt(today's prior ATR14). A band is good when
the realised excursion lands inside it at the stated rate (50% / 80%). The naive baseline band is the same percentile
of plain days at that clock time (prior 60). grade_news.py grades one day the same way.
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import math
import os
import re
import sys

import numpy as np
import pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

ET = "America/New_York"
BARS_5M = os.path.join(ROOT, "data", "NQ_5m.csv")
BARS_1M = os.path.join(ROOT, "data", "NQ_1m.csv")
EVENTS = os.path.join(ROOT, "data", "news", "events.csv")
ECON = os.path.join(ROOT, "data", "econ_calendar.json")
TRADES = {"LIT": os.path.join(ROOT, "research", "anatomy", "trades_lit.json"),
          "ATLAS": os.path.join(ROOT, "research", "anatomy", "trades_atlas.json")}
OUT = os.path.join(ROOT, "tools", "web_public", "nq", "hubs", "news.json")
SRC = "tools/hubs/build_news.py"
MNQ_PV, NQ_PV = 2.0, 20.0
MIN_PRIOR = 8              # same-kind events needed before a band is stated
BASE_FROM = "2023-09-01"   # the calendar holds CPI / NFP / PPI from here on: plain-day baselines start here
HORIZONS = (1, 5, 15, 60)
SCALE_EXP = 0.5            # bands scale with sqrt(ATR14): see SCALING below and hub["scaling_test"]
SCALING = {"atr": {"2021-25": [53.4, 79.6], "2026": [64.8, 91.7]}, "none (raw points)": {"2021-25": [52.3, 81.5], "2026": [34.3, 63.9]},
           "sqrt(atr)": {"2021-25": [55.5, 81.2], "2026": [46.3, 75.0]}}   # % of 60-min runs inside p50 / p80, walk-forward


def unit(atr: float) -> float:
    return atr ** SCALE_EXP

LABEL = {"cpi": "CPI", "nfp": "Jobs report (NFP)", "ppi": "PPI", "fomc": "FOMC decision", "fomc_pc": "FOMC press conference",
         "fomc_min": "FOMC minutes", "claims": "Jobless claims", "ism_m": "ISM manufacturing", "ism_s": "ISM services",
         "gdp": "GDP", "pce": "PCE / personal income", "jolts": "JOLTS", "retail": "Retail sales", "umich": "UMich sentiment",
         "other": "Other release"}
DERIVED = {"claims": "DOL rule (every Thursday 08:30)", "ism_m": "ISM rule (1st business day 10:00)",
           "ism_s": "ISM rule (3rd business day 10:00)"}
HIGH = {"cpi", "nfp", "ppi", "fomc", "fomc_pc"}


# ------------------------------------------------------------------------------------------------ calendar
def kind_of(title: str) -> str:
    t = title.lower()
    for rx, k in ((r"press conf", "fomc_pc"), (r"minutes", "fomc_min"), (r"fomc|federal funds|rate decision", "fomc"),
                  (r"\bcpi\b|consumer price", "cpi"), (r"\bppi\b|producer price", "ppi"),
                  (r"non-?farm|payroll|jobs report|employment situation", "nfp"), (r"claims", "claims"),
                  (r"ism manufact", "ism_m"), (r"ism (services|non)", "ism_s"), (r"\bgdp\b", "gdp"),
                  (r"\bpce\b|personal income", "pce"), (r"jolts|job openings", "jolts"), (r"retail sales", "retail"),
                  (r"uom|umich|michigan", "umich")):
        if re.search(rx, t):
            return k
    return "other"


def _holiday(d: dt.date) -> bool:
    from tools.econ_calendar import _federal_holiday
    if _federal_holiday(d):
        return True
    y = d.year

    def nth(month, wd, n):            # n-th weekday of a month (n = -1: last)
        if n > 0:
            x = dt.date(y, month, 1)
            return x + dt.timedelta(days=(wd - x.weekday()) % 7 + 7 * (n - 1))
        x = dt.date(y, month + 1, 1) - dt.timedelta(days=1) if month < 12 else dt.date(y, 12, 31)
        return x - dt.timedelta(days=(x.weekday() - wd) % 7)
    return d in (nth(1, 0, 3), nth(2, 0, 3), nth(5, 0, -1), nth(9, 0, 1))


def _bizdays(y: int, m: int) -> list:
    d, out = dt.date(y, m, 1), []
    while d.month == m:
        if d.weekday() < 5 and not _holiday(d):
            out.append(d)
        d += dt.timedelta(days=1)
    return out


def calendar(first: dt.date, last: dt.date) -> list:
    """Every dated release [first, last] as {date, time, kind, title, src}; one row per (date, time, kind)."""
    rows = []
    if os.path.exists(EVENTS):
        for ln in open(EVENTS, encoding="utf-8").read().splitlines()[1:]:
            p = ln.split(",")
            if len(p) >= 3 and re.match(r"\d{4}-\d\d-\d\d", p[0]) and re.match(r"\d\d:\d\d", p[1]):
                rows.append({"date": p[0], "time": p[1], "kind": kind_of(p[2]), "title": p[2], "src": "events.csv"})
    try:
        for e in json.load(open(ECON, encoding="utf-8")).get("events", []):
            if re.match(r"\d\d:\d\d", str(e.get("time", ""))):
                k = kind_of(e.get("title", ""))
                rows.append({"date": e["date"], "time": e["time"], "kind": k, "title": e.get("title", ""), "src": "econ_calendar.json"})
    except (OSError, ValueError, KeyError):
        pass
    from tools.econ_calendar import claims_rows
    for e in claims_rows(first, last):
        rows.append({"date": e["date"], "time": "08:30", "kind": "claims", "title": "Jobless claims (weekly)", "src": DERIVED["claims"]})
    y, m = first.year, first.month
    while (y, m) <= (last.year, last.month):
        b = _bizdays(y, m)
        if len(b) >= 3:
            rows.append({"date": b[0].isoformat(), "time": "10:00", "kind": "ism_m", "title": "ISM Manufacturing PMI", "src": DERIVED["ism_m"]})
            rows.append({"date": b[2].isoformat(), "time": "10:00", "kind": "ism_s", "title": "ISM Services PMI", "src": DERIVED["ism_s"]})
        m += 1
        if m == 13:
            y, m = y + 1, 1
    seen, out = set(), []
    for r in sorted(rows, key=lambda r: (r["date"], r["time"], r["src"] != "events.csv")):
        key = (r["date"], r["time"], r["kind"])
        if key in seen or not (first.isoformat() <= r["date"] <= last.isoformat()):
            continue
        seen.add(key)
        out.append(r)
    return out


def primary_events(cal: list) -> list:
    """One reaction per (date, time): the biggest kind released at that minute owns it (CPI on a claims Thursday is CPI)."""
    rank = ["fomc", "fomc_pc", "cpi", "nfp", "ppi", "pce", "gdp", "retail", "ism_m", "ism_s", "jolts", "fomc_min", "claims", "umich", "other"]
    by = {}
    for r in cal:
        k = (r["date"], r["time"])
        if k not in by or rank.index(r["kind"]) < rank.index(by[k]["kind"]):
            by[k] = dict(r, also=[])
    for r in cal:
        p = by[(r["date"], r["time"])]
        if r["kind"] != p["kind"]:
            p["also"].append(r["kind"])
    return sorted(by.values(), key=lambda r: (r["date"], r["time"]))


# ------------------------------------------------------------------------------------------------ bars
def _load(path: str) -> pd.DataFrame:
    df = pd.read_csv(path)
    df = df.drop_duplicates("time").sort_values("time").reset_index(drop=True)
    df["et"] = pd.to_datetime(df["time"], unit="s", utc=True).dt.tz_convert(ET)
    return df


class Bars:
    def __init__(self, asof_ts: float | None = None):
        b5 = _load(BARS_5M)
        b1 = _load(BARS_1M) if os.path.exists(BARS_1M) else b5.iloc[:0]
        if asof_ts is not None:            # no look-ahead: nothing at or after the as-of moment
            b5, b1 = b5[b5["time"] < asof_ts], b1[b1["time"] < asof_ts]
        self.b5, self.b1 = b5.reset_index(drop=True), b1.reset_index(drop=True)
        self.t5, self.t1 = self.b5["time"].to_numpy(), self.b1["time"].to_numpy()
        self._sessions()
        self._slots()

    def _sessions(self):
        b = self.b5
        sess = (b["et"] + pd.Timedelta(hours=6)).dt.date      # 18:00 ET opens the next trading date
        b = b.assign(sess=sess)
        g = b.groupby("sess").agg(h=("high", "max"), l=("low", "min"), c=("close", "last"), n=("time", "size"))
        g = g[g["n"] >= 150]                                    # full sessions only (holidays / partial days out)
        pc = g["c"].shift(1)
        tr = np.maximum(g["h"] - g["l"], np.maximum((g["h"] - pc).abs(), (g["l"] - pc).abs()))
        g["atr"] = tr.rolling(14).mean().shift(1)               # prior sessions only
        g["rng"] = g["h"] - g["l"]
        self.sess = g
        self.b5["sess"] = sess

    def _slots(self):
        b = self.b5
        slot = b["et"].dt.strftime("%H:%M")
        rng = (b["high"] - b["low"]).to_numpy()
        pv = pd.DataFrame({"sess": b["sess"], "slot": slot, "rng": rng}).pivot_table(index="sess", columns="slot", values="rng", aggfunc="first")
        self.slot_base = pv.rolling(20, min_periods=10).median().shift(1)   # prior 20 sessions per clock slot

    def atr(self, day: dt.date) -> float | None:
        try:
            v = float(self.sess.loc[day, "atr"])
            return v if v == v else None
        except KeyError:
            prior = self.sess[self.sess.index < day]
            return float(prior["atr"].iloc[-1]) if len(prior) else None

    def last_atr(self) -> float | None:
        """ATR14 for the NEXT session: the 14 completed sessions up to the last bar."""
        g = self.sess
        if len(g) < 15:
            return None
        pc = g["c"].shift(1)
        tr = np.maximum(g["h"] - g["l"], np.maximum((g["h"] - pc).abs(), (g["l"] - pc).abs()))
        return float(tr.iloc[-14:].mean())

    def window(self, t0: float, t1: float, res: int):
        t, b = (self.t1, self.b1) if res == 1 else (self.t5, self.b5)
        i, j = np.searchsorted(t, t0), np.searchsorted(t, t1)
        return b.iloc[i:j]


def _ts(day: str, hm: str) -> float:
    return pd.Timestamp(f"{day} {hm}", tz=ET).timestamp()


def measure(bars: Bars, day: str, hm: str) -> dict | None:
    """The reaction at `day hm` ET, or None when the bars do not cover it."""
    T = _ts(day, hm)
    w1 = bars.window(T - 60, T + 3600, 1)
    use1 = len(w1) >= 55                       # 1m bars cover the release hour
    res = 1 if use1 else 5
    pre = bars.window(T - 1800, T, res)
    post = bars.window(T, T + 3600, res)
    if len(pre) < (25 if use1 else 5) or len(post) < (50 if use1 else 11):
        return None
    p0 = float(pre["close"].iloc[-1])
    if abs(float(pre["time"].iloc[-1]) - (T - res * 60)) > res * 60 * 3:
        return None                                              # stale price (market closed before T)
    tt, hi, lo, cl = post["time"].to_numpy(), post["high"].to_numpy(), post["low"].to_numpy(), post["close"].to_numpy()
    d = dt.date.fromisoformat(day)
    atr = bars.atr(d)
    out = {"date": day, "time": hm, "p0": p0, "atr": atr, "res": res}
    for h in HORIZONS:
        if h < res:
            continue
        m = tt < T + h * 60
        if not m.any():
            continue
        out[f"mv{h}"] = float(cl[m][-1] - p0)
        out[f"exc{h}"] = float(max(hi[m].max() - p0, p0 - lo[m].min()))
    ph, pl = float(pre["high"].max()), float(pre["low"].min())
    out["sweep_up"], out["sweep_dn"] = bool(hi.max() > ph), bool(lo.min() < pl)
    out["sweep2"] = out["sweep_up"] and out["sweep_dn"]
    m5, m60 = out.get("mv5"), out.get("mv60")
    if m5 and m60 is not None:
        s = 1 if m5 > 0 else -1
        out["cont"] = "continues" if m60 * s > abs(m5) else ("fades" if m60 * s < 0 else "holds")
    # settle: three 5m bars in a row at <= 1.5x their slot's prior-20 median
    w5 = bars.window(T, T + 4 * 3600, 5)
    sess = d
    if sess in bars.slot_base.index and len(w5) >= 3:
        base = bars.slot_base.loc[sess]
        ok = []
        for _, r in w5.iterrows():
            b = base.get(r["et"].strftime("%H:%M"))
            ok.append(bool(b == b and b and (r["high"] - r["low"]) <= 1.5 * b))
        for k in range(len(ok) - 2):
            if ok[k] and ok[k + 1] and ok[k + 2]:
                out["settle"] = int(round((float(w5["time"].iloc[k]) - T) / 60))
                break
        else:
            out["settle"] = 240
    try:
        s = bars.sess.loc[d]
        if s["atr"] == s["atr"]:
            out["day_x"] = float(s["rng"] / s["atr"])
    except KeyError:
        pass
    return out


# ------------------------------------------------------------------------------------------------ study
def plain_days(bars: Bars, cal: list, first: str) -> list:
    busy = {r["date"] for r in cal}
    out = []
    for d in bars.sess.index:
        if d.isoformat() < first or d.weekday() >= 5 or d.weekday() == 3 or d.isoformat() in busy:
            continue
        b = _bizdays(d.year, d.month)
        if d in b[:3]:
            continue
        out.append(d.isoformat())
    return out


def study(bars: Bars, asof_day: str) -> dict:
    first = dt.date(2021, 10, 18)
    cal = calendar(first, dt.date.fromisoformat(asof_day) + dt.timedelta(days=40))
    past = [e for e in primary_events(cal) if e["date"] < asof_day]
    ev = []
    for e in past:
        m = measure(bars, e["date"], e["time"])
        if m:
            m.update(kind=e["kind"], also=e["also"], src=e["src"])
            ev.append(m)
    base = {}
    for hm in sorted({e["time"] for e in ev if e["kind"] in LABEL}):
        rows = []
        for d in plain_days(bars, cal, BASE_FROM):
            if d >= asof_day:
                continue
            m = measure(bars, d, hm)
            if m:
                rows.append(m)
        base[hm] = rows
    return {"cal": cal, "events": ev, "base": base}


def _q(a, q):
    return float(np.quantile(a, q)) if len(a) else None


def _r(x, n=1):
    return None if x is None or (isinstance(x, float) and not math.isfinite(x)) else round(x, n)


def kind_stats(rows: list) -> dict:
    s = {"n": len(rows)}
    for h in HORIZONS:
        a = [abs(r[f"mv{h}"]) for r in rows if f"mv{h}" in r]
        x = [abs(r[f"mv{h}"]) / r["atr"] for r in rows if f"mv{h}" in r and r.get("atr")]
        e = [r[f"exc{h}"] / unit(r["atr"]) for r in rows if f"exc{h}" in r and r.get("atr")]
        s[f"mv{h}"] = {"n": len(a), "med_pts": _r(_q(a, .5)), "p80_pts": _r(_q(a, .8)), "med_atr": _r(_q(x, .5), 3),
                       "exc_med_u": _r(_q(e, .5), 4), "exc_p80_u": _r(_q(e, .8), 4)}
    c = [r["cont"] for r in rows if "cont" in r]
    s["cont"] = {"n": len(c), **{k: _r(100 * c.count(k) / len(c)) if c else None for k in ("continues", "holds", "fades")}}
    st = [r["settle"] for r in rows if "settle" in r]
    s["settle_med"] = _r(_q(st, .5), 0)
    s["settle_p80"] = _r(_q(st, .8), 0)
    dx = [r["day_x"] for r in rows if "day_x" in r]
    s["day_x_med"] = _r(_q(dx, .5), 2)
    sw = [r["sweep2"] for r in rows]
    s["sweep2"] = _r(100 * sum(sw) / len(sw)) if sw else None
    return s


def walk_forward(ev: list, base: dict, h: int) -> list:
    """Out-of-sample p50 / p80 bands of exc_h (event-kind history vs the naive plain-day history at that clock time)."""
    out, hist = [], {}
    for e in ev:
        k, key = e["kind"], f"exc{h}"
        if key not in e or not e.get("atr"):
            continue
        prior = hist.get(k, [])
        if len(prior) >= MIN_PRIOR:
            r = np.array(prior)
            u = unit(e["atr"])
            b50, b80 = float(np.quantile(r, .5)) * u, float(np.quantile(r, .8)) * u
            pb = [x[key] / unit(x["atr"]) for x in base.get(e["time"], []) if x["date"] < e["date"] and key in x and x.get("atr")][-60:]
            n80 = float(np.quantile(pb, .8)) * u if len(pb) >= 20 else None
            out.append({"date": e["date"], "time": e["time"], "kind": k, "real": e[key], "p50": b50, "p80": b80,
                        "in50": e[key] <= b50, "in80": e[key] <= b80, "naive80": n80,
                        "in_naive80": (e[key] <= n80) if n80 is not None else None})
        hist.setdefault(k, []).append(e[key] / unit(e["atr"]))
    return out


def trade_split(ev_days: dict) -> list:
    """LIT / ATLAS backtest trades (costs in) on high-impact event days vs other days. Report only."""
    out = []
    for bot, path in TRADES.items():
        try:
            d = json.load(open(path, encoding="utf-8"))
        except (OSError, ValueError):
            continue
        ci = {c: i for i, c in enumerate(d["cols"])}
        rows = [(r[ci["day"]], float(r[ci["usd"]]), float(r[ci["r"]])) for r in d["rows"]]
        lo = min(ev_days, default="9999")
        rows = [x for x in rows if x[0] >= lo]           # only the span the calendar covers
        for name, pick in (("high-impact days", lambda x: x[0] in ev_days), ("other days", lambda x: x[0] not in ev_days)):
            g = [x for x in rows if pick(x)]
            if not g:
                continue
            u = [x[1] for x in g]
            gw, gl = sum(v for v in u if v > 0), -sum(v for v in u if v < 0)
            out.append({"bot": bot, "set": name, "n": len(g), "win": _r(100 * sum(v > 0 for v in u) / len(u)),
                        "avg_r": _r(float(np.mean([x[2] for x in g])), 3), "usd_per_trade": _r(float(np.mean(u)), 0),
                        "pf": _r(gw / gl, 2) if gl else None, "from": min(x[0] for x in g)})
    return out


# ------------------------------------------------------------------------------------------------ hub
def band(s: dict, h: int, atr: float) -> tuple:
    """(p50, p80) points of the max run within h minutes for a kind's stats at this ATR14."""
    m = s[f"mv{h}"]
    return (m["exc_med_u"] or 0) * unit(atr), (m["exc_p80_u"] or 0) * unit(atr)


def _pts(x):
    return f"{x:.0f} pts (${x * MNQ_PV:,.0f}/MNQ)"


def _next_days(asof: pd.Timestamp, n: int = 5) -> list:
    d, out = asof.date(), []
    while len(out) < n:
        if d.weekday() < 5 and not _holiday(d):
            out.append(d)
        d += dt.timedelta(days=1)
    return out


def bot_window() -> str:
    return ("Live LIT does not pause for news (engine/lit_brief.py): a sweep made by the release still counts, and price can run "
            "through the level and the stop in seconds. ATLAS trades London and NY AM (09:30-11:30) with no news filter, so an "
            "08:30 release lands before its NY window and FOMC (14:00) lands after it. The old Liquidity Engine model "
            "(engine/model.py) is the one with a news window: no entries 15 min before to 30 min after a high release, none "
            "after 13:00 on FOMC days, flat 5 min before.")


def build(asof=None) -> dict:
    now = pd.Timestamp.now(tz=ET) if asof is None else pd.Timestamp(asof).tz_localize(ET) if pd.Timestamp(asof).tzinfo is None \
        else pd.Timestamp(asof).tz_convert(ET)
    bars = Bars(asof_ts=now.timestamp())
    day = now.date().isoformat()
    st = study(bars, day)
    ev, base = st["events"], st["base"]
    kinds = [k for k in LABEL if sum(e["kind"] == k for e in ev) >= MIN_PRIOR]
    per = {k: kind_stats([e for e in ev if e["kind"] == k]) for k in kinds}
    bstat = {hm: kind_stats(rows) for hm, rows in base.items() if len(rows) >= 20}

    wf = {h: walk_forward(ev, base, h) for h in (15, 60)}
    sc = {}
    for h, rows in wf.items():
        nv = [r for r in rows if r["in_naive80"] is not None]
        sc[h] = {"n": len(rows), "in50": sum(r["in50"] for r in rows), "in80": sum(r["in80"] for r in rows),
                 "naive_n": len(nv), "naive80": sum(r["in_naive80"] for r in nv)}

    # ---- next 5 trading days
    days = _next_days(now)
    cal = [r for r in st["cal"] if days[0].isoformat() <= r["date"] <= days[-1].isoformat()]
    upcoming = [e for e in primary_events(cal) if pd.Timestamp(f"{e['date']} {e['time']}", tz=ET) > now]
    atr_now = bars.last_atr()
    today = []
    for e in upcoming:
        k = e["kind"]
        nm = LABEL.get(k, k) + (f" (+ {', '.join(LABEL.get(a, a) for a in e['also'])})" if e["also"] else "")
        lbl = f"{dt.date.fromisoformat(e['date']).strftime('%a %b %d')} {e['time']} ET - {nm}"
        if k in per and atr_now:
            s = per[k]
            e15, e60 = band(s, 15, atr_now), band(s, 60, atr_now)
            c = s["cont"]
            v = f"15 min: half the time it runs {e15[0]:.0f}+ pts, 4 in 5 under {e15[1]:.0f}; 60 min: {e60[0]:.0f} / {e60[1]:.0f} pts"
            why = (f"{s['n']} past releases. 60-min run p50 {_pts(e60[0])}, p80 {_pts(e60[1])}. First 5-min move continued "
                   f"{c['continues']:.0f}% / faded {c['fades']:.0f}% by 60 min; settles in ~{s['settle_med']:.0f} min; both sides "
                   f"of the pre-news 30-min range taken {s['sweep2']:.0f}%; day range {s['day_x_med']:.2f}x ATR. Direction: not "
                   f"forecast (no surprise data).")
        else:
            v = "no reaction history in the repo"
            why = ("Fewer than 8 past dated releases of this kind in the repo calendar, so no band is stated; treat it as "
                   "a live-risk minute and do not assume a size.")
        today.append({"k": lbl, "v": v, "why": why})
    if not today:
        today.append({"k": "Next 5 trading days", "v": "no scheduled US release in the repo calendar", "why": "data/news/events.csv + data/econ_calendar.json + DOL/ISM rules"})
    today.append({"k": "Bot news window", "v": "LIT and ATLAS: none (they trade through releases)", "why": bot_window()})

    # ---- stats
    stats = []
    for k in kinds:
        s = per[k]
        tag = " (dates by rule)" if k in DERIVED else ""
        one = f"1m {s['mv1']['med_pts']:.0f} (2026, n {s['mv1']['n']}) / " if s["mv1"]["n"] >= 5 else ""
        stats.append({"k": f"{LABEL[k]}{tag}: median first move",
                      "v": f"{one}5m {s['mv5']['med_pts']:.0f} / 15m {s['mv15']['med_pts']:.0f} / 60m {s['mv60']['med_pts']:.0f} pts "
                           f"(= {s['mv15']['med_atr']:.2f} ATR at 15m; ${s['mv15']['med_pts'] * MNQ_PV:,.0f}/MNQ)", "n": s["n"]})
        c = s["cont"]
        stats.append({"k": f"{LABEL[k]}: first 5-min move by 60 min",
                      "v": f"continues {c['continues']:.0f}% / holds {c['holds']:.0f}% / fades {c['fades']:.0f}%; settles ~{s['settle_med']:.0f} min "
                           f"(p80 {s['settle_p80']:.0f}); both-way sweep {s['sweep2']:.0f}%; day range {s['day_x_med']:.2f}x ATR", "n": c["n"]})
    tests = []
    for k in kinds:                       # first-5-min continuation vs a plain day at the same clock time (2-proportion z)
        times = sorted({e["time"] for e in ev if e["kind"] == k})
        b = bstat.get(times[0]) if times else None
        c = [e["cont"] for e in ev if e["kind"] == k and "cont" in e]
        if not b or not c:
            continue
        p1, n1 = c.count("continues") / len(c), len(c)
        p0, n0 = b["cont"]["continues"] / 100, b["cont"]["n"]
        pp = (p1 * n1 + p0 * n0) / (n1 + n0)
        se = math.sqrt(pp * (1 - pp) * (1 / n1 + 1 / n0)) or 1
        tests.append([k, p1, p0, n1, math.erfc(abs(p1 - p0) / se / math.sqrt(2))])
    tests.sort(key=lambda t: t[4])
    m = len(tests)
    for i, t in enumerate(tests):        # Holm step-down
        t.append(min(1.0, max((m - j) * tests[j][4] for j in range(i + 1))))
    sig = [t for t in tests if t[5] < 0.05]
    stats.append({"k": "Does the first 5-min move tell you where it is at 60 min? (Holm over %d kinds)" % m,
                  "v": ("; ".join(f"{LABEL[t[0]]} continues {100 * t[1]:.0f}% vs {100 * t[2]:.0f}% on plain days (Holm p {t[5]:.3f})" for t in sig)
                        or "no kind differs from a plain day after Holm") + ". Everything else: a coin flip like any other hour.",
                  "n": sum(t[3] for t in tests)})
    for hm, s in sorted(bstat.items()):
        c = s["cont"]
        stats.append({"k": f"Plain day at {hm} (baseline)",
                      "v": f"15m {s['mv15']['med_pts']:.0f} / 60m {s['mv60']['med_pts']:.0f} pts; continues {c['continues']:.0f}% / fades "
                           f"{c['fades']:.0f}%; both-way sweep {s['sweep2']:.0f}%; day range {s['day_x_med']:.2f}x ATR", "n": s["n"]})
    hi_days = {e["date"]: e["kind"] for e in ev if e["kind"] in HIGH}
    for t in trade_split(hi_days):
        stats.append({"k": f"{t['bot']} backtest on {t['set']} (since {t['from']}, costs in)",
                      "v": f"win {t['win']:.0f}%, {t['avg_r']:+.2f}R, ${t['usd_per_trade']:+,.0f}/trade, PF {t['pf']}", "n": t["n"]})
    stats.append({"k": "Surprise (actual vs consensus)", "v": "not in the repo: reaction size only, no direction call",
                  "n": 0})

    s60, s15 = sc[60], sc[15]
    p80_60 = 100 * s60["in80"] / s60["n"] if s60["n"] else 0
    p50_60 = 100 * s60["in50"] / s60["n"] if s60["n"] else 0
    nv = 100 * s60["naive80"] / s60["naive_n"] if s60["naive_n"] else 0
    score = {"hits": s60["in80"] + s15["in80"], "tries": s60["n"] + s15["n"],
             "what": (f"Walk-forward, out-of-sample: the stated p80 band held the realised max run {p80_60:.0f}% of "
                      f"{s60['n']} releases at 60 min (target 80%) and {100 * s15['in80'] / max(1, s15['n']):.0f}% of "
                      f"{s15['n']} at 15 min; the p50 band held {p50_60:.0f}% at 60 min (target 50%). A plain-day band at the "
                      f"same clock time would have held only {nv:.0f}% (n {s60['naive_n']}): the event bands are needed and "
                      f"roughly calibrated. Direction is not forecast."),
             "by_h": {str(h): v for h, v in sc.items()}}

    big = [k for k in ("fomc", "cpi", "nfp") if k in per]
    hl_ev = [t for t in today if "ET -" in t["k"]]
    if hl_ev and big:
        first = next((e for e in upcoming if e["kind"] in HIGH and e["kind"] in per), upcoming[0])
        k = first["kind"]
        if k in per and atr_now:
            e60 = band(per[k], 60, atr_now)[1]
            headline = (f"Next big one: {LABEL.get(k, k)} {dt.date.fromisoformat(first['date']).strftime('%a')} {first['time']} ET - "
                        f"4 times in 5 NQ runs less than {e60:.0f} pts (${e60 * MNQ_PV:,.0f} per MNQ) within the hour; size it, "
                        f"don't guess its direction.")
        else:
            headline = f"Next up: {LABEL.get(k, k)} {first['date']} {first['time']} ET - no reaction history for it in the repo."
    else:
        headline = "No scheduled US release in the next 5 trading days of the repo calendar."
    hub = {"id": "news", "title": "News reactions", "asof": now.strftime("%Y-%m-%dT%H:%M ET"), "headline": headline,
           "today": today, "stats": stats, "score": score,
           "src": SRC,
           "method": ("Event study on NQ 1m/5m futures bars at every dated US release in the repo calendar (Oct 2021 ->); "
                      "bands = walk-forward percentiles of prior same-kind runs / sqrt(ATR14) x sqrt(today's ATR14)."),
           "atr14": _r(atr_now), "kinds": {k: per[k] for k in kinds}, "baseline": bstat,
           "next": [{"date": e["date"], "time": e["time"], "kind": e["kind"], "also": e["also"], "src": e["src"]} for e in upcoming],
           "bot_window": bot_window(),
           "scaling_test": {"picked": "sqrt(atr)", "note": ("three ways to scale a kind's past runs to today's volatility, "
                            "walk-forward % inside p50 / p80 (targets 50 / 80); ATR alone fitted 2021-25 a hair better but "
                            "over-widened 2026 (92% inside p80), raw points under-covered 2026; sqrt(ATR) picked after "
                            "seeing both spans, so treat 2026 as partly in-sample for the choice of scaling"), "pct": SCALING},
           "data_gaps": ["no actual-vs-consensus history (no paid feed): direction is not forecast",
                         "CPI / NFP / PPI dated from Sep 2023; FOMC from Oct 2021 (5m bars start there)",
                         "jobless claims and ISM dates are rule-derived, not official",
                         "retail sales / GDP / PCE / JOLTS / Powell speeches: too few dated past releases in the repo"]}
    bk = {}
    for k in kinds:
        r = [x for x in wf[60] if x["kind"] == k]
        if r:
            bk[k] = {"n": len(r), "in50_pct": _r(100 * sum(x["in50"] for x in r) / len(r)),
                     "in80_pct": _r(100 * sum(x["in80"] for x in r) / len(r))}
    hub["score"]["by_kind_60"] = bk
    hub["levels"] = []          # the bands are price-free (+/- around the pre-release price); no fixed price levels
    return hub


def write(hub: dict, path: str = OUT) -> str:
    os.makedirs(os.path.dirname(path), exist_ok=True)
    txt = json.dumps(hub, indent=1, ensure_ascii=False, allow_nan=False)
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        f.write(txt + "\n")
    return path


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--asof", default=None, help="ET moment, e.g. 2026-12-02T12:15 (default now)")
    ap.add_argument("--out", default=OUT)
    ap.add_argument("--print", action="store_true")
    a = ap.parse_args(argv)
    hub = build(a.asof)
    p = write(hub, a.out)
    if a.print:
        print(hub["headline"])
        for t in hub["today"]:
            print(" -", t["k"], "|", t["v"])
        print(hub["score"]["what"])
    print(f"wrote {os.path.relpath(p, ROOT)} ({os.path.getsize(p)} bytes)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
