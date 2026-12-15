"""Order-flow FILTERS round 2 (night-1215-ofnew 2026-12-15): four order-flow reads, documented by researchers / well-known
practitioners and NOT in the 17-method list of research/ofhunt-2026-12-14/PRO_METHODS.md nor in the earlier LIT / ATLAS filter
packs, each used as a SKIP rule on the LIT / ATLAS backtest entries. PRE-REGISTERED in research/night-1215/ofnew/DESIGN.md before
any outcome was computed. FROZEN: engine/of_new_night.py records this file's sha256 (FROZEN_SHA); a change here resets the PC's
result and must be a new pre-registration.
READ-ONLY + PAPER: pure functions over 5m bars (+ volume at price); never trades, sizes, arms or routes; imports nothing that can trade.

Every feature is computed from bars CLOSED before the entry (bar open t + 300 <= entry_t). d = the trade's direction, E = entry,
X = the sweep extreme = stop + d x 1 tick (the stop sits 1 tick beyond it). KEEP = the trade is taken; else it is skipped.
  VP  flow toxicity (VPIN, Easley / Lopez de Prado / O'Hara 2012 RFS, built on E-mini S&P futures): vpin = sum |buy - sell| /
      sum (buy + sell) over the last 12 closed 5m bars; its rank among the vpin of the bars with the same clock time on the 20
      calendar days before this session. KEEP when rank < 0.80 (not toxic). None when < 8 reference values.
  EX  excess / tail at the sweep extreme (Steidlmayer / Dalton, Mind Over Markets: a thin tail at an extreme = the auction there
      is over; volume building there = acceptance): over the bars from the last one that traded within 2 ticks of X to the last
      closed bar, the share of the volume traded between X and E that traded in the outer 25% of that span (next to X).
      KEEP when share <= EX_MAX (frozen from the feature distribution only, DESIGN.md). None when no such bar in the last 48.
  VA  sweep outside the developing value area (Steidlmayer / Dalton; CBOT Market Profile): the 70% value area of the current
      Globex session's volume at price (from 18:00 ET) up to the last closed bar (POC, then the larger neighbour tick each step).
      KEEP when X is beyond the value area on the swept side (long: X < VAL; short: X > VAH). None when < 6 session bars.
  OR  opening-range order-flow imbalance (Crabel's opening range + Dalton's initiative activity): entries at 10:00-15:59 ET only;
      imbalance = (buy - sell) / (buy + sell) over the 09:30-09:55 bars of that day. KEEP when imbalance x d >= 0 (the opening
      initiative is with the trade). None before 10:00 (those entries are untouched by OR).

Two data sources share the same code: REAL = the PC's / the cloud's per-day order-flow summaries (aggressor buy / sell from the
quote rule, footprint volume at every tick); PROXY = plain OHLCV bars (TradingView NQ1! 5m) with bulk volume classification
(BVC, the classifier Easley et al. built VPIN on: buy share = Phi(dclose / sd), sd over the prior 1,000 bars) and each bar's
volume spread evenly over its range (ticks) - the price-only twin that also runs on 2021-25.

Verdict (frozen, per feature x bot, on entries OUTSIDE SAMPLE; real order flow): weak (W) while < 10 skipped or < 20 kept; PASS when
the skipped trades' sum R < 0, the one-sided permutation p (kept mean R - skipped mean R, labels shuffled) < 0.10, each 2026 half
with >= 5 skipped has skipped sum R <= 0, and >= 50% of the trades are kept; else FAIL. Holm over the 8 is reported. A PASS is a lead
(then: the proxy on 2021-25, the eval run at size, a paper month, the owner's yes / no), never a live rule by itself.

    python -X utf8 -m engine.of_new <days_dir>          # the whole pack on a summary folder (prints JSON)
"""
from __future__ import annotations

import datetime as dt
import json
import math
import os
import random

import numpy as np

