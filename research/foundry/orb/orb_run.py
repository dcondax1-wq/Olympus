"""Foundry lane ORB (day-1221-f-orb): 10 published opening-range / session breakouts, rules frozen in PREREG.md (54fe96c06).
PAPER RESEARCH ONLY. Uses tools/quant/harness.py (bars, stats, daily, deflated Sharpe, corr) unchanged; adds a small
bar engine for stop-order entries (any bar size: 5m now, 1m when data/nt_hist lands) and a trade-level placebo.

    python -X utf8 research/foundry/orb/orb_run.py              # NQ + ES 5m, all 30 variants, placebo, eval -> results.json
    python -X utf8 research/foundry/orb/orb_run.py --tf 1m      # same on the 1-minute history (data/nt_hist/<SYM>_1m.csv)
    python -X utf8 research/foundry/orb/orb_run.py --quick      # no placebo / eval
"""
from __future__ import annotations

import argparse
import json
import math
import os
import sys

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(HERE)))
sys.path.insert(0, os.path.join(ROOT, "tools", "quant"))
import harness as H  # noqa: E402

RISK_USD = 250.0
FILLBAR = os.environ.get("ORB_FILLBAR", "worst")   # "best" = diagnostic upper bound, never the verdict
N_VARIANTS = 30
NT_HIST = os.path.join(ROOT, "data", "nt_hist")


# ============================================================================================ data
def load(sym, tf):
    if tf == "1m" and os.path.exists(os.path.join(NT_HIST, f"{sym}_1m.csv")):
        old_data, old_rolls = H.DATA, H._rolls
        H.DATA = NT_HIST
        H._rolls = lambda s: old_rolls(s) if os.path.exists(os.path.join(NT_HIST, f"{s}_rolls.json")) else _repo_rolls(s)
        try:
            b = H.load_bars(sym, "1m")
        finally:
            H.DATA, H._rolls = old_data, old_rolls
        return b
    return H.load_bars(sym, tf)


def _repo_rolls(sym):
    p = os.path.join(ROOT, "data", f"{sym}_rolls.json")
    if not os.path.exists(p):
        return np.zeros(0, np.int64)
    return np.array(sorted(int(r["switch_t"]) for r in json.load(open(p))["rolls"]), np.int64)


class Mkt:
    def __init__(self, sym, tf):
        b = load(sym, tf)
        self.sym, self.tf = sym, tf
        self.bar_min = 1 if tf == "1m" else 5
        self.T = b["t"].to_numpy(np.int64)
        self.O, self.Hh, self.L, self.C = (b[c].to_numpy(float) for c in ("open", "high", "low", "close"))
        self.MOD = b["mod"].to_numpy(np.int64)
        self.SEG = b["seg"].to_numpy(np.int64)
        self.DAYv = b["day"].values
        dayi = b["day"].values.astype("datetime64[D]").astype(np.int64)
        self.DAYI = dayi
        starts = np.r_[0, np.flatnonzero(np.diff(dayi)) + 1]
        ends = np.r_[starts[1:], len(dayi)]
        self.days = [(pd.Timestamp(b["day"].values[s]), s, e) for s, e in zip(starts, ends)]
        self.tick = H.tick_of(sym)
        self.pv = H.pv_of(sym)
        self.comm = H.comm_of(sym)
        # RTH daily table from these bars
        rows = []
        for d, s, e in self.days:
            m = self.MOD[s:e]
            k = np.flatnonzero((m >= 570) & (m < 960))
            if len(k) < 10:
                rows.append((d, np.nan, np.nan, np.nan, np.nan, -1))
                continue
            k = k + s
            rows.append((d, self.O[k[0]], self.Hh[k].max(), self.L[k].min(), self.C[k[-1]], k[0]))
        self.D = pd.DataFrame(rows, columns=["day", "o", "h", "l", "c", "i_open"])


# ============================================================================================ engine
def _rng(m, s, e, a, z):
    """indices in day [s,e) with minute-of-day in [a, z) (a > z means it wraps through midnight: evening part first)."""
    mod = m.MOD[s:e]
    if a <= z:
        k = np.flatnonzero((mod >= a) & (mod < z))
    else:
        k = np.flatnonzero((mod >= a) | (mod < z))
    return k + s


