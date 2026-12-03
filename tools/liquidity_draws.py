"""Liquidity draws: which pools get taken by 16:00 ET, and the odds for today's untaken ones (research product, paper only).

Owner ask (2026-12-03): "learning the market, how it moves, draws on liquidity". The study is
research/liquidity-draws-2026-12-03/ (study.py builds model.json from NQ 5m futures bars, Jan-Jun 2026 pick, Jul-Oct check,
2021-25 check). This tool reads the latest bars (data/NQ_5m.csv, TradingView NQ1! / NinjaTrader futures bars, never Yahoo)
and writes tools/web_public/nq/liquidity_draws.json:

  {v:1, t, day, asof_et, checkpoint, levels:[{k, label, px, side, taken, taken_t, p_next, n}], note}

Levels (all from futures bars, all known before they are used, no look-ahead):
  pdh/pdl   prior trading day (18:00-17:00 ET) high / low         known 18:00
  pwh/pwl   prior week high / low                                   known 18:00
  settle    prior day 16:00 ET close (the 15:55 bar's close)        known 18:00
  asiah/asial  20:00-00:00 ET high / low                            known 00:00
  lonh/lonl    02:00-05:00 ET high / low                            known 05:00
  onh/onl      18:00-09:30 ET (overnight / Globex) high / low       known 09:30
  eqh/eql   nearest untaken equal highs / lows (two 5m swing points within 0.1 x 5m ATR(14) or 1 pt, 3+ bars apart,
            untouched in between and since), from the last 24 h of bars; known when the 2nd swing is confirmed
"Taken" = traded through by a tick (high >= level + 0.25 above, low <= level - 0.25 below); the settle only needs a touch.
p_next = calibrated probability the level is taken by 16:00 ET, from the study's distance x time-of-day table
(distance in ADR = average 18:00-17:00 range of the last 14 days). Between two checkpoints the odds are interpolated in time
(after 15:00 toward 0 at 16:00): reading the last checkpoint's row as-is over-states the odds (red team 2026-12-03: at 10:00
33.8% said vs 29.6% happened, at 15:50 5.1% vs 2.1%; interpolated 30.2% / 0.9%, Brier better at every off-checkpoint time).
null when the level is taken, when it is after 16:00, before 02:00, when a table cell used has fewer than 30 cases, or when
the newest bar is more than STALE_S old during the session (odds paused: a stalled feed must not show old odds as live).
'bar_t' = epoch end of the newest bar, 'stale' = that pause.
Factors that held out of sample in the study (model.json 'adjust', logit shifts) are applied on top of the table.

  python tools/liquidity_draws.py                 # latest bars -> tools/web_public/nq/liquidity_draws.json
  python tools/liquidity_draws.py --print         # also print the table
"""
from __future__ import annotations

import argparse
import json
import math
import os
import sys
import time

import numpy as np
import pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BARS = os.path.join(ROOT, "data", "NQ_5m.csv")
VIX = os.path.join(ROOT, "data", "VIX_1d.csv")
MODEL = os.path.join(ROOT, "research", "liquidity-draws-2026-12-03", "model.json")
OUT = os.path.join(ROOT, "tools", "web_public", "nq", "liquidity_draws.json")
NY = "America/New_York"
TICK = 0.25
END_E = 1320            # 16:00 ET in minutes since 18:00
# checkpoints: label -> minutes since 18:00 ET
CHECKPOINTS = {"02:00": 480, "03:30": 570, "05:00": 660, "09:30": 930, "10:30": 990, "12:00": 1080, "13:30": 1170, "15:00": 1260}
STALE_S = 1800          # newest bar older than this (seconds) during the session -> odds paused
DIST_BINS = [0.0, 0.05, 0.1, 0.15, 0.2, 0.3, 0.4, 0.5, 0.75, 1.0, 1.5, 99.0]
LABELS = {
    "pdh": "Prior day high", "pdl": "Prior day low", "pwh": "Prior week high", "pwl": "Prior week low",
    "settle": "Prior settle (16:00)", "asiah": "Asia high", "asial": "Asia low", "lonh": "London high",
    "lonl": "London low", "onh": "Overnight high", "onl": "Overnight low", "eqh": "Equal highs", "eql": "Equal lows",
}
HIGH_KINDS = {"pdh", "pwh", "asiah", "lonh", "onh", "eqh"}
LOW_KINDS = {"pdl", "pwl", "asial", "lonl", "onl", "eql"}


