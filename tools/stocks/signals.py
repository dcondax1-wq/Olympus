"""The signals. Each is a cross-sectional score at a rebalance date using ONLY data public by that date (higher = buy).

| id        | signal                                   | paper (one line)                                                            |
|-----------|------------------------------------------|-----------------------------------------------------------------------------|
| mom_12_1  | 12-month return skipping the last month  | Jegadeesh & Titman (1993), J. Finance 48(1): winners keep winning 3-12 mo.  |
| rev_1w    | minus last week's return (weekly)        | Lehmann (1990) QJE; Jegadeesh (1990) J. Finance: short-term reversal.       |
| pead      | earnings surprise (SUE) + 3-day reaction | Bernard & Thomas (1989) JAR; Chan, Jegadeesh & Lakonishok (1996) J. Finance.|
| insider   | 2+ insiders buying on the open market    | Lakonishok & Lee (2001) RFS; Cohen, Malloy & Pomorski (2012) J. Finance.    |
| quality   | gross profit / total assets (TTM)        | Novy-Marx (2013), J. Financial Economics 108(1): the other side of value.   |
| value     | earnings yield + sales yield             | Fama & French (1992) J. Finance; Lakonishok, Shleifer & Vishny (1994) JF.   |
| lowvol    | minus 1-year daily volatility            | Ang, Hodrick, Xing & Zhang (2006) J. Finance; Frazzini & Pedersen (2014).   |
| spiders   | our own spiders' calls (calls.jsonl)     | in-house; tested here like the rest once enough calls exist.                |
"""
from __future__ import annotations

import json
import os

import numpy as np
import pandas as pd

from tools.stocks import fundamentals as F

SIGNALS = {
    "mom_12_1": ("12-1 month momentum", "monthly"),
    "rev_1w": ("Short-term reversal (1 week)", "weekly"),
    "pead": ("Post-earnings drift (SUE + reaction)", "monthly"),
    "insider": ("Insider cluster buying (Form 4)", "monthly"),
    "quality": ("Quality: gross profit / assets", "monthly"),
    "value": ("Value: earnings + sales yield", "monthly"),
    "lowvol": ("Low volatility", "monthly"),
    "spiders": ("Spiders' own calls", "monthly"),
}
CITES = {
    "mom_12_1": "Jegadeesh & Titman (1993), Returns to Buying Winners and Selling Losers, J. Finance 48(1)",
    "rev_1w": "Lehmann (1990), Fads, Martingales and Market Efficiency, QJE 105(1); Jegadeesh (1990), J. Finance 45(3)",
    "pead": "Bernard & Thomas (1989), Post-Earnings-Announcement Drift, J. Accounting Research 27; Chan, Jegadeesh & Lakonishok (1996), Momentum Strategies, J. Finance 51(5)",
    "insider": "Lakonishok & Lee (2001), Are Insider Trades Informative?, RFS 14(1); Cohen, Malloy & Pomorski (2012), Decoding Inside Information, J. Finance 67(3)",
    "quality": "Novy-Marx (2013), The Other Side of Value: The Gross Profitability Premium, JFE 108(1)",
    "value": "Fama & French (1992), The Cross-Section of Expected Stock Returns, J. Finance 47(2); Lakonishok, Shleifer & Vishny (1994), J. Finance 49(5)",
    "lowvol": "Ang, Hodrick, Xing & Zhang (2006), The Cross-Section of Volatility and Expected Returns, J. Finance 61(1); Frazzini & Pedersen (2014), Betting Against Beta, JFE 111(1)",
    "spiders": "in-house spider calls (research/spiders/calls.jsonl)",
}
SPIDER_CALLS = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))),
                            "research", "spiders", "calls.jsonl")


