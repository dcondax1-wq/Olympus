"""TWINS: the bot's trade memory. "I've seen this setup before, here's what usually happened."

Pure and read-only. For a LIT / ATLAS signal it finds the k most similar PAST backtest trades of the same bot (only trades
that had already CLOSED before the signal's entry time) and summarises what they did: win %, mean R, target %, MAE / MFE,
minutes to the exit, plus one plain sentence.

    from tools.hubs.twins import twins_for
    twins_for({"bot": "LIT", "entry_t": 1796040000, "dir": 1, "entry": 27050.0, "stop": 27020.0})

Memory: research/twins-2026-12-02/trades.json (collect.py; the live simulators, costs in). Bars: data/NQ_5m.csv (futures),
VIX: data/VIX_1d.csv, scheduled events: data/news/events.csv. Every feature uses only bars that closed at or before entry.
Honest score of this engine (walk-forward, out of sample): research/twins-2026-12-02/RESULT.md.
"""
from __future__ import annotations

import csv
import datetime as dt
import json
import math
import os
from zoneinfo import ZoneInfo

import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
MEMORY = os.path.join(ROOT, "research", "twins-2026-12-02", "trades.json")
BARS = os.path.join(ROOT, "data", "NQ_5m.csv")
VIX = os.path.join(ROOT, "data", "VIX_1d.csv")
EVENTS = os.path.join(ROOT, "data", "news", "events.csv")
ET = ZoneInfo("America/New_York")
K = 30
MIN_POOL = 60
FEATS = ["hrs", "dir", "wd", "atr_reg", "stop_a5", "stop_ad", "room_ahead", "room_behind", "pos_day", "used",
         "vwap", "tr1h", "tr4h", "vix", "event", "pd_rng", "pd_cl"]
MEMBERS = ("EMA", "MD", "SR")
_CACHE: dict = {}