# ---------------------------------------------------------------------------------------------------- bars
def load_bars(path=BARS):
    df = pd.read_csv(path)
    df = df[["time", "open", "high", "low", "close"]].dropna()
    df = df.drop_duplicates("time").sort_values("time").reset_index(drop=True)
    et = pd.to_datetime(df["time"], unit="s", utc=True).dt.tz_convert(NY)
    mod = (et.dt.hour * 60 + et.dt.minute).to_numpy()
    df["e"] = (mod - 1080) % 1440                                  # minutes since 18:00 ET
    df["td"] = (et + pd.Timedelta(hours=6)).dt.strftime("%Y-%m-%d")  # trading day (18:00 -> next calendar day)
    return df


def split_days(df):
    """[(td, dict of numpy arrays)] in order."""
    out = []
    for td, g in df.groupby("td", sort=True):
        out.append((td, {"t": g["time"].to_numpy(np.int64), "e": g["e"].to_numpy(np.int64),
                         "h": g["high"].to_numpy(float), "l": g["low"].to_numpy(float),
                         "c": g["close"].to_numpy(float), "o": g["open"].to_numpy(float)}))
    return out


def load_vix(path=VIX):
    try:
        v = pd.read_csv(path)
        return dict(zip(v["date"].astype(str), v["close"].astype(float)))
    except Exception:
        return {}


def vix_band(x):
    if x is None or not np.isfinite(x):
        return "na"
    return "<15" if x < 15 else "15-20" if x < 20 else "20-25" if x < 25 else "25+"


def prior_vix(vix, td):
    ks = [k for k in vix if k < td]
    return vix[max(ks)] if ks else None


# ---------------------------------------------------------------------------------------------------- levels
def _fractals(h, l, upto):
    """Swing highs / lows (5-bar fractal) confirmed before index `upto` (bar i needs i+2 < upto)."""
    hi, lo = [], []
    for i in range(2, upto - 2):
        w = slice(i - 2, i + 3)
        if h[i] == h[w].max():
            hi.append(i)
        if l[i] == l[w].min():
            lo.append(i)
    return hi, lo


def _equal_pool(px, idx, upto, side, tol, ext):
    """Nearest untaken equal-high (side=+1) / equal-low (-1) pool among swing points idx in arrays px/ext (ext = highs
    for highs, lows for lows) using only bars < upto. Returns (level, known_index) or None."""
    best = None
    n = len(idx)
    for a in range(n):
        i = idx[a]
        for b in range(a + 1, n):
            j = idx[b]
            if j - i < 3 or abs(px[i] - px[j]) > tol:
                continue
            lev = max(px[i], px[j]) if side > 0 else min(px[i], px[j])
            mid = ext[i + 1:j]
            if side > 0 and len(mid) and mid.max() > lev:
                continue
            if side < 0 and len(mid) and mid.min() < lev:
                continue
            after = ext[j + 1:upto]
            if side > 0 and len(after) and after.max() >= lev + TICK:
                continue
            if side < 0 and len(after) and after.min() <= lev - TICK:
                continue
            known = j + 2
            if best is None or (side > 0 and lev < best[0]) or (side < 0 and lev > best[0]):
                best = (lev, known)
    return best


def day_context(days, i):
    """Levels known at 18:00 for day i + the ADR. None if there is not enough history."""
    if i < 15:
        return None
    td, D = days[i]
    _, P = days[i - 1]
    if len(P["h"]) < 100:
        return None
    adr = float(np.mean([days[j][1]["h"].max() - days[j][1]["l"].min() for j in range(i - 14, i)]))
    ps = P["e"] < END_E
    settle = float(P["c"][ps][-1]) if ps.any() else None
    # prior ISO week
    wk = pd.Timestamp(td).isocalendar()[:2]
    prev = [j for j in range(max(0, i - 10), i) if pd.Timestamp(days[j][0]).isocalendar()[:2] != wk]
    pw = None
    if prev:
        lastwk = pd.Timestamp(days[prev[-1]][0]).isocalendar()[:2]
        js = [j for j in prev if pd.Timestamp(days[j][0]).isocalendar()[:2] == lastwk]
        pw = (max(days[j][1]["h"].max() for j in js), min(days[j][1]["l"].min() for j in js))
    # week-to-date before today (a prior-week high/low already run earlier this week is no longer a pool)
    cur = [j for j in range(max(0, i - 6), i) if pd.Timestamp(days[j][0]).isocalendar()[:2] == wk]
    wtd = (max(days[j][1]["h"].max() for j in cur), min(days[j][1]["l"].min() for j in cur)) if cur else None
    ctx = {"adr": adr, "wtd": wtd, "levels": [("pdh", float(P["h"].max()), 0), ("pdl", float(P["l"].min()), 0)]}
    if settle is not None:
        ctx["levels"].append(("settle", settle, 0))
    if pw:
        ctx["levels"] += [("pwh", float(pw[0]), 0), ("pwl", float(pw[1]), 0)]
    return ctx