def end_index(m, i, e, exit_mod):
    """first bar index >= i+1 within the day [.., e) whose minute >= exit_mod (morning side), or a roll seam; exit at C[end-1]."""
    mod = m.MOD[i + 1:e]
    hit = np.flatnonzero((mod >= exit_mod) & (mod < 18 * 60))
    j = i + 1 + hit[0] if len(hit) else e
    seam = np.flatnonzero(m.SEG[i:j] != m.SEG[i])
    if len(seam):
        j = i + seam[0]
    return max(j, i + 1)


def walk(m, i, ref, d, sp, tp, j_end, stop_entry):
    """Exit walk from entry bar i. ref = fill price before slippage. Returns (jx, px_before_slip, reason)."""
    hi, lo, op = m.Hh[i:j_end], m.L[i:j_end], m.O[i:j_end]
    if d == 1:
        st = lo <= sp
        tg = hi >= tp if not np.isnan(tp) else np.zeros(len(st), bool)
    else:
        st = hi >= sp
        tg = lo <= tp if not np.isnan(tp) else np.zeros(len(st), bool)
    if stop_entry and len(tg):
        if FILLBAR == "best":            # diagnostic bound only: stop ignored on the fill bar, target allowed
            st = st.copy()
            st[0] = False
        else:
            tg = tg.copy()
            tg[0] = False                # pre-registered: no target on a stop-entry fill bar (worst case)
    ks = int(np.argmax(st)) if st.any() else 10 ** 9
    kt = int(np.argmax(tg)) if tg.any() else 10 ** 9
    if ks <= kt and ks < 10 ** 9:
        j = i + ks
        px = sp if j == i else (min(sp, op[ks]) if d == 1 else max(sp, op[ks]))
        return j, px, "STOP"
    if kt < 10 ** 9:
        j = i + kt
        px = tp if j == i else (max(tp, op[kt]) if d == 1 else min(tp, op[kt]))
        return j, px, "TARGET"
    return j_end - 1, m.C[j_end - 1], "EOD"


def make_trade(m, i, ref, d, sp, tp, exit_mod, e, stop_entry):
    if (sp - ref) * d >= 0:
        return None
    j_end = end_index(m, i, e, exit_mod)
    if i + 1 < len(m.SEG) and m.SEG[i + 1] != m.SEG[i]:
        return None
    jx, px, why = walk(m, i, ref, d, sp, tp, j_end, stop_entry)
    return finish(m, i, ref, d, sp, tp, jx, px, why, exit_mod, stop_entry)


def finish(m, i, ref, d, sp, tp, jx, px, why, exit_mod, stop_entry, qty=None):
    slip = H.SLIP_TICKS * m.tick
    fill = ref + d * slip
    out = px - d * slip
    pts = (out - fill) * d
    risk = abs(ref - sp)
    if qty is None:
        qty = max(1, int(math.floor(RISK_USD / (risk * m.pv)))) if risk > 0 else 1
    return {"i": i, "jx": jx, "entry_t": int(m.T[i]), "exit_t": int(m.T[jx]) + 60 * m.bar_min, "side": d, "entry": fill,
            "exit": out, "stop": sp, "target": tp, "reason": why, "pts": pts, "qty": qty,
            "usd": (pts * m.pv - m.comm) * qty, "usd1": pts * m.pv - m.comm, "r": pts / risk if risk > 0 else np.nan,
            "risk_pts": risk, "ref": ref, "exit_mod": exit_mod, "stop_entry": stop_entry}


def stop_entry_oco(m, idx, up, dn):
    """first bar in idx touching up (buy stop) or dn (sell stop). Same bar both: the level nearer that bar's open wins
    (tie: none). Returns (i, side, ref) or None."""
    if len(idx) == 0:
        return None
    hu = m.Hh[idx] >= up if up is not None else np.zeros(len(idx), bool)
    hd = m.L[idx] <= dn if dn is not None else np.zeros(len(idx), bool)
    both = hu | hd
    if not both.any():
        return None
    k = int(np.argmax(both))
    i = int(idx[k])
    if hu[k] and hd[k]:
        du, dd = abs(up - m.O[i]), abs(m.O[i] - dn)
        if du == dd:
            return None
        side = 1 if du < dd else -1
    else:
        side = 1 if hu[k] else -1
    ref = max(up, m.O[i]) if side == 1 else min(dn, m.O[i])
    return i, side, ref