class Data:
    """Everything a backtest needs, already loaded: daily prices (adjusted), raw close, high/low, benchmarks,
    SEC fundamentals per ticker, earnings events, insider buys."""

    def __init__(self, px, raw, hi, lo, bench, facts, subs, insiders, ciks):
        self.px, self.raw, self.hi, self.lo = px, raw, hi, lo
        self.bench = bench                      # DataFrame SPY, QQQ adjusted closes
        self.facts, self.subs, self.ciks = facts, subs, ciks
        self.insiders = insiders                # DataFrame filed, cik, owner, value, accn
        self.tickers = list(px.columns)
        self._fund = {}
        self.sic = {}                           # cik -> SIC code (financials out of quality)

    # ---------- helpers ----------
    def month_ends(self, start="2010-01-01"):
        idx = self.bench.index[self.bench.index >= start]
        s = pd.Series(idx, index=idx)
        return pd.DatetimeIndex(s.groupby([idx.year, idx.month]).max().values)

    def week_ends(self, start="2010-01-01"):
        idx = self.bench.index[self.bench.index >= start]
        s = pd.Series(idx, index=idx)
        return pd.DatetimeIndex(s.groupby(idx.to_period("W-FRI")).max().values)

    def fund(self, dates):
        key = (dates[0], dates[-1], len(dates))
        if key not in self._fund:
            panels = {}
            for t in self.tickers:
                f = self.facts.get(t)
                if f:
                    panels[t] = F.company_panel(f, dates)
            out = {}
            for name in ("ttm_rev", "ttm_gp", "ttm_ni", "assets", "shares"):
                out[name] = pd.DataFrame({t: p[name] for t, p in panels.items()}, index=dates).reindex(columns=self.tickers)
            self._fund[key] = out
        return self._fund[key]

    def mcap(self, dates):
        """Market value = raw close x shares, shares carried across splits with the raw/adjusted ratio."""
        f = self.fund(dates)
        raw = self.raw.reindex(dates, method="ffill")
        ratio = (self.raw / self.px)
        sh = f["shares"]
        # split factor between the shares' filing and today: ratio at filing / ratio now (both on the same day grid)
        r_now = ratio.reindex(dates, method="ffill")
        r_at = _ratio_at_filing(ratio, self.facts, self.tickers, dates)
        adj = (r_at / r_now).where(lambda x: (x > 0.02) & (x < 60), 1.0).fillna(1.0)
        return raw * sh * adj

    def universe(self, dates, top=300, min_days=260):
        """Point-in-time membership: the `top` biggest by market value with >= min_days of price history."""
        mc = self.mcap(dates)
        hist = self.px.notna().cumsum().reindex(dates, method="ffill")
        mc = mc.where(hist >= min_days)
        rk = mc.rank(axis=1, ascending=False)
        return rk <= top

    # ---------- signals ----------
    def sig_mom_12_1(self, dates):
        p = self.px.reindex(self.px.index.union(dates)).ffill()
        p1 = p.shift(21).reindex(dates)
        p12 = p.shift(252).reindex(dates)
        return p1 / p12 - 1

    def sig_rev_1w(self, dates):
        p = self.px.reindex(self.px.index.union(dates)).ffill()
        return -(p.reindex(dates) / p.shift(5).reindex(dates) - 1)

    def sig_lowvol(self, dates):
        r = self.px.pct_change(fill_method=None)
        v = r.rolling(252, min_periods=200).std()
        return -v.reindex(dates, method="ffill")

    def sig_quality(self, dates):
        """Novy-Marx leaves out financials (banks / insurers have no meaningful gross profit): SIC 6000-6799."""
        f = self.fund(dates)
        q = f["ttm_gp"] / f["assets"]
        fin = [t for t in self.tickers if 6000 <= (self.sic.get(self.ciks.get(t)) or 0) <= 6799]
        if fin:
            q[fin] = np.nan
        return q

    def sig_value(self, dates):
        f = self.fund(dates)
        mc = self.mcap(dates)
        ey, sy = f["ttm_ni"] / mc, f["ttm_rev"] / mc
        return (ey.rank(axis=1, pct=True) + sy.rank(axis=1, pct=True)) / 2

    def pead_events(self):
        if hasattr(self, "_pead"):
            return self._pead
        spy = self.bench["SPY"]
        rows = []
        for t in self.tickers:
            f, s = self.facts.get(t), self.subs.get(t) or {}
            if not f:
                continue
            ev = F.eps_events(f, s.get("er", []))
            px = self.px[t].dropna()
            if ev.empty or px.empty:
                continue
            idx = px.index
            for _, e in ev.iterrows():
                k = idx.searchsorted(pd.Timestamp(e["known"]))
                if k < 1 or k + 1 >= len(idx):
                    continue
                d0, d1 = idx[k - 1], idx[k + 1]             # close before the release -> close the day after
                car = px[d1] / px[d0] - (spy.asof(d1) / spy.asof(d0))
                rows.append([t, pd.Timestamp(e["known"]), d1, float(e["sue"]), float(car), e["ref"], e["end"]])
        self._pead = pd.DataFrame(rows, columns=["ticker", "known", "tradable", "sue", "car", "ref", "end"])
        return self._pead

    def sig_pead(self, dates, window_days=70):
        ev = self.pead_events()
        out = pd.DataFrame(np.nan, index=dates, columns=self.tickers)
        if ev.empty:
            return out
        for d in dates:
            e = ev[(ev["tradable"] <= d) & (ev["tradable"] > d - pd.Timedelta(days=window_days))]
            if e.empty:
                continue
            e = e.sort_values("tradable").drop_duplicates("ticker", keep="last")
            z = (e["sue"].clip(-5, 5).rank(pct=True) + e["car"].rank(pct=True)) / 2
            out.loc[d, e["ticker"].values] = z.values
        return out

    def sig_insider(self, dates, window_days=90):
        """Score only where 2+ different insiders bought in the window; score = log10(buy $ / market value x 1e6)."""
        out = pd.DataFrame(np.nan, index=dates, columns=self.tickers)
        ins = self.insiders
        if ins is None or ins.empty:
            return out
        by_cik = {c: t for t, c in self.ciks.items()}
        ins = ins[ins["cik"].isin(by_cik)].copy()
        ins["ticker"] = ins["cik"].map(by_cik)
        mc = self.mcap(dates)
        for d in dates:
            w = ins[(ins["filed"] <= d) & (ins["filed"] > d - pd.Timedelta(days=window_days))]
            if w.empty:
                continue
            g = w.groupby("ticker").agg(n=("owner", "nunique"), val=("value", "sum"))
            g = g[g["n"] >= 2]
            for t, r in g.iterrows():
                m = mc.at[d, t] if t in mc.columns else np.nan
                if m and m == m and m > 0:
                    out.at[d, t] = np.log10(max(r["val"], 1) / m * 1e6) + 0.25 * (r["n"] - 2)
        return out

    def sig_spiders(self, dates):
        """research/spiders/calls.jsonl rows like {"date","ticker","score" or "direction"} -> latest call within 30 days."""
        out = pd.DataFrame(np.nan, index=dates, columns=self.tickers)
        calls = load_spider_calls()
        if calls.empty:
            return out
        for d in dates:
            w = calls[(calls["date"] <= d) & (calls["date"] > d - pd.Timedelta(days=30))]
            w = w.sort_values("date").drop_duplicates("ticker", keep="last")
            w = w[w["ticker"].isin(self.tickers)]
            out.loc[d, w["ticker"].values] = w["score"].values
        return out

    def signal(self, sid, dates):
        return getattr(self, "sig_" + sid)(dates)