def session_levels(D):
    """Session boxes of day D: (kind, px, known_e) for each box whose last bar exists."""
    e, h, l = D["e"], D["h"], D["l"]
    out = []
    for kh, kl, a, b in (("asiah", "asial", 120, 360), ("lonh", "lonl", 480, 660), ("onh", "onl", 0, 930)):
        m = (e >= a) & (e < b)
        if m.sum() >= (b - a) // 5 * 0.8:
            out += [(kh, float(h[m].max()), b), (kl, float(l[m].min()), b)]
    return out


def levels_at(days, i, ctx, cp_e):
    """All levels of day i known at checkpoint cp_e, each with its state at the checkpoint.
    Returns (list of dicts, close at the checkpoint, index of the checkpoint bar) or None."""
    td, D = days[i]
    e, h, l, c = D["e"], D["h"], D["l"], D["c"]
    cpi = int(np.searchsorted(e, cp_e))          # first bar at/after the checkpoint (bars < cpi are known)
    if cpi < 12:
        return None
    px = float(c[cpi - 1])
    lv = [x for x in ctx["levels"]] + [x for x in session_levels(D) if x[2] <= cp_e]
    # equal highs / lows from the last 24 h (prior day tail + today up to the checkpoint)
    _, P = days[i - 1]
    H = np.concatenate([P["h"], h[:cpi]])
    L = np.concatenate([P["l"], l[:cpi]])
    C = np.concatenate([P["c"], c[:cpi]])
    off = len(P["h"])
    n0 = max(0, len(H) - 288)
    H, L, C = H[n0:], L[n0:], C[n0:]
    tr = np.maximum(H[1:], C[:-1]) - np.minimum(L[1:], C[:-1])
    atr5 = float(tr[-14:].mean()) if len(tr) >= 14 else float((H - L).mean())
    tol = max(0.1 * atr5, 1.0)
    fh, fl = _fractals(H, L, len(H))
    for side, kind, arr, idx in ((1, "eqh", H, fh), (-1, "eql", L, fl)):
        r = _equal_pool(arr, idx, len(H), side, tol, arr)
        if r:
            lev, known = r
            known_today = known + n0 - off              # index into today's bars (negative = known since yesterday)
            known_e = -1 if known_today <= 0 else int(e[min(known_today, cpi - 1)])
            lv.append((kind, float(lev), known_e))
    out = []
    for kind, lev, known_e in lv:
        tick = 0.0 if kind == "settle" else TICK
        # a high-side pool exactly at price is still ABOVE (not run: "taken" needs a tick through), a low-side one still BELOW
        side = "above" if (lev > px or (lev == px and kind in HIGH_KINDS)) else "below"
        k0 = int(np.searchsorted(e, max(known_e, 0))) if known_e > 0 else 0
        if kind in ("eqh", "eql"):
            k0 = cpi                                    # built untaken up to the checkpoint by construction
        seg_h, seg_l = h[k0:cpi], l[k0:cpi]
        if side == "above":
            hit = np.nonzero(seg_h >= lev + tick)[0]
        else:
            hit = np.nonzero(seg_l <= lev - tick)[0]
        taken_i = (k0 + int(hit[0])) if len(hit) else None
        if taken_i is None:
            wtd = ctx.get("wtd")
            if kind == "pwh" and wtd and wtd[0] >= lev + TICK:
                taken_i = -1                            # run earlier this week
            elif kind == "pwl" and wtd and wtd[1] <= lev - TICK:
                taken_i = -1
            elif (kind in HIGH_KINDS and side == "below") or (kind in LOW_KINDS and side == "above"):
                taken_i = -1                            # opened beyond it (gap): already run
        out.append({"k": kind, "px": lev, "side": side, "known_e": known_e, "taken_i": taken_i,
                    "dist": abs(lev - px), "dist_adr": abs(lev - px) / ctx["adr"]})
    return out, px, cpi