# ============================================================================================ strategies
def _first_candle(m, s, e):
    k = _rng(m, s, e, 570, 575)
    if len(k) == 0 or m.MOD[k[0]] != 570:
        return None
    return m.O[k[0]], m.Hh[k].max(), m.L[k].min(), m.C[k[-1]], k[-1]


def s_zba5(m, R=10.0):
    out = []
    for d, s, e in m.days:
        fc = _first_candle(m, s, e)
        if fc is None:
            continue
        o, h, l, c, klast = fc
        if c == o:
            continue
        side = 1 if c > o else -1
        i = klast + 1
        if i >= e or m.MOD[i] < 575 or m.MOD[i] >= 955:
            continue
        ref = m.O[i]
        sp = l - m.tick if side == 1 else h + m.tick
        risk = abs(ref - sp)
        t = make_trade(m, i, ref, side, sp, ref + side * R * risk, 955, e, False)
        if t:
            out.append(t)
    return out


def s_five(m, R=2.0):
    out = []
    for d, s, e in m.days:
        fc = _first_candle(m, s, e)
        if fc is None:
            continue
        o, h, l, c, _ = fc
        up, dn = h + m.tick, l - m.tick
        hit = stop_entry_oco(m, _rng(m, s, e, 575, 660), up, dn)
        if not hit:
            continue
        i, side, ref = hit
        sp = l - m.tick if side == 1 else h + m.tick
        t = make_trade(m, i, ref, side, sp, ref + side * R * abs(ref - sp), 955, e, True)
        if t:
            out.append(t)
    return out


def _daily_feats(m):
    D = m.D.copy()
    D["mn"] = np.minimum(D["h"] - D["o"], D["o"] - D["l"])
    D["rng"] = D["h"] - D["l"]
    return D


def s_crabel(m, lb=10, cond=None):
    D = _daily_feats(m)
    st = D["mn"].rolling(lb, min_periods=lb).mean().shift(1)
    rng = D["rng"]
    nr7 = (rng == rng.rolling(7, min_periods=7).min()).shift(1).fillna(False).astype(bool)
    nr4 = (rng == rng.rolling(4, min_periods=4).min())
    inside = (D["h"] <= D["h"].shift(1)) & (D["l"] >= D["l"].shift(1))
    idnr4 = (nr4 & inside).shift(1).fillna(False).astype(bool)
    out = []
    for k, (d, s, e) in enumerate(m.days):
        io = int(D["i_open"].iat[k])
        if io < 0 or np.isnan(st.iat[k]) or st.iat[k] <= 0:
            continue
        if cond == "nr7" and not nr7.iat[k]:
            continue
        if cond == "idnr4" and not idnr4.iat[k]:
            continue
        o = m.O[io]
        up, dn = o + st.iat[k], o - st.iat[k]
        hit = stop_entry_oco(m, _rng(m, s, e, 570, 900), up, dn)
        if not hit:
            continue
        i, side, ref = hit
        sp = o - m.tick if side == 1 else o + m.tick
        t = make_trade(m, i, ref, side, sp, np.nan, 955, e, True)
        if t:
            out.append(t)
    return out


