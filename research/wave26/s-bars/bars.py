"""s-bars: the charts. Every bar type is built from clock source bars (5m; 1m for the 2026 look), restarts at 18:00 ET, and is KNOWN only
when its last source bar has closed. No guess about the path inside a source bar. Research only.

Chart = dict of arrays: o h l c (what the trader sees), a / z (first / last source bar index), sid (session of the bar)."""
from __future__ import annotations

import numpy as np
import pandas as pd


class Src:
    """Source bars: t o h l c v mod sid (sid = trading session number, 18:00 ET start)."""

    def __init__(self, t, o, h, l, c, v, mod, sid):
        self.t, self.o, self.h, self.l, self.c, self.v, self.mod, self.sid = t, o, h, l, c, v, mod, sid
        self.n = len(t)
        self.st = np.r_[0, np.flatnonzero(np.diff(sid)) + 1]
        self.en = np.r_[self.st[1:], self.n]
        self.ns = len(self.st)
        self.path = (2 * (h - l) - np.abs(c - o)) / 0.25          # least ticks price must have walked inside the bar
        rng = np.maximum.reduceat(h, self.st) - np.minimum.reduceat(l, self.st)
        self.day_rng = self._prior(rng)
        self.day_vol = self._prior(np.add.reduceat(v, self.st))
        self.day_path = self._prior(np.add.reduceat(self.path, self.st))

    @staticmethod
    def _prior(x):
        """mean of the prior 20 sessions (never today); the first days, before any trade counts, are back-filled."""
        return pd.Series(x).rolling(20, min_periods=5).mean().shift(1).bfill().to_numpy()


def _group(S: Src, last):
    """bars from a sorted array of last-source-bar indices (every session end is in it)."""
    last = np.asarray(last, np.int64)
    first = np.r_[0, last[:-1] + 1]
    return {"o": S.o[first], "h": np.maximum.reduceat(S.h, first), "l": np.minimum.reduceat(S.l, first), "c": S.c[last],
            "a": first, "z": last, "sid": S.sid[first]}


def clock(S: Src, minutes: int):
    rel = (S.mod - 1080) % 1440
    b = S.sid.astype(np.int64) * 10000 + rel // minutes
    return _group(S, np.r_[np.flatnonzero(np.diff(b)), S.n - 1])


def heikin(B):
    """Heikin-Ashi open / close; real high / low are kept (stops and sweeps are real prices)."""
    hc = (B["o"] + B["h"] + B["l"] + B["c"]) / 4
    ho = np.empty(len(hc)); sid = B["sid"]; o, c = B["o"], B["c"]
    for i in range(len(hc)):
        ho[i] = (o[i] + c[i]) / 2 if i == 0 or sid[i] != sid[i - 1] else (ho[i - 1] + hc[i - 1]) / 2
    return {**B, "o": ho, "c": hc}


def cumulate(S: Src, x, day_mean, N):
    """volume / tick-proxy bars: close when the sum since the bar opened reaches day_mean / N."""
    last = []
    xl = x.tolist()
    for k in range(S.ns):
        lim, s = day_mean[k] / N, 0.0
        for i in range(S.st[k], S.en[k]):
            s += xl[i]
            if s >= lim:
                last.append(i); s = 0.0
        if not last or last[-1] != S.en[k] - 1:
            last.append(S.en[k] - 1)
    return _group(S, last)


def rangebars(S: Src, f):
    last = []
    hl, ll = S.h.tolist(), S.l.tolist()
    for k in range(S.ns):
        R = f * S.day_rng[k]
        hi, lo = -1e18, 1e18
        for i in range(S.st[k], S.en[k]):
            hi, lo = max(hi, hl[i]), min(lo, ll[i])
            if hi - lo >= R:
                last.append(i); hi, lo = -1e18, 1e18
        if not last or last[-1] != S.en[k] - 1:
            last.append(S.en[k] - 1)
    return _group(S, last)


def renko(S: Src, f):
    """Bricks on source closes, reversal = 2 bricks, real wicks: the low (high) reached since the last brick belongs to the next brick."""
    O, H, L, C, A, Z, D = [], [], [], [], [], [], []
    hl, ll, cl = S.h.tolist(), S.l.tolist(), S.c.tolist()
    for k in range(S.ns):
        s = int(S.st[k])
        B = max(round(f * S.day_rng[k] / 0.25) * 0.25, 0.25)
        top = bot = float(S.o[s])
        rh, rl, a = top, bot, s
        for i in range(s, int(S.en[k])):
            rh, rl, c = max(rh, hl[i]), min(rl, ll[i]), cl[i]
            printed = False
            while c >= top + B or c <= bot - B:
                up = c >= top + B
                o = top if up else bot
                e = o + B if up else o - B
                O.append(o); C.append(e)
                H.append(max(e, o) if up else max(rh, o)); L.append(min(rl, o) if up else min(e, o))
                A.append(a); Z.append(i); D.append(int(S.sid[s]))
                top, bot = max(o, e), min(o, e)
                rh2, rl2 = (rh, e) if up else (e, rl)
                rh, rl, a, printed = o, o, i, True
            if printed:                                             # the part of the wick beyond the last brick starts the next one
                rh, rl, a = max(rh2, e), min(rl2, e), i + 1
    return {"o": np.array(O), "h": np.array(H), "l": np.array(L), "c": np.array(C), "a": np.array(A), "z": np.array(Z), "sid": np.array(D)}


def chop(S: Src, per_day, seed):
    """Placebo chart: bars that close at random, same average count a day."""
    p = min(1.0, per_day * S.ns / S.n)
    m = np.random.default_rng(seed).random(S.n) < p
    m[S.en - 1] = True
    return _group(S, np.flatnonzero(m))


def per_day(S, B, upto=None):
    """mean bars a session (sessions before source index `upto`)."""
    if upto is None:
        return len(B["c"]) / S.ns
    return float((B["z"] < upto).sum() / max(1, (S.en <= upto).sum()))


def calibrate(S, fn, target, upto, lo=0.002, hi=1.0, it=14):
    """f so that fn(S, f) averages `target` bars a day before source index `upto`: counting only, no result is looked at."""
    for _ in range(it):
        mid = (lo * hi) ** 0.5
        if per_day(S, fn(S, mid), upto) > target:
            lo = mid
        else:
            hi = mid
    return (lo * hi) ** 0.5


def merge(S: Src, p, seed):
    """Shake 1: the 5m clock chart with each candle glued to the next one with chance p (never across 18:00 ET)."""
    m = np.random.default_rng(seed).random(S.n) >= p
    m[S.en - 1] = True
    return _group(S, np.flatnonzero(m))


def nudge(S: Src, ticks, seed):
    """Shake 2: the 5m clock chart with every price moved by a whole number of ticks in [-ticks, ticks]; high / low stay outside the body."""
    r = np.random.default_rng(seed).integers(-ticks, ticks + 1, (4, S.n)) * 0.25
    o, h, l, c = S.o + r[0], S.h + r[1], S.l + r[2], S.c + r[3]
    i = np.arange(S.n)
    return {"o": o, "h": np.maximum(h, np.maximum(o, c)), "l": np.minimum(l, np.minimum(o, c)), "c": c, "a": i, "z": i, "sid": S.sid}