def outcome(D, lv, cpi, upto=END_E):
    """First bar index in [cpi, 16:00) that takes the level, or None."""
    e, h, l = D["e"], D["h"], D["l"]
    end = int(np.searchsorted(e, upto))
    tick = 0.0 if lv["k"] == "settle" else TICK
    if lv["side"] == "above":
        hit = np.nonzero(h[cpi:end] >= lv["px"] + tick)[0]
    else:
        hit = np.nonzero(l[cpi:end] <= lv["px"] - tick)[0]
    return (cpi + int(hit[0])) if len(hit) else None


def first_side(D, lvls, cpi):
    """Which liquidity family was taken first today before the checkpoint: 'high', 'low' or None."""
    best = None
    for x in lvls:
        if x["taken_i"] is None or x["taken_i"] < 0 or x["k"] == "settle":
            continue
        fam = "high" if x["k"] in HIGH_KINDS else "low"
        if best is None or x["taken_i"] < best[0]:
            best = (x["taken_i"], fam)
    return best[1] if best else None


def dist_bin(d):
    return int(np.clip(np.searchsorted(DIST_BINS, d, side="right") - 1, 0, len(DIST_BINS) - 2))


# ---------------------------------------------------------------------------------------------------- live product
def latest_checkpoint(e_now):
    best = None
    for lab, ce in CHECKPOINTS.items():
        if ce <= e_now:
            best = lab
    return best


def table_p(model, e_now, dist_adr):
    """Table odds at time e_now (minutes since 18:00 ET) for a pool dist_adr away: linear in time between the checkpoint at or
    before e_now and the next one (after the last checkpoint: toward 0 at 16:00). Returns (p, n) with n = the smaller cell
    count used, or (None, n) when a cell is missing or has fewer than 30 cases, (None, None) before the first checkpoint."""
    tab = (model or {}).get("table") or {}
    cps = sorted(CHECKPOINTS.items(), key=lambda kv: kv[1])
    prev = [c for c in cps if c[1] <= e_now]
    if not prev or e_now >= END_E:
        return None, None
    b = dist_bin(dist_adr)

    def cell(lab):
        row = tab.get(lab)
        if not isinstance(row, list) or b >= len(row) or not isinstance(row[b], dict):
            return None, 0
        try:
            return float(row[b]["p"]), int(row[b]["n"])
        except (KeyError, TypeError, ValueError):
            return None, 0
    c0 = prev[-1]
    p0, n0 = cell(c0[0])
    nxt = [c for c in cps if c[1] > e_now]
    if nxt:
        p1, n1 = cell(nxt[0][0])
        e1 = nxt[0][1]
    else:
        p1, n1, e1 = 0.0, n0, END_E
    n = min(n0, n1)
    if p0 is None or p1 is None or n < 30 or not (0 < p0 < 1) or not (0 <= p1 < 1):
        return None, n
    w = (e_now - c0[1]) / float(e1 - c0[1])
    return p0 + (p1 - p0) * w, n


def adjust(p, kind, vb, model, adr=None):
    """Apply the study's out-of-sample factors (logit shifts) to a table probability."""
    p = min(max(float(p), 1e-4), 1 - 1e-4)          # interpolation toward 0 at 16:00 can reach 0: keep the logit finite
    z = math.log(p / (1 - p))
    adj = (model or {}).get("adjust", {})
    z += adj.get("k=" + kind, 0.0) + adj.get("vix=" + vb, 0.0)
    med = (model or {}).get("adr_median")
    if med and adr is not None:
        z += adj.get("adr_regime=" + ("adr_high" if adr >= med else "adr_low"), 0.0)
    return round(1 / (1 + math.exp(-z)), 3)