TICK = 0.25
FEATS = ("VP", "EX", "VA", "OR")
BOTS = ("LIT", "ATLAS")
SAMPLE = ("2026-07-23", "2026-12-15")              # every order-flow day the cloud holds (112 day files): in-sample forever
HALVES = (("h1_2026", "2026-01-01", "2026-06-30"), ("h2_2026", "2026-07-01", "2026-12-31"))
MIN_SKIP, MIN_KEEP, MAX_P, MIN_KEEP_SHARE = 10, 20, 0.10, 0.50
DRAWS, SEED = 2000, 1215
V = 1
# frozen thresholds (DESIGN.md)
VP_WIN, VP_DAYS, VP_RANK, VP_MINREF = 12, 20, 0.80, 8
EX_OUTER, EX_NEAR, EX_LOOK = 0.25, 2, 48
EX_MAX = 0.20
VA_SHARE, VA_MINBARS = 0.70, 6
BVC_WIN = 1000
ALIGN_MAX = 6.0
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LEDGER = os.path.join(ROOT, "research", "night-1215", "ofnew", "entries.json")


# ------------------------------------------------------------------------------------------------ data
def load_entries(path: str = LEDGER) -> list:
    with open(path, encoding="utf-8") as fh:
        return list(json.load(fh)["trades"])


def _et():
    from zoneinfo import ZoneInfo
    return ZoneInfo("America/New_York")


def globex_start(ts: int) -> int:
    """The latest 18:00 ET at or before ts."""
    et = _et()
    x = dt.datetime.fromtimestamp(int(ts), et)
    d = x.date() if x.hour >= 18 else x.date() - dt.timedelta(days=1)
    return int(dt.datetime(d.year, d.month, d.day, 18, 0, tzinfo=et).timestamp())


def _hm(T: np.ndarray) -> np.ndarray:
    import pandas as pd
    et = pd.to_datetime(T, unit="s", utc=True).tz_convert("America/New_York")
    return np.asarray(et.hour * 100 + et.minute, dtype=np.int64)


def _finish(T, o, h, l, c, vol, buy, sell) -> dict:
    T = np.asarray(T, dtype=np.int64)
    A = {"t": T, "o": np.asarray(o, float), "h": np.asarray(h, float), "l": np.asarray(l, float), "c": np.asarray(c, float),
         "vol": np.asarray(vol, float), "buy": np.asarray(buy, float), "sell": np.asarray(sell, float)}
    A["hm"] = _hm(T)
    imb = np.abs(A["buy"] - A["sell"])
    tot = A["buy"] + A["sell"]
    c1, c2 = np.r_[0.0, np.cumsum(imb)], np.r_[0.0, np.cumsum(tot)]
    n = len(T)
    vp = np.full(n, np.nan)
    if n >= VP_WIN:
        num = c1[VP_WIN:] - c1[:-VP_WIN]
        den = c2[VP_WIN:] - c2[:-VP_WIN]
        vp[VP_WIN - 1:] = np.where(den > 0, num / np.where(den > 0, den, 1.0), np.nan)
    A["vpin"] = vp
    return A


def load_real(days_dir: str, names=None) -> dict | None:
    """The order-flow summaries of the given day folders (all when None): bars (aggressor buy / sell) + footprint per bar open t
    as (prices, volume). None when nothing loads."""
    import pandas as pd
    try:
        names = sorted(names if names is not None else os.listdir(days_dir))
    except OSError:
        return None
    Bs, fps = [], {}
    for d in names:
        p = os.path.join(days_dir, d, "of", "NQ_bars5m.csv.gz")
        f = os.path.join(days_dir, d, "of", "NQ_fp5m.csv.gz")
        if len(d) != 10 or not os.path.exists(p):
            continue
        try:
            b = pd.read_csv(p, usecols=["t", "o", "h", "l", "c", "vol", "buy", "sell"])
        except Exception:  # noqa: BLE001
            continue
        if b.empty:
            continue
        Bs.append(b)
        if not os.path.exists(f):
            continue
        try:
            F = pd.read_csv(f)
        except Exception:  # noqa: BLE001
            continue
        if F.empty or not {"bar", "k", "b", "a"} <= set(F.columns):
            continue
        tt, ll = b.t.to_numpy(np.int64), b.l.to_numpy(float)
        F = F[(F.bar >= 0) & (F.bar < len(tt))].sort_values(["bar", "k"], kind="mergesort")
        bar = F.bar.to_numpy(np.int64)
        px = ll[bar] + F.k.to_numpy(float) * TICK
        vv = F.b.to_numpy(float) + F.a.to_numpy(float) + (F.u.to_numpy(float) if "u" in F.columns else 0.0)
        cut = np.flatnonzero(np.diff(bar)) + 1
        for lo, hi in zip(np.r_[0, cut], np.r_[cut, len(bar)]):
            if hi > lo:
                fps.setdefault(int(tt[bar[lo]]), (px[lo:hi], vv[lo:hi]))
    if not Bs:
        return None
    B = pd.concat(Bs, ignore_index=True).drop_duplicates("t").sort_values("t").reset_index(drop=True)
    A = _finish(B.t, B.o, B.h, B.l, B.c, B.vol, B.buy, B.sell)
    A["fp"] = fps
    A["kind"] = "real"
    return A


