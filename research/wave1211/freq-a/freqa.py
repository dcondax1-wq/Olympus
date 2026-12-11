"""freq-a: all-hours strategies (sweeps of 1h/15m swings, session-open drives, N-bar range breaks, Globex-VWAP band
reversion) on NQ 5m 2021-10..2026-12-03. Paper research only. Rules: research/wave1211/freq-a/DESIGN.md (pre-registered).

    python -X utf8 research/wave1211/freq-a/freqa.py            # all 12 variants + pick + checks -> results.json
"""
from __future__ import annotations

import json
import os
import sys

import numpy as np
import pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
HERE = os.path.dirname(os.path.abspath(__file__))
ET = "America/New_York"
TICK, PV, COMM = 0.25, 2.0, 1.90
MAX_HOLD = 48                      # 4 h of 5m bars
PERIODS = {"H1_2026": ("2026-01-01", "2026-06-30"), "H2_2026": ("2026-07-01", "2026-12-03"),
           "Y2021_25": ("2021-10-18", "2025-12-31")}


# ------------------------------------------------------------------------------------------------ data
def load():
    df = pd.read_csv(os.path.join(ROOT, "data", "NQ_5m.csv"))
    df = df.drop_duplicates("time").sort_values("time").reset_index(drop=True)
    t = df["time"].to_numpy(np.int64)
    et = pd.to_datetime(t, unit="s", utc=True).tz_convert(ET)
    mod = (et.hour * 60 + et.minute).to_numpy()
    day = (et + pd.Timedelta(hours=6)).tz_localize(None).normalize()
    rolls = np.array(sorted(int(r["switch_t"]) for r in json.load(open(os.path.join(ROOT, "data", "NQ_rolls.json")))["rolls"]))
    B = {"t": t, "o": df["open"].to_numpy(float), "h": df["high"].to_numpy(float), "l": df["low"].to_numpy(float),
         "c": df["close"].to_numpy(float), "v": df["volume"].to_numpy(float), "mod": mod,
         "day": day.values.astype("datetime64[D]").astype(np.int64), "seg": np.searchsorted(rolls, t, side="right")}
    # Wilder ATR14 on 5m
    h, l, c = B["h"], B["l"], B["c"]
    pc = np.r_[c[0], c[:-1]]
    tr = np.maximum(h - l, np.maximum(abs(h - pc), abs(l - pc)))
    atr = np.empty_like(tr)
    atr[0] = tr[0]
    a = 1 / 14
    for i in range(1, len(tr)):
        atr[i] = atr[i - 1] + a * (tr[i] - atr[i - 1])
    B["atr"] = atr
    B["n"] = len(t)
    # last bar index of each trading day that starts before 15:55 (flat bar)
    n = len(t)
    newday = np.r_[True, B["day"][1:] != B["day"][:-1]]
    starts = np.flatnonzero(newday)
    ends = np.r_[starts[1:], n]
    flat_idx = np.empty(n, np.int64)
    for s, e in zip(starts, ends):
        m = B["mod"][s:e]
        ok = np.flatnonzero(~((m >= 955) & (m < 18 * 60)))   # bars starting before 15:55 (or the evening part)
        last = s + (ok[-1] if len(ok) else 0)
        flat_idx[s:e] = last
    B["flat_idx"] = flat_idx
    return B


def entry_ok(mod):
    """entry bar start allowed: 18:05 .. 15:30 (crossing midnight)."""
    return (mod >= 18 * 60 + 5) | (mod < 15 * 60 + 30)


# ------------------------------------------------------------------------------------------------ signals
# A signal = (i, side, stop_price, target_R or None, target_price or None). Signal known at the CLOSE of bar i;
# entry at the open of bar i+1.

def htf_swings(B, minutes):
    """Confirmed fractal (2 each side) swing highs/lows on clock-aligned HTF bars built from 5m bars.
    Returns lists of (live_from_t, price, born_t) for highs and lows; live from the close of the 2nd right-side bar."""
    t = B["t"]
    key = t // (minutes * 60)
    brk = np.r_[True, key[1:] != key[:-1]]
    st = np.flatnonzero(brk)
    en = np.r_[st[1:], len(t)]
    H = np.maximum.reduceat(B["h"], st)
    L = np.minimum.reduceat(B["l"], st)
    close_t = t[en - 1] + 300                # HTF bar is closed when its last 5m bar closes
    highs, lows = [], []
    for k in range(2, len(st) - 2):
        if H[k] > H[k - 1] and H[k] > H[k - 2] and H[k] >= H[k + 1] and H[k] >= H[k + 2]:
            highs.append((close_t[k + 2], H[k], close_t[k]))
        if L[k] < L[k - 1] and L[k] < L[k - 2] and L[k] <= L[k + 1] and L[k] <= L[k + 2]:
            lows.append((close_t[k + 2], L[k], close_t[k]))
    return highs, lows