def build(df=None, model=None, now_t=None):
    df = load_bars() if df is None else df
    now = int(now_t if now_t is not None else time.time())
    if model is None:
        try:
            with open(MODEL, encoding="utf-8") as f:
                model = json.load(f)
        except Exception:
            model = None
    days = split_days(df)
    if not days:
        return {"v": 1, "t": now, "day": None, "levels": [], "asof_et": None, "bar_t": None, "checkpoint": None,
                "stale": True, "note": "No bars: the NQ 5m bars file is empty."}
    i = len(days) - 1
    td, D = days[i]
    ctx = day_context(days, i)
    last_e = int(D["e"][-1]) + 5
    bar_t = int(D["t"][-1]) + 300                                   # end of the newest bar
    out = {"v": 1, "t": now, "day": td, "levels": [],
           "asof_et": pd.Timestamp(bar_t, unit="s", tz="UTC").tz_convert(NY).strftime("%Y-%m-%d %H:%M"),
           "bar_t": bar_t, "checkpoint": None, "stale": False, "note": ""}
    if ctx is None:
        out["note"] = "Not enough history in the bars to build levels."
        return out
    r = levels_at(days, i, ctx, min(last_e, END_E) if last_e > 0 else 5)
    if r is None:
        out["note"] = "Session just opened: levels appear after the first hour of bars."
        return out
    lvls, px, cpi = r
    vb = vix_band(prior_vix(load_vix(), td))
    # taken after the checkpoint so far today (up to the last bar)
    cp = latest_checkpoint(min(last_e, END_E - 1)) if last_e < END_E else None
    stale = last_e < END_E and now - bar_t > STALE_S                # session not over but the feed stopped: pause the odds
    out["stale"] = bool(stale)
    for x in lvls:
        taken = x["taken_i"] is not None
        taken_t = int(D["t"][x["taken_i"]]) if taken and x["taken_i"] >= 0 else None
        p, n = None, None
        if not taken and cp and model and not stale:
            q, n = table_p(model, last_e, x["dist_adr"])
            if q is not None:
                p = adjust(q, x["k"], vb, model, ctx["adr"])
        out["levels"].append({"k": x["k"], "label": LABELS.get(x["k"], x["k"]), "px": round(x["px"], 2),
                              "side": x["side"], "taken": taken, "taken_t": taken_t, "p_next": p, "n": n,
                              "dist_pts": round(x["dist"], 2), "dist_adr": round(x["dist_adr"], 3)})
    out["levels"].sort(key=lambda z: (z["taken"], z["dist_pts"]))
    out["price"] = round(px, 2)
    out["adr"] = round(ctx["adr"], 2)
    out["checkpoint"] = cp
    if model:
        out["note"] = model.get("note", "")
    if last_e >= END_E:
        out["note"] = ("Session closed (after 16:00 ET): odds return at 02:00 ET tomorrow. " + out["note"]).strip()
    elif stale:
        out["note"] = (f"Bars are {(now - bar_t) // 60} min old: odds paused until the feed is fresh. " + out["note"]).strip()
    elif cp is None:
        out["note"] = ("Before 02:00 ET: odds start at 02:00 ET. " + out["note"]).strip()
    return out


def write(out, path=OUT):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(out, f, separators=(",", ":"))
    os.replace(tmp, path)


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--bars", default=BARS)
    ap.add_argument("--out", default=OUT)
    ap.add_argument("--print", action="store_true")
    a = ap.parse_args(argv)
    try:
        df = load_bars(a.bars)
    except Exception as ex:                                         # missing / garbled bars file: say so, keep the job alive
        out = {"v": 1, "t": int(time.time()), "day": None, "levels": [], "asof_et": None, "bar_t": None, "checkpoint": None,
               "stale": True, "note": "Bars file missing or unreadable (" + type(ex).__name__ + ")."}
        write(out, a.out)
        print(out["note"], file=sys.stderr)
        return 1
    out = build(df)
    write(out, a.out)
    if a.print:
        print(f"{out['day']}  as of {out['asof_et']} ET  price {out.get('price')}  checkpoint {out['checkpoint']}")
        for x in out["levels"]:
            p = "-" if x["p_next"] is None else f"{x['p_next']:.0%}"
            print(f"  {x['label']:<22} {x['px']:>10.2f} {x['side']:<6} {'TAKEN' if x['taken'] else '':<6} p={p}")
        print(out["note"])
    return 0


if __name__ == "__main__":
    sys.exit(main())