def _ratio_at_filing(ratio, facts, tickers, dates):
    """raw/adjusted price ratio on the day each date's shares figure was filed (so a later split rescales it)."""
    out = pd.DataFrame(np.nan, index=dates, columns=tickers)
    for t in tickers:
        f = facts.get(t)
        if not f or t not in ratio.columns:
            continue
        inst = F.instant(f.get("shares", []))
        if inst.empty:
            continue
        r = ratio[t].dropna()
        if r.empty:
            continue
        filed = pd.to_datetime(inst["filed"])
        rv = pd.Series(r.reindex(r.index.union(filed)).ffill().reindex(filed).values, index=filed)
        rv = rv[~rv.index.duplicated(keep="last")]
        out[t] = rv.reindex(rv.index.union(dates)).ffill().reindex(dates).values
    return out


def load_spider_calls(path=SPIDER_CALLS) -> pd.DataFrame:
    rows = []
    if os.path.exists(path):
        with open(path, encoding="utf-8") as fh:
            for line in fh:
                try:
                    r = json.loads(line)
                except ValueError:
                    continue
                t = (r.get("ticker") or r.get("symbol") or "").upper()
                d = r.get("date") or r.get("asof") or r.get("ts")
                if not t or not d:
                    continue
                sc = r.get("score")
                if sc is None:
                    dirn = str(r.get("direction") or r.get("call") or "").lower()
                    sc = 1.0 if dirn in ("long", "buy", "up", "bull", "bullish") else -1.0 if dirn in ("short", "sell", "down", "bear", "bearish") else None
                if sc is None:
                    continue
                rows.append((pd.Timestamp(str(d)[:10]), t, float(sc)))
    return pd.DataFrame(rows, columns=["date", "ticker", "score"])