def proxy_from_bars(T, o, h, l, c, vol) -> dict:
    """PROXY source from plain OHLCV bars: BVC buy / sell (Phi(dclose / sd of the prior BVC_WIN dcloses)), uniform volume at price."""
    c = np.asarray(c, float)
    dc = np.r_[0.0, np.diff(c)]
    s = np.full(len(c), np.nan)
    cs, cs2 = np.r_[0.0, np.cumsum(dc)], np.r_[0.0, np.cumsum(dc * dc)]
    for j in range(len(c)):
        a = max(0, j - BVC_WIN)
        n = j - a
        if n >= 50:
            m = (cs[j] - cs[a]) / n
            s[j] = math.sqrt(max(1e-12, (cs2[j] - cs2[a]) / n - m * m))
    z = np.where(np.isfinite(s) & (s > 0), dc / np.where(np.isfinite(s) & (s > 0), s, 1.0), 0.0)
    phi = 0.5 * (1.0 + np.vectorize(math.erf)(z / math.sqrt(2.0)))
    vol = np.asarray(vol, float)
    A = _finish(T, o, h, l, c, vol, vol * phi, vol * (1.0 - phi))
    A["fp"] = None
    A["kind"] = "proxy"
    return A


def vap(A: dict, j: int):
    """(prices, volume) traded in bar j: the footprint (REAL) or the bar's volume spread evenly over its ticks (PROXY)."""
    if A.get("fp") is not None:
        x = A["fp"].get(int(A["t"][j]))
        return x if x is not None else (np.zeros(0), np.zeros(0))
    lo, hi = A["l"][j], A["h"][j]
    n = int(round((hi - lo) / TICK)) + 1
    px = lo + np.arange(max(1, n)) * TICK
    return px, np.full(len(px), A["vol"][j] / max(1, len(px)))


# ------------------------------------------------------------------------------------------------ the four features
def features(A: dict, e: dict) -> dict:
    """{feature: True (keep) / False (skip) / None (not measurable)} + the raw numbers, for one entry."""
    T = A["t"]
    et, d = int(e["entry_t"]), int(e["dir"])
    k = int(np.searchsorted(T + 300, et, side="right"))      # bars 0..k-1 are closed before the entry
    out = {f: None for f in FEATS}
    raw = {}
    if k < 1 or T[k - 1] + 300 < et - 900:                     # no closed bar in the 15 minutes before the entry
        out["raw"] = raw
        return out
    off = align(A, e)                                         # ledger price basis -> this source's prices
    if off is None:
        raw["align"] = "no"
        out["raw"] = raw
        return out
    raw["off"] = off
    E, X = float(e["entry"]) - off, float(e["stop"]) + d * TICK - off
    g0 = globex_start(et)
    s0 = int(np.searchsorted(T, g0, side="left"))             # first bar of this Globex session
    # VP
    v = A["vpin"][k - 1]
    if np.isfinite(v):
        hm = A["hm"][k - 1]
        lo = int(np.searchsorted(T, g0 - VP_DAYS * 86400, side="left"))
        ref = A["vpin"][lo:s0][A["hm"][lo:s0] == hm]
        ref = ref[np.isfinite(ref)]
        if len(ref) >= VP_MINREF:
            rk = float((ref < v).mean())
            raw["vp"], raw["vp_rank"] = round(float(v), 4), round(rk, 3)
            out["VP"] = bool(rk < VP_RANK)
    # EX
    span = abs(E - X)
    if span >= 4 * TICK:
        j0 = None
        for j in range(k - 1, max(s0, k - EX_LOOK) - 1, -1):
            reach = A["l"][j] <= X + EX_NEAR * TICK if d > 0 else A["h"][j] >= X - EX_NEAR * TICK
            if reach:
                j0 = j
                break
        if j0 is not None:
            lo_p, hi_p = min(X, E), max(X, E)
            edge = X + d * EX_OUTER * span
            tot = outer = 0.0
            for j in range(j0, k):
                px, vv = vap(A, j)
                m = (px >= lo_p - 1e-9) & (px <= hi_p + 1e-9)
                tot += float(vv[m].sum())
                mo = m & ((px <= edge + 1e-9) if d > 0 else (px >= edge - 1e-9))
                outer += float(vv[mo].sum())
            if tot > 0:
                sh = outer / tot
                raw["ex"] = round(sh, 4)
                out["EX"] = bool(sh <= EX_MAX)
    # VA
    if k - s0 >= VA_MINBARS:
        prof = {}
        for j in range(s0, k):
            px, vv = vap(A, j)
            for p, q in zip(np.round(px / TICK).astype(np.int64), vv):
                prof[int(p)] = prof.get(int(p), 0.0) + float(q)
        if prof:
            val, vah = value_area(prof)
            raw["val"], raw["vah"] = val, vah
            out["VA"] = bool(X < val) if d > 0 else bool(X > vah)
    # OR
    hm_e = int(dt.datetime.fromtimestamp(et, _et()).strftime("%H%M"))
    if 1000 <= hm_e <= 1559:
        day0 = int(np.searchsorted(T, g0 + int(15.5 * 3600), side="left"))      # 09:30 ET of this session
        m = (T[day0:k] < g0 + 16 * 3600)
        idx = np.arange(day0, k)[m]
        if len(idx) == 6 and A["hm"][idx[0]] == 930:
            b, s = float(A["buy"][idx].sum()), float(A["sell"][idx].sum())
            if b + s > 0:
                im = (b - s) / (b + s)
                raw["or"] = round(im, 4)
                out["OR"] = bool(im * d >= 0)
    out["raw"] = raw
    return out