def _acd_events(m, a_frac):
    """per day: OR, A, and the ordered list of 'A made' events (bar index of the confirming close, side)."""
    D = _daily_feats(m)
    adr = D["rng"].rolling(30, min_periods=30).mean().shift(1)
    hold = 8 if m.bar_min == 1 else 1
    res = []
    for k, (d, s, e) in enumerate(m.days):
        if np.isnan(adr.iat[k]):
            continue
        orb = _rng(m, s, e, 570, 585)
        if len(orb) < (15 // m.bar_min) or m.MOD[orb[0]] != 570:
            continue
        orh, orl = m.Hh[orb].max(), m.L[orb].min()
        A = a_frac * adr.iat[k]
        up, dn = orh + A, orl - A
        idx = _rng(m, s, e, 585, 900)
        if len(idx) == 0:
            continue
        cu = m.C[idx] > up
        cd = m.C[idx] < dn
        if hold > 1:   # n straight closes beyond
            cu = pd.Series(cu).rolling(hold).sum().fillna(0).to_numpy() >= hold
            cd = pd.Series(cd).rolling(hold).sum().fillna(0).to_numpy() >= hold
        res.append((d, s, e, orh, orl, idx, cu, cd))
    return res


def s_acd(m, a_frac=0.10, kind="A"):
    out = []
    for d, s, e, orh, orl, idx, cu, cd in _acd_events(m, a_frac):
        ku = int(np.argmax(cu)) if cu.any() else 10 ** 9
        kd = int(np.argmax(cd)) if cd.any() else 10 ** 9
        if ku == kd:
            continue
        first, kf = (1, ku) if ku < kd else (-1, kd)
        if kind == "A":
            side, kk = first, kf
        else:   # C: the opposite A after the first one
            opp = cd if first == 1 else cu
            later = np.flatnonzero(opp[kf + 1:])
            if len(later) == 0:
                continue
            side, kk = -first, kf + 1 + int(later[0])
        i = int(idx[kk]) + 1
        if i >= e or m.MOD[i] >= 955:
            continue
        ref = m.O[i]
        sp = orl - m.tick if side == 1 else orh + m.tick
        t = make_trade(m, i, ref, side, sp, np.nan, 955, e, False)
        if t:
            out.append(t)
    return out


def s_asia(m, tm=1.0):
    out = []
    for d, s, e in m.days:
        box = _rng(m, s, e, 19 * 60, 180)
        box = box[(m.MOD[box] >= 19 * 60) | (m.MOD[box] < 180)]
        if len(box) < 60 // m.bar_min:
            continue
        bh, bl = m.Hh[box].max(), m.L[box].min()
        hgt = bh - bl
        hit = stop_entry_oco(m, _rng(m, s, e, 180, 420), bh + m.tick, bl - m.tick)
        if not hit:
            continue
        i, side, ref = hit
        sp = bl - m.tick if side == 1 else bh + m.tick
        tp = bh + tm * hgt if side == 1 else bl - tm * hgt
        t = make_trade(m, i, ref, side, sp, tp, 690, e, True)
        if t:
            out.append(t)
    return out


def s_lor(m, mins=30, R=2.0):
    out = []
    for d, s, e in m.days:
        rg = _rng(m, s, e, 180, 180 + mins)
        if len(rg) < mins // m.bar_min or m.MOD[rg[0]] != 180:
            continue
        h, l = m.Hh[rg].max(), m.L[rg].min()
        hit = stop_entry_oco(m, _rng(m, s, e, 180 + mins, 480), h + m.tick, l - m.tick)
        if not hit:
            continue
        i, side, ref = hit
        sp = l - m.tick if side == 1 else h + m.tick
        t = make_trade(m, i, ref, side, sp, ref + side * R * abs(ref - sp), 690, e, True)
        if t:
            out.append(t)
    return out


def s_dual(m, K=0.5, n=4):
    D = m.D
    HH = D["h"].rolling(n, min_periods=n).max().shift(1)
    LL = D["l"].rolling(n, min_periods=n).min().shift(1)
    HC = D["c"].rolling(n, min_periods=n).max().shift(1)
    LC = D["c"].rolling(n, min_periods=n).min().shift(1)
    RG = np.maximum(HH - LC, HC - LL)
    out = []
    for k, (d, s, e) in enumerate(m.days):
        io = int(D["i_open"].iat[k])
        if io < 0 or np.isnan(RG.iat[k]) or RG.iat[k] <= 0:
            continue
        o = m.O[io]
        up, dn = o + K * RG.iat[k], o - K * RG.iat[k]
        win = _rng(m, s, e, 570, 900)
        hit = stop_entry_oco(m, win, up, dn)
        if not hit:
            continue
        i, side, ref = hit
        sp = dn if side == 1 else up
        t = make_trade(m, i, ref, side, sp, np.nan, 955, e, True)
        if not t:
            continue
        out.append(t)
        if t["reason"] == "STOP" and m.MOD[t["jx"]] < 900:     # stop-and-reverse once
            j = t["jx"]
            ref2 = t["exit"] + side * H.SLIP_TICKS * m.tick    # the stop price (before slip) = reverse entry
            sp2 = up if side == 1 else dn                      # the first trigger
            t2 = make_trade(m, j, ref2, -side, sp2, np.nan, 955, e, True)
            if t2:
                out.append(t2)
    return out


STRATS = {
    "ZBA5": ("5-minute ORB, first-candle direction", "Zarattini & Aziz, SSRN 4416622 (2023)", "new",
             lambda m, p: s_zba5(m, R=p), 10.0, (5.0, 15.0), "target R"),
    "FIVE": ("First 5-minute candle break", "common prop-desk teaching", "re-test on new data",
             lambda m, p: s_five(m, R=p), 2.0, (1.5, 3.0), "target R"),
    "CRAB": ("Crabel stretch ORB", "T. Crabel (1990)", "re-test on new data",
             lambda m, p: s_crabel(m, lb=p), 10, (5, 20), "stretch lookback"),
    "NR7": ("Crabel NR7 ORB", "T. Crabel (1990)", "re-test on new data",
            lambda m, p: s_crabel(m, lb=p, cond="nr7"), 10, (5, 20), "stretch lookback"),
    "IDNR4": ("Crabel ID/NR4 ORB", "T. Crabel (1990)", "re-test on new data",
              lambda m, p: s_crabel(m, lb=p, cond="idnr4"), 10, (5, 20), "stretch lookback"),
    "ACDA": ("Fisher ACD A trade", "M. Fisher, The Logical Trader (2002)", "new",
             lambda m, p: s_acd(m, a_frac=p, kind="A"), 0.10, (0.075, 0.125), "A x ADR30"),
    "ACDC": ("Fisher ACD C trade (failed A)", "M. Fisher, The Logical Trader (2002)", "new",
             lambda m, p: s_acd(m, a_frac=p, kind="C"), 0.10, (0.075, 0.125), "A x ADR30"),
    "ASIA": ("Asia range -> London breakout", "FX London breakout (e.g. K. Lien)", "new",
             lambda m, p: s_asia(m, tm=p), 1.0, (0.5, 1.5), "target x box"),
    "LOR": ("London open range breakout", "prop-desk ORB at the London open", "new",
            lambda m, p: s_lor(m, mins=p), 30, (15, 60), "range minutes"),
    "DUAL": ("Dual Thrust (day version)", "M. Chalek, Dual Thrust", "new",
             lambda m, p: s_dual(m, K=p), 0.5, (0.4, 0.6), "K"),
}


# ============================================================================================ evaluation
def frame(trs, m):
    tr = pd.DataFrame(trs)
    if len(tr):
        tr["et"] = pd.to_datetime(tr["entry_t"], unit="s", utc=True).dt.tz_convert(H.ET)
        tr["day"] = (tr["et"] + pd.Timedelta(hours=6)).dt.tz_localize(None).dt.normalize()
        tr = tr.sort_values("entry_t").reset_index(drop=True)
    return tr


def periods(tr, sym):
    st = H.stats(tr, sym=sym)
    out = []
    if st.empty:
        return out, st
    for name, _, _ in H.PERIODS:
        r = st.loc[name]
        out.append({"name": name, "trades": int(r["trades"]), "per_week": float(r["tr_wk"]), "pf": float(r["PF"]),
                    "net": float(r["net$"]), "usd_month": float(r["$/mo"]), "max_dd": float(r["maxDD$"]),
                    "win_pct": float(r["win%"]) if not pd.isna(r["win%"]) else None})
    return out, st


def placebo(m, tr, n=200, mode="side", seed=7):
    """Trade-level null on the same engine: 'side' = same entry bar / price / distances, random side;
    'time' = same side / distances / qty, entry at the same minute on a random other day +-20 calendar days."""
    rng = np.random.default_rng(seed)
    act = float(tr["usd"].sum())
    recs = tr[["i", "side", "ref", "stop", "target", "exit_mod", "stop_entry", "qty"]].to_dict("records")
    for r in recs:
        r["sd"] = abs(r["ref"] - r["stop"])
        r["td"] = abs(r["target"] - r["ref"]) if not np.isnan(r["target"]) else np.nan
    starts = np.array([s for _, s, _ in m.days])
    ends = np.array([e for _, _, e in m.days])
    day_of = np.searchsorted(starts, np.arange(len(m.T)), side="right") - 1
    null = []
    for _ in range(n):
        tot = 0.0
        for r in recs:
            i, d = int(r["i"]), int(r["side"])
            ref = r["ref"]
            if mode == "side":
                d = int(rng.choice([-1, 1]))
            else:
                ok = False
                for _try in range(12):
                    k = int(rng.integers(1, 21)) * int(rng.choice([-1, 1]))
                    want = m.T[i] + k * 86400
                    j = int(np.clip(np.searchsorted(m.T, want), 0, len(m.T) - 2))
                    if abs(m.T[j] - want) <= 600:
                        i, ok = j, True
                        break
                if not ok:
                    continue
                ref = m.O[i]
            sp = ref - d * r["sd"]
            tp = ref + d * r["td"] if not np.isnan(r["td"]) else np.nan
            e = ends[day_of[i]]
            j_end = end_index(m, i, e, r["exit_mod"])
            jx, px, why = walk(m, i, ref, d, sp, tp, j_end, r["stop_entry"])
            t = finish(m, i, ref, d, sp, tp, jx, px, why, r["exit_mod"], r["stop_entry"], qty=r["qty"])
            tot += t["usd"]
        null.append(tot)
    null = np.array(null)
    return round(float((1 + (null >= act).sum()) / (n + 1)), 4)


def eval_odds(tr, target, mll, horizon=40, start="2021-10-18", end=H.END):
    """MFFU Builder eval from every trading day: EOD trailing max loss (floor = EOD peak - mll, capped at start + 100),
    open loss approximated by each trade's full stop. Pass = equity >= target within `horizon` sessions."""
    days = pd.Index(sorted(set(H.load_bars("NQ", "5m")["day"])))
    days = days[(days >= pd.Timestamp(start)) & (days <= pd.Timestamp(end))]
    by = {d: g for d, g in tr.groupby("day")} if len(tr) else {}
    res = []
    for k0 in range(len(days)):
        if k0 + horizon > len(days):
            break
        eq, peak, outcome = 0.0, 0.0, None
        for k in range(k0, k0 + horizon):
            g = by.get(days[k])
            floor = min(peak - mll, 100.0)
            if g is not None:
                for _, t in g.iterrows():
                    worst = eq - t["qty"] * (t["risk_pts"] * PV_CUR + 1.9)     # open loss = the trade's full stop
                    if worst <= floor:
                        outcome = ("fail", k - k0 + 1)
                        break
                    eq += t["usd"]
                    if eq <= floor:
                        outcome = ("fail", k - k0 + 1)
                        break
                    if eq >= target:
                        outcome = ("pass", k - k0 + 1)
                        break
            if outcome:
                break
            peak = max(peak, eq)
        res.append(outcome)
    n = len(res)
    passes = [x[1] for x in res if x and x[0] == "pass"]
    return {"p": round(100 * len(passes) / n, 1) if n else None,
            "days": float(np.median(passes)) if passes else None, "starts": n}


PV_CUR = 2.0


def month_share(tr):
    """best month / total net as a 0-1 fraction (capped at 1.0; 1.0 also when total net <= 0)."""
    if len(tr) == 0 or tr["usd"].sum() <= 0:
        return 1.0
    mo = tr.groupby(tr["day"].dt.to_period("M"))["usd"].sum()
    return round(min(1.0, float(mo.max() / tr["usd"].sum())), 3)


def run(tf="5m", quick=False, only=None, n_placebo=200):
    global PV_CUR
    mk = {}
    for s in ("NQ", "ES"):
        try:
            mk[s] = Mkt(s, tf)
        except FileNotFoundError:
            print(f"no {s} {tf} data: skipped")
    if "ES" not in mk:
        mk["ES"] = Mkt("ES", "5m")
    results = []
    for sid, (name, src, status, fn, main, nb, pname) in STRATS.items():
        if only and sid not in only:
            continue
        m = mk["NQ"]
        PV_CUR = m.pv
        tr = frame(fn(m, main), m)
        per, st = periods(tr, "NQ")
        nbs = []
        for p in nb:
            trn = frame(fn(m, p), m)
            pn, _ = periods(trn, "NQ")
            nbs.append({"param": p, "params": {pname: p}, "net_2021_25": pn[0]["net"] if pn else 0.0, "periods": pn})
        es_m = mk["ES"]
        tre = frame(fn(es_m, main), es_m)
        pe, _ = periods(tre, "ES")
        es_ref = pe[0] if pe else {}
        rec = {"id": sid, "name": name, "source": src, "family": "orb", "role": "standalone", "status": status, "data": f"NQ/ES {tf} TradingView",
               "params": {pname: main}, "neighbours": nbs, "variants": 3, "periods": per,
               "es": {"net_2021_25": pe[0]["net"] if pe else 0.0, "periods": pe,
                      "span_2021_25": "ES 5m exists from 2025-04-14 only"},
               "month_share_max": month_share(tr)}
        if not quick and len(tr):
            rec["placebo_p_side"] = placebo(m, tr, n_placebo, "side")
            rec["placebo_p_time"] = placebo(m, tr, n_placebo, "time")
            dly = H.daily(tr, sym="NQ")
            rec["dsr_detail"] = H.deflated_sharpe(dly, N_VARIANTS)
            rec["dsr"] = rec["dsr_detail"].get("dsr")
            e50 = eval_odds(tr, 3000, 2000)
            e25 = eval_odds(tr, 1500, 1000)
            e50_26 = eval_odds(tr, 3000, 2000, start="2026-01-01")
            e25_26 = eval_odds(tr, 1500, 1000, start="2026-01-01")
            rec["eval"] = {"p50k": e50["p"], "days50k": e50["days"], "p25k": e25["p"], "days25k": e25["days"],
                           "p50k_2026": e50_26["p"], "p25k_2026": e25_26["p"], "horizon_sessions": 40,
                           "cost_50k": 91.80, "cost_25k": 63.0}
            rec["corr_live"] = H.corr_with_current(dly)
        rec.update(gauntlet(rec))
        results.append(rec)
        print(f"{sid:6s} {rec['verdict']:8s} " + " | ".join(
            f"{p['name'][:7]} n{p['trades']} PF{p['pf']} ${p['net']:.0f}" for p in per) + f"  ES {es_ref.get('net')}  {rec['why'][:90]}",
              flush=True)
    return results


def gauntlet(r):
    why = []
    per = r["periods"]
    if len(per) < 4 or any(p["trades"] == 0 for p in per):
        why.append("a period has no trades")
    for p in per:
        if not (p["net"] > 0 and (p["pf"] or 0) >= H.SURVIVE_PF):
            why.append(f"{p['name']} PF {p['pf']} net ${p['net']:.0f}")
    if "placebo_p_side" in r:
        if r["placebo_p_side"] >= 0.05 or r["placebo_p_time"] >= 0.05:
            why.append(f"placebo p {r['placebo_p_side']}/{r['placebo_p_time']}")
        if (r.get("dsr") or 0) < 0.95:
            why.append(f"DSR {r.get('dsr')}")
    es = r["es"]["periods"]
    if not es or es[0]["net"] <= 0:
        why.append(f"ES 2025 net ${es[0]['net']:.0f}" if es else "ES no trades")
    for nb in r["neighbours"]:
        if not nb["periods"] or nb["periods"][0]["net"] <= 0:
            why.append(f"neighbour {nb['param']} 2021-25 net ${nb['periods'][0]['net'] if nb['periods'] else 0:.0f}")
    if r["month_share_max"] > 0.40:
        why.append(f"month share {r.get('month_share_max')}")
    pw = per[0]["per_week"] if per else 0
    if not (2 <= pw <= 4):
        why.append(f"{pw}/wk")
    return {"verdict": "FAIL" if why else "SURVIVOR", "why": "; ".join(why) if why else "passes every gauntlet line"}


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--tf", default="5m")
    ap.add_argument("--quick", action="store_true")
    ap.add_argument("--only", nargs="*")
    ap.add_argument("--placebo", type=int, default=200)
    a = ap.parse_args(argv)
    res = run(a.tf, a.quick, a.only, a.placebo)
    if not a.quick and not a.only:
        out = os.path.join(HERE, "results.json" if a.tf == "5m" else f"results_{a.tf}.json")
        json.dump(res, open(out, "w"), indent=1, default=lambda x: None if isinstance(x, float) and np.isnan(x) else str(x))
        print("wrote", out)


if __name__ == "__main__":
    main()
