"""Night 1217: the research helper's OTHER-MARKET candidates as data-ready rules (CANDIDATES.md v1, commit 77d0e01e, where each
rule was written down before any data existed). Paper research only; nothing here trades or touches live config.

    python -X utf8 research/edge_1217/xmarket.py MGC            # data/MGC_1m.csv (tools/nt_import.py output) -> xmarket_MGC.json
    python -X utf8 research/edge_1217/xmarket.py NQ --tf 5m      # sanity run on NQ (C02 = the Drive-T port, C10 100-pt numbers)
    python -X utf8 research/edge_1217/xmarket.py selftest        # synthetic random-walk market: every rule runs, ~0 edge

Rules (helper ids): C02 pit-open drive (MGC 08:20, MCL 09:00; NQ / M2K / MYM 09:30 as a check), C03 crude EIA Wednesday
range break / failed-break fade (MCL), C07 FX-fix dollar cycle (M6E), C09 London-open Asian-range break (M6E), C10 round-number
cascades / bounces (M6E, MGC, MCL, NQ). Variants are the helper's, nothing tuned here.
Report per variant and span (2021-25 when the export reaches back, 2026 Jan-Jun = pick, Jul-Oct = check, Nov-Dec): trades,
trades a week, win %, PF, net $ per micro, $ a month, max DD, average R, costs as % of R, $400-risk net, coin-flip placebo p,
Holm within each candidate, and the repo bar (net > 0 and PF >= 1.15 in every span present, >= 10 trades in each 2026 half,
Holm p < 0.05, 2-4 trades a week).
"""
from __future__ import annotations

import argparse
import collections
import json
import math
import os
import sys

import numpy as np
import pandas as pd

import importlib.util

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
_spec = importlib.util.spec_from_file_location("edge1217_tpo", os.path.join(HERE, "tpo.py"))   # holm, placebo_p (no sys.path change)
tpo = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(tpo)

# micro contracts the owner would trade. MGC / MCL from engine/lit_markets.py (commission = ESTIMATE, check MFFU's table);
# M6E / MYM commission = ESTIMATE (MFFU equity micros are $1.90). pit_open / settle in ET minutes after midnight.
MARKETS = {
    "MGC": {"tick": 0.10, "pv": 10.0, "comm": 2.40, "pit_open": 500, "settle": 810, "round": 10.0, "sess": (500, 810)},
    "MCL": {"tick": 0.01, "pv": 100.0, "comm": 2.40, "pit_open": 540, "settle": 870, "round": 0.50, "sess": (540, 870)},
    "M6E": {"tick": 0.0001, "pv": 12500.0, "comm": 1.90, "pit_open": 500, "settle": 900, "round": 0.0050, "sess": (120, 660)},
    "M2K": {"tick": 0.10, "pv": 5.0, "comm": 1.90, "pit_open": 570, "settle": 960, "round": 10.0, "sess": (570, 960)},
    "MYM": {"tick": 1.0, "pv": 0.50, "comm": 1.90, "pit_open": 570, "settle": 960, "round": 100.0, "sess": (570, 960)},
    "NQ": {"tick": 0.25, "pv": 2.0, "comm": 1.90, "pit_open": 570, "settle": 960, "round": 100.0, "sess": (570, 960)},
    "ES": {"tick": 0.25, "pv": 5.0, "comm": 1.90, "pit_open": 570, "settle": 960, "round": 50.0, "sess": (570, 960)},   # MES
}
ALIASES = {"6E": "M6E", "GC": "MGC", "CL": "MCL", "RTY": "M2K", "YM": "MYM", "MNQ": "NQ"}
SPANS = {"2021-25": ("2021-01-01", "2025-12-31"), "2026H1": ("2026-01-01", "2026-06-30"),
         "2026H2": ("2026-07-01", "2026-10-31"), "NovDec": ("2026-11-01", "2026-12-31")}
BAR_SPANS = ("2021-25", "2026H1", "2026H2")