def align(A: dict, e: dict) -> float | None:
    """The ledger's price basis minus this source's (back-adjusted chart vs the real contract): the median of (ref close - this
    source's close) over the entry's ref bars (the last 6 closed 5m bars, ledger basis). None when < 3 match or they spread over
    more than ALIGN_MAX points (a roll / gap inside the window; two feeds' 5m closes differ by up to ~2.5 points)."""
    ref = e.get("ref") or []
    if not ref:
        return 0.0
    T = A["t"]
    diffs = []
    for t, c in ref:
        i = int(np.searchsorted(T, int(t)))
        if i < len(T) and int(T[i]) == int(t):
            diffs.append(float(c) - float(A["c"][i]))
    if len(diffs) < 3 or max(diffs) - min(diffs) > ALIGN_MAX:
        return None
    return round(float(np.median(diffs)) / TICK) * TICK


def value_area(prof: dict) -> tuple:
    """(VAL, VAH) prices of the 70% value area: start at the POC, add the larger neighbour tick each step (ties: above)."""
    ks = sorted(prof)
    vols = np.array([prof[x] for x in ks])
    total = vols.sum()
    i = int(np.argmax(vols))
    lo = hi = i
    acc = vols[i]
    while acc < VA_SHARE * total and (lo > 0 or hi < len(ks) - 1):
        up = vols[hi + 1] if hi < len(ks) - 1 else -1.0
        dn = vols[lo - 1] if lo > 0 else -1.0
        if up >= dn:
            hi += 1
            acc += up
        else:
            lo -= 1
            acc += dn
    return ks[lo] * TICK, ks[hi] * TICK


# ------------------------------------------------------------------------------------------------ stats + verdict
def _pf(r):
    w = sum(x for x in r if x > 0)
    lz = -sum(x for x in r if x < 0)
    return round(w / lz, 2) if lz > 0 else None


def block(rows: list, weeks: float | None = None) -> dict:
    r = [float(x["R"]) for x in rows]
    if not r:
        return {"n": 0}
    eq = np.cumsum(r)
    dd = float((eq - np.maximum.accumulate(np.r_[0.0, eq])[1:]).min())
    return {"n": len(r), "sumR": round(sum(r), 2), "meanR": round(sum(r) / len(r), 3), "pf": _pf(r),
            "win": round(sum(1 for x in r if x > 0) / len(r), 2), "maxdd_R": round(min(0.0, dd), 2),
            "per_week": round(len(r) / weeks, 2) if weeks else None}