def sig_sweep(B, minutes, tgt_r):
    highs, lows = htf_swings(B, minutes)
    t, h, l, c = B["t"], B["h"], B["l"], B["c"]
    out = []
    hi_live, lo_live = [], []
    ph = pl = 0
    max_age = 48 * 3600
    for i in range(B["n"]):
        ti = t[i]
        while ph < len(highs) and highs[ph][0] <= ti:
            hi_live.append(highs[ph]); ph += 1
        while pl < len(lows) and lows[pl][0] <= ti:
            lo_live.append(lows[pl]); pl += 1
        hi_live = [x for x in hi_live if ti - x[2] <= max_age]
        lo_live = [x for x in lo_live if ti - x[2] <= max_age]
        s_short = s_long = False
        keep = []
        for x in hi_live:
            if h[i] >= x[1] + TICK:
                if c[i] < x[1]:
                    s_short = True
            else:
                keep.append(x)
        hi_live = keep
        keep = []
        for x in lo_live:
            if l[i] <= x[1] - TICK:
                if c[i] > x[1]:
                    s_long = True
            else:
                keep.append(x)
        lo_live = keep
        if s_short and not s_long:
            out.append((i, -1, h[i] + TICK, tgt_r, np.nan))
        elif s_long and not s_short:
            out.append((i, 1, l[i] - TICK, tgt_r, np.nan))
    return out


def sig_drive(B, fade):
    t, o, h, l, c, mod, atr = B["t"], B["o"], B["h"], B["l"], B["c"], B["mod"], B["atr"]
    opens = {18 * 60, 20 * 60, 3 * 60, 9 * 60 + 30}
    out = []
    for i in np.flatnonzero(np.isin(mod, list(opens))):
        if i < 1 or i + 2 >= B["n"] or t[i + 2] - t[i] != 600:
            continue
        mv = c[i + 2] - o[i]
        if abs(mv) < 1.5 * atr[i - 1]:
            continue
        hi, lo = h[i:i + 3].max(), l[i:i + 3].min()
        d = 1 if mv > 0 else -1
        if fade:
            d = -d
        stop = lo - TICK if d == 1 else hi + TICK
        out.append((i + 2, d, stop, 2.0, np.nan))
    return out


def sig_break(B, N):
    t, h, l, c, atr = B["t"], B["h"], B["l"], B["c"], B["atr"]
    out = []
    nxt = 0
    for i in range(N, B["n"]):
        if i < nxt or t[i] - t[i - N] != N * 300:
            continue
        hi, lo = h[i - N:i].max(), l[i - N:i].min()
        if hi - lo > 2.5 * atr[i - 1]:
            continue
        mid = (hi + lo) / 2
        if c[i] > hi:
            out.append((i, 1, mid - TICK, 2.0, np.nan)); nxt = i + N
        elif c[i] < lo:
            out.append((i, -1, mid + TICK, 2.0, np.nan)); nxt = i + N
    return out


def sig_vwap(B, k, min1r=True):
    t, h, l, c, v, mod, day = B["t"], B["h"], B["l"], B["c"], B["v"], B["mod"], B["day"]
    tp = (h + l + c) / 3
    out = []
    sv = svp = svp2 = 0.0
    state, ext = 0, 0.0
    for i in range(B["n"]):
        if i == 0 or day[i] != day[i - 1]:
            sv = svp = svp2 = 0.0; state = 0; first = t[i]
        vv = max(v[i], 1.0)
        sv += vv; svp += vv * tp[i]; svp2 += vv * tp[i] ** 2
        vw = svp / sv
        sd = np.sqrt(max(svp2 / sv - vw * vw, 0.0))
        up, dn = vw + k * sd, vw - k * sd
        if t[i] - first < 1800 or sd == 0:      # not before 18:30 (30 min after the session's first bar)
            state = 1 if c[i] > up else (-1 if c[i] < dn else 0)
            ext = h[i] if state == 1 else l[i]
            continue
        if state == 1:
            ext = max(ext, h[i])
            if c[i] <= up:
                out.append((i, -1, ext + TICK, (None if not min1r else 1.0), vw))
                state = 0
        elif state == -1:
            ext = min(ext, l[i])
            if c[i] >= dn:
                out.append((i, 1, ext - TICK, (None if not min1r else 1.0), vw))
                state = 0
        if state == 0:
            if c[i] > up:
                state, ext = 1, h[i]
            elif c[i] < dn:
                state, ext = -1, l[i]
    return out