# ============================================================================================== data
class Bars:
    """Bars with ET minute keys: key = ET calendar day number x 1440 + minute of day (weekday windows only, no DST issue)."""

    def __init__(self, df):
        df = df.sort_values("time").reset_index(drop=True)
        et = pd.to_datetime(df.time, unit="s", utc=True).dt.tz_convert("America/New_York")
        day = (et.dt.tz_localize(None).dt.normalize() - pd.Timestamp("1970-01-01")).dt.days.to_numpy()
        self.hm = (et.dt.hour * 60 + et.dt.minute).to_numpy()
        self.key = day * 1440 + self.hm
        self.dayno = day
        self.date = et.dt.date.astype(str).to_numpy()
        self.wd = et.dt.weekday.to_numpy()
        self.O, self.H, self.L, self.C = (df[k].to_numpy(float) for k in ("open", "high", "low", "close"))
        self.tf = int(np.median(np.diff(df.time.to_numpy()[:2000]))) // 60 if len(df) > 10 else 1
        self.days = sorted(set(day[self.wd < 5]))
        self.dstr = {d: str((pd.Timestamp("1970-01-01") + pd.Timedelta(days=int(d))).date()) for d in self.days}
        # trading-day ranges (18:00 ET opens the next day): ATR14 known before the day
        tday = (day + (self.hm >= 18 * 60)).astype(int)
        g = pd.DataFrame({"t": tday, "h": self.H, "l": self.L, "c": self.C}).groupby("t").agg(h=("h", "max"), l=("l", "min"), c=("c", "last"))
        pc = g.c.shift(1)
        tr = np.maximum(g.h - g.l, np.maximum((g.h - pc).abs(), (g.l - pc).abs()))
        self.atr14 = (tr.rolling(14, min_periods=10).mean().shift(1)).to_dict()

    def win(self, k0, k1):
        """Indices of bars with key in [k0, k1)."""
        return np.searchsorted(self.key, k0), np.searchsorted(self.key, k1)


def load(sym, data_dir=None, tf="1m"):
    data_dir = data_dir or os.path.join(ROOT, "data")
    p = os.path.join(data_dir, f"{sym}_{tf}.csv")
    df = pd.read_csv(p)[["time", "open", "high", "low", "close", "volume"]]
    return Bars(df)


# ============================================================================================== execution
def walk(B, i, i_last, d, entry, stop, tgt=None):
    """Position on from bar i's open; stop first (opens through it = fill at the open), target needs a trade-through,
    otherwise out at bar i_last's close. Returns (pts, worst_pts, kind, exit_index)."""
    worst = 0.0
    for j in range(i, i_last + 1):
        o, h, l = B.O[j], B.H[j], B.L[j]
        if d > 0:
            if j > i and o <= stop:
                return o - entry, min(worst, o - entry), "stop", j
            if l <= stop:
                return stop - entry, stop - entry, "stop", j
            if tgt is not None and h > tgt:
                return tgt - entry, min(worst, l - entry), "target", j
            worst = min(worst, l - entry)
        else:
            if j > i and o >= stop:
                return entry - o, min(worst, entry - o), "stop", j
            if h >= stop:
                return entry - stop, entry - stop, "stop", j
            if tgt is not None and l < tgt:
                return entry - tgt, min(worst, entry - h), "target", j
            worst = min(worst, entry - h)
    return (B.C[i_last] - entry) * d, worst, "time", i_last


def trade(B, M, i, i_last, d, stop, tgt_R=None, tgt=None, slip_ticks=2, day=None):
    """Market entry at bar i's open. slip_ticks = total ticks of slippage for the round trip (1 in + 1 out = 2)."""
    if i >= len(B.O) or i_last < i:
        return None
    entry = B.O[i]
    risk = (entry - stop) * d
    if risk <= M["tick"] * 0.5:
        return None
    if tgt is None and tgt_R is not None:
        tgt = entry + d * tgt_R * risk
    if tgt is not None and (tgt - entry) * d <= 0:
        return None
    pts, worst, kind, j = walk(B, i, i_last, d, entry, stop, tgt)
    cost = M["comm"] + slip_ticks * M["tick"] * M["pv"]
    fpts, _, _, _ = walk(B, i, i_last, -d, entry, entry + d * risk, None if tgt is None else entry - (tgt - entry))
    return {"day": day or B.date[i], "d": d, "entry": float(entry), "risk": float(risk), "pts": float(pts), "kind": kind,
            "usd": float(pts * M["pv"] - cost), "usd_flip": float(fpts * M["pv"] - cost), "R": float(pts / risk),
            "risk_usd": float(risk * M["pv"]), "cost": float(cost)}