def perm_p(keep: list, skip: list, draws: int = DRAWS, seed: int = SEED) -> float | None:
    """One-sided: share of label shuffles whose kept-minus-skipped mean R >= the real one."""
    if not keep or not skip:
        return None
    allr = keep + skip
    obs = sum(keep) / len(keep) - sum(skip) / len(skip)
    rng = random.Random(seed)
    nk, hit = len(keep), 0
    for _ in range(draws):
        rng.shuffle(allr)
        a, b = allr[:nk], allr[nk:]
        if sum(a) / nk - sum(b) / len(b) >= obs - 1e-12:
            hit += 1
    return round((hit + 1) / (draws + 1), 4)


def holm(ps: dict) -> dict:
    items = sorted((p, k) for k, p in ps.items() if p is not None)
    m, out, run = len(items), {}, 0.0
    for i, (p, k) in enumerate(items):
        run = max(run, min(1.0, (m - i) * p))
        out[k] = round(run, 4)
    return out


def _weeks(rows: list) -> float:
    if not rows:
        return 1.0
    a = dt.date.fromisoformat(min(x["day"] for x in rows))
    b = dt.date.fromisoformat(max(x["day"] for x in rows))
    return max(1.0, ((b - a).days + 1) / 7.0)


def grade(rows: list, feat: str, weeks: float | None = None) -> dict:
    """rows = entries with their features (x['f'][feat] True / False / None). The frozen verdict + every number."""
    m = [x for x in rows if x["f"].get(feat) is not None]
    keep = [x for x in m if x["f"][feat]]
    skip = [x for x in m if not x["f"][feat]]
    wk = weeks or _weeks(rows)
    out = {"measured": len(m), "all": block(m, wk), "keep": block(keep, wk), "skip": block(skip, wk),
           "unmeasured": len(rows) - len(m)}
    out["p"] = perm_p([float(x["R"]) for x in keep], [float(x["R"]) for x in skip])
    hv = {}
    for nm, a, b in HALVES:
        sk = [x for x in skip if a <= x["day"] <= b]
        hv[nm] = {"skip_n": len(sk), "skip_sumR": round(sum(float(x["R"]) for x in sk), 2)}
    out["halves"] = hv
    share = len(keep) / len(m) if m else 0.0
    out["keep_share"] = round(share, 3)
    if len(skip) < MIN_SKIP or len(keep) < MIN_KEEP:
        out["verdict"] = "weak"
    else:
        ok = (out["skip"]["sumR"] < 0 and out["p"] is not None and out["p"] < MAX_P and share >= MIN_KEEP_SHARE
              and all(h["skip_sumR"] <= 0 for h in hv.values() if h["skip_n"] >= 5))
        out["verdict"] = "pass" if ok else "fail"
    return out


def evaluate(rows: list, oos_only: bool = True) -> dict:
    """Every feature x bot on the rows (outside SAMPLE when oos_only) + Holm over the 8 p's."""
    use = [x for x in rows if not (SAMPLE[0] <= x["day"] <= SAMPLE[1])] if oos_only else list(rows)
    out, ps = {"entries": len(use)}, {}
    for b in BOTS:
        rb = [x for x in use if x["strat"] == b]
        wk = _weeks(rb)
        for f in FEATS:
            g = grade(rb, f, wk)
            out[f"{b}_{f}"] = g
            ps[f"{b}_{f}"] = g["p"]
    out["holm"] = holm(ps)
    return out


def score(A: dict, entries: list) -> list:
    """Each entry + its features ('f'); entries the source does not cover get all None."""
    res = []
    t0, t1 = (int(A["t"][0]), int(A["t"][-1])) if A is not None and len(A["t"]) else (0, -1)
    for e in entries:
        f = features(A, e) if t0 + 86400 <= int(e["entry_t"]) <= t1 + 600 else {k: None for k in FEATS}
        res.append({**e, "f": f})
    return res


def run(days_dir: str, ledger: str = LEDGER, oos_only: bool = True) -> dict:
    A = load_real(days_dir)
    if A is None:
        return {"error": f"no order-flow days in {days_dir}"}
    rows = score(A, load_entries(ledger))
    return evaluate(rows, oos_only)


if __name__ == "__main__":
    import sys
    print(json.dumps(run(sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, "data", "pc_days"), oos_only=False),
                     default=str)[:4000])