# ------------------------------------------------------------------------------------------------ simulator
def simulate(B, sigs, slip_ticks=1.0, risk_usd=200.0, max_q=20, skip_over=300.0, flip=False, rng=None):
    """One position at a time. Entry = open of bar i+1 (+slip). Stop before target in a bar; gaps fill at the open.
    Exit at the target / stop / 4-h time (open) / 15:55 flat (close of the last bar before 15:55) / roll seam."""
    t, o, h, l, c, seg, mod = B["t"], B["o"], B["h"], B["l"], B["c"], B["seg"], B["mod"]
    n, slip = B["n"], slip_ticks * TICK
    rows, busy = [], -1
    for (i, d, stop, tr_, tp_px) in sigs:
        e = i + 1
        if e >= n - 1 or e <= busy or t[e] - t[i] > 300 * 13 or not entry_ok(mod[e]) or seg[e] != seg[i]:
            continue
        if seg[e + 1] != seg[e]:
            continue
        ref = o[e]
        dist = (ref - stop) * d
        if dist <= 0:
            continue
        if flip:
            d = int(rng.choice([-1, 1]))
            stop = ref - d * dist
        # target
        if tr_ is None:                      # VWAP target only (noMin variant)
            tgt = tp_px
            if flip:
                tgt = ref + d * abs(tp_px - ref)
            elif (tgt - ref) * d <= 0:
                continue
        elif np.isnan(tp_px):
            tgt = ref + d * tr_ * dist
        else:                                # VWAP target but at least tr_ R
            gap = abs(tp_px - ref) if flip else (tp_px - ref) * d
            tgt = ref + d * max(gap, tr_ * dist)
        q = min(max_q, int(risk_usd // (dist * PV)))
        if q < 1:
            if dist * PV > skip_over:
                continue
            q = 1
        fill = ref + d * slip
        j_end = min(e + MAX_HOLD, B["flat_idx"][e] + 1, n)       # bars e .. j_end-1 are walked
        if j_end <= e:
            continue
        sg = seg[e:j_end]
        if (sg != seg[e]).any():
            j_end = e + int(np.argmax(sg != seg[e]))
        hi, lo = h[e:j_end], l[e:j_end]
        st_hit = (lo <= stop) if d == 1 else (hi >= stop)
        tg_hit = (hi >= tgt) if d == 1 else (lo <= tgt)
        ks = int(np.argmax(st_hit)) if st_hit.any() else 10 ** 9
        kt = int(np.argmax(tg_hit)) if tg_hit.any() else 10 ** 9
        if ks <= kt and ks < 10 ** 9:
            j = e + ks
            px = (min(stop, o[j]) if d == 1 else max(stop, o[j])) if j > e else stop
            why = "stop"
        elif kt < 10 ** 9:
            j = e + kt
            px = (max(tgt, o[j]) if d == 1 else min(tgt, o[j])) if j > e else tgt
            why = "target"
        else:
            j = j_end - 1
            if j_end == e + MAX_HOLD and j_end < n and seg[j_end] == seg[e] and j_end <= B["flat_idx"][e]:
                px, j, why = o[j_end], j_end, "time"
            else:
                px, why = c[j], "flat"
        jj = min(j, j_end - 1) + 1
        worst = (lo[:jj - e].min() if d == 1 else hi[:jj - e].max())
        worst = max(worst, stop) if d == 1 else min(worst, stop)
        px -= d * slip
        pts = (px - fill) * d
        mae_pts = (worst - fill) * d - slip
        usd = (pts * PV - COMM) * q
        rows.append((int(t[e]), int(B["day"][e]), d, q, dist, pts / dist, usd, (mae_pts * PV - COMM) * q, why, int(t[j])))
        busy = j
    tr = pd.DataFrame(rows, columns=["t", "day", "side", "q", "risk_pts", "R", "usd", "mae_usd", "exit", "exit_t"])
    tr["date"] = pd.to_datetime(tr["day"], unit="D")
    return tr


# ------------------------------------------------------------------------------------------------ stats
def pf(x):
    g, ls = x[x > 0].sum(), -x[x < 0].sum()
    return float(g / ls) if ls > 0 else float("inf")


def maxdd(x):
    eq = np.cumsum(x)
    return float((np.maximum.accumulate(np.r_[0.0, eq])[1:] - eq).max()) if len(x) else 0.0


def pstats(tr, a, z):
    m = (tr["date"] >= pd.Timestamp(a)) & (tr["date"] <= pd.Timestamp(z))
    x = tr.loc[m, "usd"].to_numpy()
    days = (pd.Timestamp(z) - pd.Timestamp(a)).days + 1
    return {"trades": int(m.sum()), "tr_wk": round(m.sum() / (days / 7), 2),
            "win": round(100 * float((x > 0).mean()), 1) if len(x) else None, "pf": round(pf(x), 2) if len(x) else None,
            "net": round(float(x.sum())), "usd_mo": round(float(x.sum()) / (days / 30.44)), "maxdd": round(maxdd(x)),
            "avgR": round(float(tr.loc[m, "R"].mean()), 3) if m.any() else None}


def by_year(tr):
    return {int(k): round(float(v)) for k, v in tr.groupby(tr["date"].dt.year)["usd"].sum().items()}


# ------------------------------------------------------------------------------------------------ eval
def eval_sim(B, tr, a, z, target, dd, pause, horizon=30):
    """Start an eval on EVERY trading day in [a, z]; play the real trades forward. EOD trailing floor (stops at start+100),
    open losses count (trade's worst point vs the floor), daily soft pause. Returns pass/fail % within 10 / 30 trading
    days and median trading days to pass."""
    days = np.unique(B["day"])
    days = days[(days >= pd.Timestamp(a).value // 86400 // 10 ** 9) & (days <= pd.Timestamp(z).value // 86400 // 10 ** 9)]
    by_day = {k: g for k, g in tr.groupby("day")}
    allday = np.unique(B["day"])
    res = []
    for s in days:
        k0 = int(np.searchsorted(allday, s))
        bal, peak = 0.0, 0.0
        floor = -dd
        out = ("open", None)
        for n_d in range(horizon):
            k = k0 + n_d
            if k >= len(allday):
                break
            g = by_day.get(allday[k])
            dpl = 0.0
            if g is not None:
                for usd, mae in zip(g["usd"].to_numpy(), g["mae_usd"].to_numpy()):
                    if dpl <= -pause:
                        break
                    if bal + min(mae, usd) <= floor:
                        out = ("fail", n_d + 1); break
                    bal += usd; dpl += usd
                    if bal >= target:
                        out = ("pass", n_d + 1); break
            if out[0] != "open":
                break
            peak = max(peak, bal)
            floor = min(max(floor, peak - dd), 100.0)
        res.append(out)
    nn = len(res)
    p10 = sum(1 for r in res if r[0] == "pass" and r[1] <= 10) / nn
    f10 = sum(1 for r in res if r[0] == "fail" and r[1] <= 10) / nn
    p30 = sum(1 for r in res if r[0] == "pass") / nn
    f30 = sum(1 for r in res if r[0] == "fail") / nn
    pd_ = [r[1] for r in res if r[0] == "pass"]
    return {"starts": nn, "pass10": round(100 * p10, 1), "fail10": round(100 * f10, 1), "pass30": round(100 * p30, 1),
            "fail30": round(100 * f30, 1), "median_days_to_pass": float(np.median(pd_)) if pd_ else None}


VARIANTS = {
    "S1h-1.5R": lambda B: sig_sweep(B, 60, 1.5), "S1h-2R": lambda B: sig_sweep(B, 60, 2.0),
    "S1h-3R": lambda B: sig_sweep(B, 60, 3.0), "S15-2R": lambda B: sig_sweep(B, 15, 2.0),
    "S15-3R": lambda B: sig_sweep(B, 15, 3.0), "D-cont": lambda B: sig_drive(B, False),
    "D-fade": lambda B: sig_drive(B, True), "B12": lambda B: sig_break(B, 12), "B24": lambda B: sig_break(B, 24),
    "V2.0": lambda B: sig_vwap(B, 2.0), "V2.5": lambda B: sig_vwap(B, 2.5),
    "V2.0-noMin1R": lambda B: sig_vwap(B, 2.0, min1r=False),
}


def main():
    B = load()
    res, SIGS, TRS = {}, {}, {}
    for name, fn in VARIANTS.items():
        sg = fn(B)
        tr = simulate(B, sg)
        SIGS[name], TRS[name] = sg, tr
        res[name] = {p: pstats(tr, *ab) for p, ab in PERIODS.items()}
        res[name]["by_year"] = by_year(tr)
        h1 = res[name]["H1_2026"]
        print(f"{name:13s} " + " | ".join(f"{p} {r['tr_wk']}/wk PF {r['pf']} ${r['usd_mo']}/mo" for p, r in
                                          ((p, res[name][p]) for p in PERIODS)), flush=True)
    elig = {k: v for k, v in res.items() if v["H1_2026"]["tr_wk"] >= 5 and v["H1_2026"]["pf"] >= 1.10}
    pick = max(elig, key=lambda k: elig[k]["H1_2026"]["usd_mo"]) if elig else None
    out = {"variants": res, "eligible": sorted(elig), "pick": pick}
    print("eligible:", sorted(elig), "pick:", pick, flush=True)
    if pick:
        tr = TRS[pick]
        chk = {}
        h2, y = res[pick]["H2_2026"], res[pick]["Y2021_25"]
        yrs = res[pick]["by_year"]
        chk["1_H2"] = h2["net"] > 0 and h2["pf"] >= 1.15
        chk["2_2021_25"] = y["net"] > 0 and y["pf"] >= 1.15 and sum(1 for yy in (2022, 2023, 2024, 2025) if yrs.get(yy, 0) < 0) <= 1
        # direction placebo on H2 + 2021-25
        rng = np.random.default_rng(11)
        oos = lambda d: ((d >= pd.Timestamp("2021-10-18")) & (d <= pd.Timestamp("2025-12-31"))) | \
                        ((d >= pd.Timestamp("2026-07-01")) & (d <= pd.Timestamp("2026-12-03")))
        act = float(tr.loc[oos(tr["date"]), "usd"].sum())
        null = []
        for _ in range(int(os.environ.get("FREQA_PLACEBO", "1000"))):
            p = simulate(B, SIGS[pick], flip=True, rng=rng)
            null.append(float(p.loc[oos(p["date"]), "usd"].sum()))
        null = np.array(null)
        pv_ = (1 + (null >= act).sum()) / (len(null) + 1)
        out["placebo"] = {"actual_oos": round(act), "null_mean": round(float(null.mean())), "null_p95": round(float(np.percentile(null, 95))),
                          "p": round(float(pv_), 4), "runs": len(null)}
        chk["3_placebo"] = pv_ < 0.05 / 12
        st = simulate(B, SIGS[pick], slip_ticks=2.45)
        out["stress"] = {p: pstats(st, *ab) for p, ab in PERIODS.items()}
        chk["4_stress"] = out["stress"]["H2_2026"]["net"] > 0 and out["stress"]["Y2021_25"]["net"] > 0
        out["checks"] = chk
    # eval tables for every eligible variant + the pick (25K $200 risk / 50K $400 risk)
    out["eval"] = {}
    for name in (sorted(elig) or []) + ([] if pick else []):
        tr25 = TRS[name]
        tr50 = simulate(B, SIGS[name], risk_usd=400, max_q=40, skip_over=600)
        out["eval"][name] = {p: {"25K": eval_sim(B, tr25, *ab, 1500, 1000, 600), "50K": eval_sim(B, tr50, *ab, 3000, 2000, 1000)}
                             for p, ab in PERIODS.items()}
    if pick:
        ev = out["eval"][pick]
        ok5 = all(ev[p][s]["median_days_to_pass"] is not None and ev[p][s]["median_days_to_pass"] <= 10 and
                  ev[p][s]["pass10"] > ev[p][s]["fail10"] for p in ("H2_2026", "Y2021_25") for s in ("25K", "50K"))
        out["checks"]["5_eval"] = ok5
        out["pass"] = all(out["checks"].values())
    json.dump(out, open(os.path.join(HERE, "results.json"), "w"), indent=1, default=str)
    print(json.dumps({k: out.get(k) for k in ("pick", "checks", "pass", "placebo")}, default=str))
    return out


if __name__ == "__main__":
    main()