# ============================================================================================== rules
def c02(B, M, variant, skip_days=()):
    """Pit-open drive: first 15 min after the pit open moves >= 0.15 x ATR14 -> go with it at the window close."""
    po, st = M["pit_open"], M["settle"]
    out = []
    for dn in B.days:
        ds = B.dstr[dn]
        if ds in skip_days:
            continue
        a, z = B.win(dn * 1440 + po, dn * 1440 + po + 15)
        if z - a < max(1, 15 // B.tf - 1) or B.hm[a] != po:
            continue
        atr = B.atr14.get(int(dn), np.nan)
        if not np.isfinite(atr) or atr <= 0:
            continue
        mv = B.C[z - 1] - B.O[a]
        if abs(mv) < 0.15 * atr:
            continue
        d = 1 if mv > 0 else -1
        i = z
        if i >= len(B.O) or B.key[i] >= dn * 1440 + po + 15 + 2 * B.tf:
            continue
        ex_min = st - 5 if variant == "b" else st - 60
        e0, e1 = B.win(dn * 1440 + po + 15, dn * 1440 + ex_min)
        if e1 - 1 < i:
            continue
        if variant == "c":
            stop = (B.L[a:z].min() - M["tick"]) if d > 0 else (B.H[a:z].max() + M["tick"])
        else:
            stop = B.O[i] - d * 0.6 * atr
        t = trade(B, M, i, e1 - 1, d, stop, tgt_R=2.0 if variant == "d" else None, day=ds)
        if t:
            out.append(t)
    return out


def eia_days(B):
    """Wednesday 10:30 ET; Thursday 11:00 ET when that week's Monday had no regular session (holiday)."""
    out = {}
    have = collections.Counter(B.dayno[(B.hm >= 840) & (B.hm < 960)])   # CME holiday sessions halt at 13:00 ET
    for dn in B.days:
        wd = (int(dn) + 3) % 7          # 1970-01-01 was a Thursday -> weekday 3
        if wd == 2:
            mon = dn - 2
            if have.get(mon, 0) < (6 if B.tf >= 5 else 30):
                out[dn + 1] = 660
            else:
                out[dn] = 630
    return out


def c03(B, M, variant):
    """Crude EIA: R = first 5 minutes after the release; break (2R / time) or failed-break fade."""
    out = []
    rs = []
    ev = eia_days(B)
    for dn in sorted(ev):
        rel = ev[dn]
        ds = B.dstr.get(dn)
        if ds is None:
            continue
        a, z = B.win(dn * 1440 + rel, dn * 1440 + rel + 5)
        if z - a < 1:
            continue
        Rh, Rl = B.H[a:z].max(), B.L[a:z].min()
        r = Rh - Rl
        med = np.median(rs[-20:]) if len(rs) >= 5 else np.nan
        rs.append(r)
        if not np.isfinite(med) or r > 1.5 * med or r <= 0:
            continue
        s0, s1 = B.win(dn * 1440 + rel + 5, dn * 1440 + rel + 45)
        x0, x1 = B.win(dn * 1440 + rel + 5, dn * 1440 + rel + 120)       # exit by 12:30 (10:30 release) / 13:00
        last = x1 - 1
        for j in range(s0, s1):
            up, dn_ = B.C[j] > Rh, B.C[j] < Rl
            if not (up or dn_):
                continue
            d = 1 if up else -1
            if variant in ("break2R", "break_time"):
                stop = (Rl - M["tick"]) if d > 0 else (Rh + M["tick"])
                t = trade(B, M, j + 1, last, d, stop, tgt_R=2.0 if variant == "break2R" else None, slip_ticks=4, day=ds)
                if t:
                    out.append(t)
                break
            # fade: closes back inside within 3 bars
            for k in range(j + 1, min(j + 4, s1 + 3, len(B.C))):
                if Rl <= B.C[k] <= Rh:
                    ext = B.H[j:k + 1].max() if d > 0 else B.L[j:k + 1].min()
                    stop = ext + M["tick"] if d > 0 else ext - M["tick"]
                    tgt = Rl if d > 0 else Rh
                    t = trade(B, M, k + 1, last, -d, stop, tgt=tgt, slip_ticks=4, day=ds)
                    if t:
                        out.append(t)
                    break
            break
    return out


def c07(B, M, variant):
    """FX-fix dollar cycle: short 02:00 -> 08:10, long 11:00 -> 15:55 (stop 1 x ATR14, catastrophic only)."""
    out = []
    for dn in B.days:
        atr = B.atr14.get(int(dn), np.nan)
        if not np.isfinite(atr):
            continue
        legs = []
        if variant in ("short", "both"):
            legs.append((-1, 120, 490))
        if variant in ("long", "both"):
            legs.append((1, 660, 955))
        for d, t0, t1 in legs:
            a, z = B.win(dn * 1440 + t0, dn * 1440 + t1)
            if z - a < 3 or B.hm[a] > t0 + 2 * B.tf:
                continue
            t = trade(B, M, a, z - 1, d, B.O[a] - d * atr, day=B.dstr[dn])
            if t:
                out.append(t)
    return out


def c09(B, M, variant):
    """London open: Asian range 19:00-02:00 ET; first 5m close outside it 02:00-05:00 -> break; stop = mid; 1.5 x range or 08:10."""
    out = []
    rngs = []
    for dn in B.days:
        a, z = B.win((dn - 1) * 1440 + 19 * 60, dn * 1440 + 120)
        if z - a < 10:
            continue
        Ah, Al = B.H[a:z].max(), B.L[a:z].min()
        r = Ah - Al
        med = np.median(rngs[-20:]) if len(rngs) >= 5 else np.nan
        rngs.append(r)
        if not np.isfinite(med) or r > 1.5 * med or r <= 0:
            continue
        mid = (Ah + Al) / 2.0
        s0, s1 = B.win(dn * 1440 + 120, dn * 1440 + 300)
        x0, x1 = B.win(dn * 1440 + 120, dn * 1440 + 490)
        for j in range(s0, s1):
            if (B.hm[j] + B.tf) % 5:                 # only 5m closes (on 1m data: the bar ending at :x0 / :x5)
                continue
            c = B.C[j]
            d = 1 if c > Ah else -1 if c < Al else 0
            if not d:
                continue
            if (variant == "short" and d > 0) or (variant == "long" and d < 0):
                break
            t = trade(B, M, j + 1, x1 - 1, d, mid, tgt=B.O[min(j + 1, len(B.O) - 1)] + d * 1.5 * r, day=B.dstr[dn])
            if t:
                out.append(t)
            break
    return out


def c10(B, M, variant):
    """Round numbers: cascade (1m close >= 2 ticks through after approaching from >= 0.5 x ATR5 away) or bounce (first touch
    that fails to close through within 3 bars). Stop 2 ticks beyond the number, target 1.5R, 30-min time exit, <= 3 a day."""
    L0, L1 = M["sess"]
    step, tk = M["round"], M["tick"]
    out = []
    r5 = []
    for dn in B.days:
        a, z = B.win(dn * 1440 + L0, dn * 1440 + L1)
        if z - a < 20:
            continue
        # ATR5: median 5-minute range of the prior 20 days' session bars
        k5 = max(1, 5 // B.tf)
        hh = [B.H[q:q + k5].max() - B.L[q:q + k5].min() for q in range(a, z - k5 + 1, k5)]
        atr5 = np.median(r5[-20:]) if len(r5) >= 5 else np.nan
        r5.append(float(np.median(hh)) if hh else np.nan)
        if not np.isfinite(atr5) or atr5 <= 0:
            continue
        n, free, touched = 0, a, set()
        for j in range(a + 1, z - 1):
            if j < free or n >= 3:
                continue
            c, cp = B.C[j], B.C[j - 1]
            if variant == "cascade":
                lv = math.floor(c / step) * step if c > cp else math.ceil(c / step) * step
                up = cp <= lv < c - 2 * tk + 1e-12
                dn_ = cp >= lv > c + 2 * tk - 1e-12
                if not (up or dn_):
                    continue
                d = 1 if up else -1
                lb = B.C[max(a, j - 30):j]
                if not len(lb) or (d > 0 and lb.min() > lv - 0.5 * atr5) or (d < 0 and lb.max() < lv + 0.5 * atr5):
                    continue
                stop = lv - 2 * tk if d > 0 else lv + 2 * tk
                i_last = min(z - 1, j + max(1, 30 // B.tf))
                t = trade(B, M, j + 1, i_last, d, stop, tgt_R=1.5, day=B.dstr[dn])
            else:
                h, l = B.H[j], B.L[j]
                lv_up = math.ceil(cp / step) * step          # the next number above the prior close
                lv_dn = math.floor(cp / step) * step
                d = 0
                if h >= lv_up and cp < lv_up and lv_up not in touched:
                    lv, d = lv_up, -1
                elif l <= lv_dn and cp > lv_dn and lv_dn not in touched:
                    lv, d = lv_dn, 1
                if not d:
                    continue
                touched.add(lv)
                if j + 3 >= z:
                    continue
                cl = B.C[j:j + 3]
                if (d < 0 and (cl > lv).any()) or (d > 0 and (cl < lv).any()):
                    continue
                stop = lv + 2 * tk if d < 0 else lv - 2 * tk
                i_last = min(z - 1, j + 3 + max(1, 30 // B.tf))
                t = trade(B, M, j + 3, i_last, d, stop, tgt_R=1.5, day=B.dstr[dn])
            if t:
                out.append(t)
                n += 1
                free = j + (1 if variant == "cascade" else 3) + max(1, 30 // B.tf)
    return out


RULES = {
    "C02": (c02, ("a", "b", "c", "d")),
    "C03": (c03, ("break2R", "break_time", "fade")),
    "C07": (c07, ("short", "long", "both")),
    "C09": (c09, ("both", "short", "long")),
    "C10": (c10, ("cascade", "bounce")),
}
FOR_MARKET = {"MGC": ("C02", "C10"), "MCL": ("C02", "C03", "C10"), "M6E": ("C07", "C09", "C10"), "M2K": ("C02",),
              "MYM": ("C02",), "NQ": ("C02", "C10"), "ES": ("C02", "C10")}


# ============================================================================================== scoring
def stats(T, nd, key="usd"):
    if not T or not nd:
        return {"n": 0}
    u = np.array([t[key] for t in T])
    g, l = u[u > 0].sum(), -u[u < 0].sum()
    eq = np.cumsum(u)
    dd = float((eq - np.maximum.accumulate(np.concatenate([[0.0], eq]))[1:]).min())
    return {"n": len(T), "per_wk": round(len(T) / (nd / 5.0), 2), "win": round(100 * float((u > 0).mean()), 1),
            "pf": round(g / l, 2) if l > 0 else None, "net": round(float(u.sum())), "mo": round(float(u.sum()) / (nd / 21.0)),
            "dd": round(dd), "avg_R": round(float(np.mean([t["R"] for t in T])), 3),
            "cost_pct_R": round(100 * float(np.mean([t["cost"] / t["risk_usd"] for t in T])), 1),
            "net400": round(float(sum(max(1, int(400 // (t["risk_usd"] + t["cost"]))) * t["usd"] for t in T)))}


def run(sym, data_dir=None, tf="1m", seeds=1000, bars=None, out_dir=HERE, write=True, log=print, min_sessions=20):
    """sym as exported (6E / GC / CL / RTY / YM files keep their own names); the contract spec follows ALIASES (6E -> M6E)."""
    B = bars or load(sym, data_dir, tf)
    sym = ALIASES.get(sym, sym)
    M = MARKETS[sym]
    days_by_span = {sp: [d for d in B.days if a <= B.dstr[d] <= z] for sp, (a, z) in SPANS.items()}
    eia = {B.dstr[d] for d in eia_days(B) if d in B.dstr} if sym == "MCL" else set()
    res = {"made": "2026-12-17", "market": sym, "tf": tf, "spec": M, "first_day": B.dstr[B.days[0]], "last_day": B.dstr[B.days[-1]],
           "candidates": {}}
    for cid in FOR_MARKET[sym]:
        f, variants = RULES[cid]
        rows = {}
        for v in variants:
            T = f(B, M, v, skip_days=eia) if cid == "C02" else f(B, M, v)
            row = {"spans": {sp: stats([t for t in T if SPANS[sp][0] <= t["day"] <= SPANS[sp][1]], len(days_by_span[sp]))
                             for sp in SPANS}}
            row["placebo_p"] = tpo.placebo_p(T, seeds) if T else None
            rows[v] = row
        ps = [rows[v]["placebo_p"] if rows[v]["placebo_p"] is not None else 1.0 for v in variants]
        for v, a in zip(variants, tpo.holm(ps)):
            S = rows[v]["spans"]
            present = [s for s in BAR_SPANS if len(days_by_span[s]) >= min_sessions]     # spans the export covers
            ok = bool(present) and all(S[s].get("n", 0) and S[s]["net"] > 0 and (S[s]["pf"] or 0) >= 1.15 for s in present)
            ok = ok and S["2026H1"].get("n", 0) >= 10 and S["2026H2"].get("n", 0) >= 10 and a < 0.05
            ok = ok and all(2.0 <= (S[s].get("per_wk") or 0) <= 4.0 for s in ("2026H1", "2026H2"))
            rows[v]["holm_p"] = round(a, 4)
            rows[v]["passes_bar"] = bool(ok)
            log(f"{sym} {cid}-{v}: " + " | ".join(
                f"{s} n {S[s].get('n', 0)} pf {S[s].get('pf')} net {S[s].get('net')}" for s in SPANS)
                + f" | p {rows[v]['placebo_p']} holm {rows[v]['holm_p']} PASS {ok}")
        res["candidates"][cid] = rows
    if write:
        with open(os.path.join(out_dir, f"xmarket_{sym}{'' if tf == '1m' else '_' + tf}.json"), "w", encoding="utf-8") as fh:
            json.dump(res, fh, indent=1)
    return res


def synthetic(sym="MGC", days=420, seed=7):
    """Random-walk 1m bars (no edge) for the selftest: 23 h a day, Mon-Fri, the market's tick grid."""
    M = MARKETS[sym]
    rng = np.random.default_rng(seed)
    rows, t0, px = [], pd.Timestamp("2025-01-06 18:00", tz="America/New_York"), {"MGC": 2600.0, "MCL": 70.0, "M6E": 1.08,
                                                                                    "NQ": 20000.0, "M2K": 2200.0, "MYM": 42000.0}[sym]
    sd = px * 0.0006
    t = t0
    for _ in range(days * 1380):
        if t.weekday() == 5 or (t.weekday() == 4 and t.hour >= 17) or (t.weekday() == 6 and t.hour < 18) or t.hour == 17:
            t += pd.Timedelta(minutes=1)
            continue
        o = px
        path = o + np.cumsum(rng.normal(0, sd / 2, 4))
        c = round(path[-1] / M["tick"]) * M["tick"]
        h = max(o, c, path.max())
        l = min(o, c, path.min())
        rows.append((int(t.timestamp()), o, round(h / M["tick"]) * M["tick"], round(l / M["tick"]) * M["tick"], c, 100))
        px = c
        t += pd.Timedelta(minutes=1)
    return Bars(pd.DataFrame(rows, columns=["time", "open", "high", "low", "close", "volume"]))


def selftest(log=print):
    out = {}
    for sym in ("MGC", "MCL", "M6E"):
        B = synthetic(sym, days=200)
        r = run(sym, bars=B, seeds=100, write=False, log=log)
        n = {f"{c}-{v}": sum(r["candidates"][c][v]["spans"][s].get("n", 0) for s in SPANS)
             for c in r["candidates"] for v in r["candidates"][c]}
        out[sym] = n
        log(f"selftest {sym}: trades per rule {n}")
    return out


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("sym")
    ap.add_argument("--data-dir", default=None)
    ap.add_argument("--tf", default="1m")
    ap.add_argument("--seeds", type=int, default=1000)
    a = ap.parse_args()
    if a.sym == "selftest":
        selftest()
    else:
        run(a.sym, a.data_dir, a.tf, a.seeds)