# ------------------------------------------------------------------------------------------------ data (lazy, cached)
def _bars():
    if "bars" not in _CACHE:
        a = np.genfromtxt(BARS, delimiter=",", skip_header=1, usecols=(0, 1, 2, 3, 4, 5))
        a = a[np.isfinite(a).all(axis=1)]
        a = a[np.argsort(a[:, 0], kind="stable")]
        t = a[:, 0].astype(np.int64)
        # ET minute of day and trading date (a trading day starts 18:00 ET), one tz lookup per UTC hour
        hrs = np.unique(t // 3600)
        off = {int(h): int(dt.datetime.fromtimestamp(int(h) * 3600, ET).utcoffset().total_seconds()) for h in hrs}
        offs = np.array([off[int(h)] for h in t // 3600], dtype=np.int64)
        loc = t + offs
        mod = (loc % 86400) // 60
        tday = (loc + 6 * 3600) // 86400          # epoch-day of the trading date (18:00 ET rolls to the next date)
        B = {"t": t, "o": a[:, 1], "h": a[:, 2], "l": a[:, 3], "c": a[:, 4], "v": np.maximum(a[:, 5], 1.0),
             "mod": mod, "tday": tday}
        # per trading day: start index, high, low, close
        st = np.r_[0, np.flatnonzero(np.diff(tday)) + 1]
        en = np.r_[st[1:], len(t)]
        B["d_id"] = tday[st]
        B["d_st"], B["d_en"] = st, en
        B["d_h"] = np.maximum.reduceat(B["h"], st)
        B["d_l"] = np.minimum.reduceat(B["l"], st)
        B["d_c"] = B["c"][en - 1]
        B["d_rng"] = B["d_h"] - B["d_l"]
        tr = np.maximum(B["h"] - B["l"], np.abs(B["h"] - np.r_[B["c"][0], B["c"][:-1]]))
        tr = np.maximum(tr, np.abs(B["l"] - np.r_[B["c"][0], B["c"][:-1]]))
        atr = np.empty_like(tr)
        atr[0] = tr[0]
        for i in range(1, len(tr)):                 # Wilder 14 on 5m bars
            atr[i] = atr[i - 1] + (tr[i] - atr[i - 1]) / 14.0
        B["atr5"] = atr
        _CACHE["bars"] = B
    return _CACHE["bars"]


def _vix():
    if "vix" not in _CACHE:
        ds, cs = [], []
        with open(VIX, encoding="utf-8") as f:
            for r in csv.DictReader(f):
                try:
                    ds.append(r["date"]); cs.append(float(r["close"]))
                except (KeyError, ValueError):
                    pass
        _CACHE["vix"] = (ds, np.array(cs))
    return _CACHE["vix"]


def _events():
    if "ev" not in _CACHE:
        s = set()
        if os.path.exists(EVENTS):
            with open(EVENTS, encoding="utf-8") as f:
                for r in csv.DictReader(f):
                    if (r.get("impact") or "").strip().lower() == "high":
                        s.add(r["date"])
        _CACHE["ev"] = s
    return _CACHE["ev"]


def memory():
    """All backtest trades (list of dicts) sorted by entry time, each with its entry features ('f'); cached."""
    if "mem" not in _CACHE:
        T = json.load(open(MEMORY, encoding="utf-8"))["trades"]
        out = []
        for t in T:
            f = features(t)
            if f is not None:
                x = dict(t)
                x["f"] = f
                out.append(x)
        out.sort(key=lambda x: (x["entry_t"], x["bot"], x["member"]))
        _CACHE["mem"] = out
    return _CACHE["mem"]


# ------------------------------------------------------------------------------------------------ features
def features(sig: dict):
    """Entry-time feature vector (list, FEATS order + ATLAS member one-hot) or None if the bars do not cover the signal.
    Uses only 5m bars whose CLOSE time is <= entry_t, prior trading days, and the prior VIX close."""
    B = _bars()
    et = int(sig["entry_t"])
    j = int(np.searchsorted(B["t"], et - 300, side="right")) - 1    # last bar closed at or before entry
    if j < 60:
        return None
    if et - int(B["t"][j]) > 6 * 3600:                                 # no bars near the signal (data gap / beyond data)
        return None
    d = int(sig["dir"])
    entry = float(sig["entry"])
    risk = abs(entry - float(sig["stop"]))
    if risk <= 0:
        return None
    # the signal's trading day = the bar right after j (entry bar); fall back to j's day
    loc = et + int(dt.datetime.fromtimestamp(et, ET).utcoffset().total_seconds())
    tday = (loc + 6 * 3600) // 86400
    mod = (loc % 86400) // 60
    di = int(np.searchsorted(B["d_id"], tday))                         # index of today's (or the next) day
    if di < 101:
        return None
    rng = B["d_rng"]
    atrd = float(rng[di - 14:di].mean())
    atr100 = float(rng[di - 100:di].mean())
    pdh, pdl, pdc = float(B["d_h"][di - 1]), float(B["d_l"][di - 1]), float(B["d_c"][di - 1])
    # today so far (bars of today closed at or before entry)
    if di < len(B["d_id"]) and B["d_id"][di] == tday and B["d_st"][di] <= j:
        s = int(B["d_st"][di])
        hi, lo = float(B["h"][s:j + 1].max()), float(B["l"][s:j + 1].min())
        tp = (B["h"][s:j + 1] + B["l"][s:j + 1] + B["c"][s:j + 1]) / 3.0
        vw = float(np.average(tp, weights=B["v"][s:j + 1]))
    else:
        hi = lo = vw = float(B["c"][j])
    c = B["c"]
    if d > 0:
        ahead, behind = pdh - entry, entry - pdl
        pos = (entry - lo) / (hi - lo) if hi > lo else 0.5
        pd_cl = (pdc - pdl) / (pdh - pdl) if pdh > pdl else 0.5
    else:
        ahead, behind = entry - pdl, pdh - entry
        pos = (hi - entry) / (hi - lo) if hi > lo else 0.5
        pd_cl = (pdh - pdc) / (pdh - pdl) if pdh > pdl else 0.5
    tdate = dt.date(1970, 1, 1) + dt.timedelta(days=int(tday))
    vds, vcs = _vix()
    vi = int(np.searchsorted(np.array(vds), tdate.isoformat(), side="left")) - 1   # last VIX close BEFORE the trading date
    vix = math.log(float(vcs[vi])) if vi >= 0 else math.log(18.0)
    f = [((mod - 1080) % 1440) / 60.0, float(d), float(tdate.weekday()), atrd / atr100,
         risk / max(float(B["atr5"][j]), 0.25), risk / atrd, ahead / atrd, behind / atrd, pos, (hi - lo) / atrd,
         (entry - vw) * d / atrd, (float(c[j]) - float(c[j - 12])) * d / atrd, (float(c[j]) - float(c[j - 48])) * d / atrd,
         vix, 1.0 if tdate.isoformat() in _events() else 0.0, float(rng[di - 1]) / atrd, pd_cl]
    if sig.get("bot") == "ATLAS":
        m = sig.get("member", "")
        f += [1.0 if m == x else 0.0 for x in MEMBERS]
    return [round(float(v), 5) for v in f]


# ------------------------------------------------------------------------------------------------ analogs
def pool_for(bot: str, entry_t: int, mem=None):
    """Same-bot trades that had already EXITED before entry_t (the only trades the bot could have known)."""
    mem = memory() if mem is None else mem
    return [t for t in mem if t["bot"] == bot and t["exit_t"] < int(entry_t)]


def neighbours(f, pool, k=K):
    X = np.array([t["f"] for t in pool], dtype=float)
    mu, sd = X.mean(axis=0), X.std(axis=0)
    sd[sd < 1e-9] = 1.0
    Z = (X - mu) / sd
    z = (np.array(f, dtype=float) - mu) / sd
    dist = np.sqrt(((Z - z) ** 2).sum(axis=1))
    idx = np.argsort(dist, kind="stable")[:k]
    return [pool[i] for i in idx], dist[idx]


def summarise(nb, base=None):
    R = np.array([t["R"] for t in nb])
    mins = np.array([(t["exit_t"] - t["entry_t"]) / 60.0 for t in nb])
    tgt = np.array([str(t["exit_kind"]).startswith("TARGET") for t in nb])
    stop = np.array([t["exit_kind"] == "STOP" for t in nb])
    out = {"n": len(nb), "win": round(float((R > 0).mean()), 3), "mean_r": round(float(R.mean()), 3),
           "median_r": round(float(np.median(R)), 3), "target": round(float(tgt.mean()), 3),
           "big": round(float((R >= 4.0).mean()), 3),
           "mae_r_q": [round(float(x), 2) for x in np.percentile([t["mae_r"] for t in nb], [25, 50, 75])],
           "mfe_r_q": [round(float(x), 2) for x in np.percentile([t["mfe_r"] for t in nb], [25, 50, 75])],
           "min_to_target": round(float(np.median(mins[tgt])), 0) if tgt.any() else None,
           "min_to_stop": round(float(np.median(mins[stop])), 0) if stop.any() else None,
           "days": [t["day"] for t in nb[:5]]}
    if base is not None:
        out["base_mean_r"] = round(float(base), 3)
    return out


def sentence(bot, s):
    edge = s["mean_r"] - (s.get("base_mean_r") or 0.0)
    tone = "better than" if edge > 0.15 else "worse than" if edge < -0.15 else "about the same as"
    tt = f", targets came in about {int(s['min_to_target'])} min" if s.get("min_to_target") else ""
    return (f"I've seen {s['n']} trades like this before: {round(100 * s['win'])}% made money, {round(100 * s['target'])}% hit the "
            f"target, average {s['mean_r']:+.2f}R ({tone} a typical {bot} trade){tt}. Memory only, not proven to pick winners.")


def twins_for(signal: dict, k: int = K, mem=None) -> dict:
    """signal: {bot: 'LIT'|'ATLAS', entry_t (epoch s), dir (+1/-1), entry, stop, [member: EMA|MD|SR for ATLAS]}.
    Returns {"ok": bool, "summary": {...}, "sentence": str, "pool": n} or {"ok": False, "why": ...}. Never raises."""
    try:
        bot = str(signal.get("bot", "")).upper()
        if bot not in ("LIT", "ATLAS"):
            return {"ok": False, "why": "unknown bot"}
        sig = dict(signal, bot=bot)
        f = signal.get("f") or features(sig)
        if f is None:
            return {"ok": False, "why": "no bars around this signal yet"}
        pool = pool_for(bot, int(sig["entry_t"]), mem)
        if len(pool) < MIN_POOL:
            return {"ok": False, "why": f"only {len(pool)} past {bot} trades"}
        nb, dist = neighbours(f, pool, k)
        base = float(np.mean([t["R"] for t in pool]))
        s = summarise(nb, base)
        s["dist_med"] = round(float(np.median(dist)), 2)
        return {"ok": True, "bot": bot, "pool": len(pool), "summary": s, "sentence": sentence(bot, s)}
    except Exception as e:  # pure helper for the live thought log: never take the caller down
        return {"ok": False, "why": f"error: {type(e).__name__}"}


# ------------------------------------------------------------------------------------------------ walk-forward
def walk_forward(bot: str, k: int = K, mem=None):
    """For every trade of `bot`: the analog call made from trades closed before it. Returns list of rows."""
    mem = memory() if mem is None else mem
    T = [t for t in mem if t["bot"] == bot]
    ex = np.array([t["exit_t"] for t in T])
    order = np.argsort(ex, kind="stable")
    ex_sorted = ex[order]
    rows = []
    for t in T:
        n_known = int(np.searchsorted(ex_sorted, t["entry_t"], side="left"))   # exit_t < entry_t
        if n_known < MIN_POOL:
            continue
        pool = [T[i] for i in order[:n_known]]
        nb, _ = neighbours(t["f"], pool, k)
        R = np.array([x["R"] for x in nb])
        rows.append({"day": t["day"], "entry_t": t["entry_t"], "member": t["member"], "R": t["R"],
                     "er": float(R.mean()), "pwin": float((R > 0).mean()),
                     "ptgt": float(np.mean([str(x["exit_kind"]).startswith("TARGET") for x in nb])),
                     "base": float(np.mean([x["R"] for x in pool])),
                     "base_win": float(np.mean([x["R"] > 0 for x in pool]))})
    return rows
