"""research/atomic/atomic.py -- the Atomic Edge framework (paper research only; nothing here trades, sizes or arms a bot).

Break a strategy into components and measure whether each one adds information, honestly:
  * bars + features known at decision time only (every event carries `known_i`; every feature asserts it used bars <= known_i)
  * forward labels from the entry bar on (N-bar return, MFE / MAE, target-before-stop with the kit's fill rules)
  * matching (coarsened exact strata) on volatility regime (daily-ATR percentile from the PAST only), time-of-day bucket
    (ET, DST-correct: bar times are tz-converted to America/New_York), prior trend and distance to the 18:00 open
  * chronological splits: 2021-25 (long reference) < 2026 Jan-Jun (discovery) < 2026 Jul-latest (check), asserted
  * day-block bootstrap CIs (moving blocks of consecutive trading days; all events of a day stay together),
    Benjamini-Hochberg over every test in the ledger, and a count of every configuration evaluated
  * costs in $ per micro round trip from the shared kit (research/kit/bars.py: $1.90 commission + 1 tick each fill, MNQ $2/pt)

    import sys; sys.path.insert(0, "research")
    from atomic import atomic as A
    B = A.Bars.from_kit()                     # NQ 5m, or A.Bars.from_arrays(...) for synthetic bars (tests)
"""
from __future__ import annotations

import math
import os
import sys

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
if os.path.join(ROOT, "research") not in sys.path:
    sys.path.insert(0, os.path.join(ROOT, "research"))
from kit import bars as KB  # noqa: E402

ET = KB.ET
TICK = KB.TICK
PV = KB.PV["MNQ"]                      # $ per point per micro
COMM = KB.COMM                         # $ per micro round trip (MFFU real: 1.90)
SLIP = KB.SLIP_TICKS * KB.TICK         # points per fill
COST_RT = COMM + 2 * SLIP * PV         # $2.90 per micro round trip, all in
FLAT_MOD = 955                         # the bots' 15:55 ET flat
LONG, DISC, CHECK = "2021-25", "2026H1", "2026H2"
PERIODS = {LONG: ("2021-01-01", "2025-12-31"), DISC: ("2026-01-01", "2026-06-30"), CHECK: ("2026-07-01", "2026-12-31")}
PERIOD_ORDER = (LONG, DISC, CHECK)
MIN_N = 10                             # fewer than this per group: effect and CI shown, no p (not tested, not in BH)
TOD = ((120, 420, "02-07"), (420, 570, "07-0930"), (570, 660, "0930-11"), (660, 840, "11-14"), (840, 960, "14-16"))


# ------------------------------------------------------------------ splits
def assert_chronological(periods=PERIODS, order=PERIOD_ORDER):
    """Every split ends before the next one starts (no overlap, no shuffling). Raises AssertionError otherwise."""
    prev_end = None
    for nm in order:
        a, b = (pd.Timestamp(x) for x in periods[nm])
        assert a <= b, f"split {nm} is inverted"
        if prev_end is not None:
            assert a > prev_end, f"split {nm} starts {a.date()} before the previous one ends {prev_end.date()}"
        prev_end = b
    return True


def period_of(day, periods=PERIODS) -> str | None:
    d = str(day)[:10]
    for nm, (a, b) in periods.items():
        if a <= d <= b:
            return nm
    return None


# ------------------------------------------------------------------ bars
class Bars:
    """5m bar arrays with ET minute (DST-correct), trading day, roll segment, ATR and day table. Index i = bar i."""

    def __init__(self, t, o, h, l, c, roll_ts=()):
        f = KB.frame_from_ohlc(t, o, h, l, c, None, roll_ts)
        self.f = f
        self.t = f["t"].to_numpy(np.int64)
        self.o, self.h, self.l, self.c = (f[k].to_numpy(float) for k in ("open", "high", "low", "close"))
        self.mod = f["mod"].to_numpy(np.int64)
        self.seg = f["seg"].to_numpy(np.int64)
        dd = f["day"].values.astype("datetime64[D]")
        self.dayn = dd.astype(np.int64)
        self.n = len(self.t)
        starts = np.r_[0, np.flatnonzero(np.diff(self.dayn)) + 1]
        ends = np.r_[starts[1:], self.n]
        self.ds, self.de = starts.astype(np.int64), ends.astype(np.int64)
        self.dkey = np.datetime_as_string(dd[starts], unit="D")
        self.day_of = np.repeat(np.arange(len(starts)), ends - starts)
        self.dow = pd.DatetimeIndex(self.dkey).dayofweek.to_numpy()
        self.atr = atr(self.h, self.l, self.c)
        self._days()

    @classmethod
    def from_kit(cls, sym="NQ"):
        b = KB.load_bars(sym, "5m")
        return cls(b["t"].to_numpy(), b["open"], b["high"], b["low"], b["close"], KB.rolls(sym))

    @classmethod
    def from_arrays(cls, t, o, h, l, c, roll_ts=()):
        return cls(t, o, h, l, c, roll_ts)

    def _days(self):
        """Per trading day: open (18:00 bar), high, low, close; daily ATR14 known at the START of the day (prior days only);
        its percentile among the prior 250 days (>= 60 needed); flat bar = last bar starting before 15:55 ET."""
        nd = len(self.ds)
        hi = np.maximum.reduceat(self.h, self.ds)
        lo = np.minimum.reduceat(self.l, self.ds)
        cl = self.c[self.de - 1]
        op = self.o[self.ds]
        pc = np.r_[np.nan, cl[:-1]]
        tr = np.nanmax(np.vstack([hi - lo, np.abs(hi - pc), np.abs(lo - pc)]), axis=0)
        datr = np.full(nd, np.nan)          # known at the start of day k: mean TR of days k-14..k-1
        cs = np.r_[0, np.cumsum(np.nan_to_num(tr))]
        for k in range(14, nd):
            datr[k] = (cs[k] - cs[k - 14]) / 14.0
        pct = np.full(nd, np.nan)
        for k in range(nd):
            if np.isnan(datr[k]):
                continue
            past = datr[max(0, k - 250):k]
            past = past[~np.isnan(past)]
            if len(past) >= 60:
                pct[k] = float((past < datr[k]).mean())
        self.d_open, self.d_hi, self.d_lo, self.d_close, self.datr, self.datr_pct = op, hi, lo, cl, datr, pct
        flat = np.full(nd, -1, np.int64)
        for k in range(nd):
            s, e = self.ds[k], self.de[k]
            m = self.mod[s:e]
            ok = np.flatnonzero((m < FLAT_MOD) & (m >= 0) & ~((m >= 1080)))
            # the trading day runs 18:00 -> 17:00: bars from 18:00 are early in the day, so "before 15:55" = not evening
            # and minute < 955; the flat bar is the last such bar (exit at its close)
            if len(ok):
                flat[k] = s + int(ok[-1])
        self.flat_i = flat

    def flat_bar(self, i):
        return int(self.flat_i[self.day_of[i]])


def atr(h, l, c, n=14):
    """Wilder ATR, identical to engine/lit.atr (value at i uses bars <= i)."""
    h, l, c = (np.asarray(x, float) for x in (h, l, c))
    pc = np.r_[c[0], c[:-1]]
    tr = np.maximum(h - l, np.maximum(np.abs(h - pc), np.abs(l - pc)))
    return pd.Series(tr).ewm(alpha=1.0 / n, adjust=False).mean().to_numpy()


# ------------------------------------------------------------------ features (decision time only)
class LookAhead(AssertionError):
    pass


def need(used_i, known_i, what):
    if used_i > known_i:
        raise LookAhead(f"{what}: uses bar {used_i} > decision bar {known_i}")


def tod_bucket(mod) -> str:
    for a, b, nm in TOD:
        if a <= mod < b:
            return nm
    return "other"


def vol_regime(B: Bars, i, known_i) -> str:
    """Tercile of the daily ATR percentile (prior 250 days, known at 18:00 of the event's trading day)."""
    need(B.ds[B.day_of[i]] - 1, known_i, "vol_regime")
    p = B.datr_pct[B.day_of[i]]
    if np.isnan(p):
        return "na"
    return "lo" if p < 1 / 3 else ("mid" if p < 2 / 3 else "hi")


def trend_bucket(B: Bars, i, d, known_i, back=48, thr=0.25) -> str:
    """Prior 4-hour move in the event direction d, in daily ATRs: 'with' > thr, 'against' < -thr, else 'flat'."""
    need(i, known_i, "trend")
    j = i - back
    k = B.day_of[i]
    if j < 0 or np.isnan(B.datr[k]):
        return "na"
    z = d * (B.c[i] - B.c[j]) / B.datr[k]
    return "with" if z > thr else ("against" if z < -thr else "flat")


def open_side(B: Bars, i, d, known_i) -> str:
    """Price at bar i's close vs the 18:00 open of its trading day, in direction d: 'disc' (below for a long) / 'prem'."""
    need(i, known_i, "open_side")
    return "disc" if d * (B.c[i] - B.d_open[B.day_of[i]]) < 0 else "prem"


def stratum(B: Bars, i, d, known_i) -> str:
    return "|".join((vol_regime(B, i, known_i), tod_bucket(int(B.mod[i])), trend_bucket(B, i, d, known_i),
                     open_side(B, i, d, known_i)))


# ------------------------------------------------------------------ forward labels (from the entry bar on)
def end_bar(B: Bars, e, n_bars=None):
    """Last bar a trade entered at bar e may hold: n_bars after e (inclusive count), the day's flat bar, a roll seam."""
    f = B.flat_bar(e)
    z = f if n_bars is None else min(f, e + n_bars - 1)
    seg = B.seg[e:z + 1]
    if len(seg) and (seg != seg[0]).any():
        z = e + int(np.argmax(seg != seg[0])) - 1
    return z


def fwd(B: Bars, e, d, n_bars, unit):
    """Enter at the open of bar e (+1 tick), hold n_bars (or to the flat bar), exit at the close (-1 tick).
    Returns dict: ret (points, before costs), net_usd (per micro, costs in), ret_u (ret / unit), mfe_u, mae_u, end."""
    z = end_bar(B, e, n_bars)
    if z < e:
        return None
    px = B.o[e]
    ret = d * (B.c[z] - px)
    hi, lo = B.h[e:z + 1], B.l[e:z + 1]
    mfe = (hi.max() - px) if d == 1 else (px - lo.min())
    mae = (px - lo.min()) if d == 1 else (hi.max() - px)
    return {"ret": float(ret), "net_usd": float((ret - 2 * SLIP) * PV - COMM), "ret_u": float(ret / unit),
            "mfe_u": float(mfe / unit), "mae_u": float(mae / unit), "end": int(z)}


def barrier(B: Bars, e, d, stop, target, z=None):
    """Market entry at the open of bar e (+1 tick); stop / target PRICES; kit fill rules (stop checked before target in
    one bar, a gap through either fills at the open, 1 tick on every fill, $1.90 a round trip); flat at the close of bar z
    (default: the day's flat bar / roll seam). Returns dict reason, entry, exit, pts, usd (per micro), r, risk, mfe_r,
    mae_r, exit_i; None when the stop or target is already on the wrong side of the open."""
    if z is None:
        z = end_bar(B, e)
    if z < e:
        return None
    ref = B.o[e]
    fill = ref + d * SLIP
    risk = (ref - stop) * d
    if risk <= 0 or (target is not None and (target - ref) * d <= 0):
        return None
    hi, lo = B.h[e:z + 1], B.l[e:z + 1]
    st = (lo <= stop) if d == 1 else (hi >= stop)
    tg = ((hi >= target) if d == 1 else (lo <= target)) if target is not None else np.zeros_like(st)
    ks = int(np.argmax(st)) if st.any() else 10 ** 9
    kt = int(np.argmax(tg)) if tg.any() else 10 ** 9
    if ks <= kt and ks < 10 ** 9:
        j = e + ks
        px = (min(stop, B.o[j]) if d == 1 else max(stop, B.o[j])) if j > e else stop
        why = "STOP"
    elif kt < 10 ** 9:
        j = e + kt
        px = (max(target, B.o[j]) if d == 1 else min(target, B.o[j])) if j > e else target
        why = "TARGET"
    else:
        j, px, why = z, B.c[z], "TIME"
    jx = j
    px = px - d * SLIP
    pts = (px - fill) * d
    hh, ll = B.h[e:jx + 1], B.l[e:jx + 1]
    mfe = (hh.max() - ref) * (d == 1) + (ref - ll.min()) * (d == -1)
    mae = (ref - ll.min()) * (d == 1) + (hh.max() - ref) * (d == -1)
    usd = pts * PV - COMM
    return {"reason": why, "entry": float(fill), "exit": float(px), "pts": float(pts), "usd": float(usd),
            "r": float(usd / (risk * PV)), "risk": float(risk), "mfe_r": float(min(mfe, (target - ref) * d if target is not None else mfe) / risk),
            "mae_r": float(min(mae, risk) / risk), "exit_i": int(jx)}


def sym_barrier(B: Bars, e, d, k_unit, z=None):
    """+k before -k (k in points, from the entry open): 1 target first, 0 stop first, nan neither (time)."""
    r = barrier(B, e, d, B.o[e] - d * k_unit, B.o[e] + d * k_unit, z)
    if r is None:
        return np.nan
    return 1.0 if r["reason"] == "TARGET" else (0.0 if r["reason"] == "STOP" else np.nan)


# ------------------------------------------------------------------ events: first touches of reference levels
def level_touch_events(B: Bars, levels, W=24, t_from=120, t_to=930, decision="reclaim", hold=6):
    """Events at reference levels, both sides. levels: iterable of (k, side, price, known_i, name, cls) where side 'low'
    sets up a long (+1) reversal and 'high' a short (-1); known_i = the bar whose close made the level known.

    The FIRST bar j > known_i that trades through the level (same trading day, bar start in [t_from, t_to) ET minutes) is
    the touch. decision="reclaim": the decision bar m is the first close back on the original side within W bars (j itself
    for a wick-through); no reclaim = no event. decision="fixed": m = j + hold (a fixed 30 minutes later on 5m), whatever
    happened. depth = how far the extreme (bars j..m) ran past the level, in 5m ATR at the extreme bar (LIT's measure).
    Entry = open of bar m + 1. Everything in the record is known at the close of bar m (asserted)."""
    out = []
    seen = set()
    for (k, side, p, ki, nm, cls) in sorted(levels, key=lambda z: (z[0], z[3])):
        d = 1 if side == "low" else -1
        key = (k, d, round(p / TICK))
        if key in seen:
            continue
        seen.add(key)
        s, e = int(B.ds[k]), int(B.de[k])
        a = max(int(ki) + 1, s)
        if a >= e:
            continue
        lo_d = B.l[a:e] if d == 1 else -B.h[a:e]
        hit = lo_d <= p * d
        if not hit.any():
            continue
        j = a + int(np.argmax(hit))
        mj = int(B.mod[j])
        if not (t_from <= mj < t_to) or mj >= 1080:
            continue
        fb = int(B.flat_i[k])
        if fb < 0 or j >= fb:
            continue
        if decision == "reclaim":
            zc = min(j + W, fb - 1)
            cd = (B.c[j:zc + 1] * d) > p * d
            if not cd.any():
                continue
            m = j + int(np.argmax(cd))
        else:
            m = j + hold
            if m >= fb:
                continue
        seg = B.seg[j:m + 2]
        if (seg != seg[0]).any():
            continue
        lw = (B.l[j:m + 1] if d == 1 else -B.h[j:m + 1])
        ee = j + int(np.argmin(lw))
        ext = float(lw.min()) * d               # price
        need(ee, m, "extreme")
        unit = float(B.atr[j - 1]) if j > 0 else float(B.atr[j])
        need(j - 1, m, "unit")
        depth = (p - ext) * d / max(float(B.atr[ee]), 1e-9)
        leg_lo = (B.l[max(s, ee - 24):ee + 1].min() >= B.l[ee]) if d == 1 else (B.h[max(s, ee - 24):ee + 1].max() <= B.h[ee])
        rec = {"day": str(B.dkey[k]), "k": int(k), "dir": d, "level": float(p), "name": nm, "cls": cls, "known_lvl": int(ki),
               "touch_i": j, "ext_i": ee, "known_i": m, "entry_i": m + 1, "ext": ext, "depth": float(depth),
               "leg2h": bool(leg_lo), "unit": unit, "mins_touch_to_decision": int((B.t[m] - B.t[j]) // 60) + 5,
               "mins_ext_to_decision": int((B.t[m] - B.t[ee]) // 60) + 5, "reclaimed": bool(B.c[m] * d > p * d),
               "tod": tod_bucket(int(B.mod[m])), "vol": vol_regime(B, m, m), "trend": trend_bucket(B, m, d, m),
               "oside": open_side(B, m, d, m), "dow": int(B.dow[k])}
        rec["stratum"] = "|".join((rec["vol"], rec["tod"], rec["trend"], rec["oside"]))
        need(max(rec["ext_i"], rec["touch_i"], rec["known_lvl"]), rec["known_i"], "event")
        assert rec["entry_i"] == rec["known_i"] + 1
        out.append(rec)
    return out


STOP_RANGE = (8.0, 80.0)               # LIT's planned-stop range in points: outside it, no structural trade


def label_events(B: Bars, ev, horizons=(6, 12, 24), k_sym=1.0, rr=2.0, stop_range=STOP_RANGE):
    """Forward labels for each event, from its entry bar on: fwd_<N> (ret in unit = pre-touch ATR), net $ per micro at
    N=12, mfe/mae, sym (+k ATR before -k ATR within 24 bars), and the structural trade (stop 1 tick beyond the extreme,
    target rr x risk, flat 15:55; only when the risk is inside LIT's 8-80 point stop range, else nan)."""
    for z in ev:
        e, d, u = z["entry_i"], z["dir"], z["unit"]
        assert e > z["known_i"], "label before decision"
        for N in horizons:
            f = fwd(B, e, d, N, u)
            z[f"fwd{N}"] = f["ret_u"] if f else np.nan
            if N == 12:
                z["usd12"] = f["net_usd"] if f else np.nan
                z["mfe12"] = f["mfe_u"] if f else np.nan
                z["mae12"] = f["mae_u"] if f else np.nan
        z["sym"] = sym_barrier(B, e, d, k_sym * u, end_bar(B, e, 24))
        stop = z["ext"] - d * TICK
        risk = (B.o[e] - stop) * d
        ok = risk > 0 and (stop_range is None or stop_range[0] <= risk <= stop_range[1])
        t = barrier(B, e, d, stop, B.o[e] + d * rr * risk) if ok else None
        z["tr_r"] = t["r"] if t else np.nan
        z["tr_usd"] = t["usd"] if t else np.nan
        z["tr_risk"] = t["risk"] if t else np.nan
    return ev


# ------------------------------------------------------------------ statistics
_WCACHE: dict = {}


def day_weights(n_days, n_boot, block=5, seed=11):
    """Moving-block bootstrap over trading days: an (n_boot x n_days) matrix of how often each day is drawn (cached)."""
    key = (n_days, n_boot, block, seed)
    if key in _WCACHE:
        return _WCACHE[key]
    rng = np.random.default_rng(seed)
    W = np.zeros((n_boot, n_days))
    nb = int(math.ceil(n_days / block))
    for b in range(n_boot):
        st = rng.integers(0, n_days, nb)
        idx = (st[:, None] + np.arange(block)[None, :]).ravel()[:n_days] % n_days
        W[b] = np.bincount(idx, minlength=n_days)
    if len(_WCACHE) > 64:
        _WCACHE.clear()
    _WCACHE[key] = W
    return W


def _two_sided_p(boot, est):
    boot = boot[~np.isnan(boot)]
    if not len(boot) or np.isnan(est):
        return float("nan")
    lo = float((boot <= 0).mean())
    hi = float((boot >= 0).mean())
    return float(min(1.0, max(2 * min(lo, hi), 1.0 / len(boot))))


def att(y, treat, strata, days, n_boot=2000, block=5, seed=11, ci=0.95):
    """Coarsened-exact-matching effect on the treated: per stratum mean(treated) - mean(control), weighted by treated
    counts, over strata holding both. Day-block bootstrap (events of a day stay together). Returns dict effect, lo, hi, p,
    n_t, n_c, n_days, strata_used, treated_matched."""
    y = np.asarray(y, float)
    ok = ~np.isnan(y)
    y, treat, strata, days = y[ok], np.asarray(treat, bool)[ok], np.asarray(strata)[ok], np.asarray(days)[ok]
    if not len(y) or not treat.any() or treat.all():
        return {"effect": float("nan"), "lo": float("nan"), "hi": float("nan"), "p": float("nan"), "n_t": int(treat.sum()),
                "n_c": int((~treat).sum()), "n_days": 0}
    su, si = np.unique(strata, return_inverse=True)
    du, di = np.unique(days, return_inverse=True)
    S = len(su)
    A = np.zeros((len(du), 4 * S))
    for col, (msk, val) in enumerate(((treat, y), (treat, None), (~treat, y), (~treat, None))):
        w = val[msk] if val is not None else np.ones(msk.sum())
        np.add.at(A, (di[msk], col * S + si[msk]), w)

    def eff(tot):
        s1, n1, s0, n0 = tot[..., :S], tot[..., S:2 * S], tot[..., 2 * S:3 * S], tot[..., 3 * S:]
        good = (n1 > 0) & (n0 > 0)
        with np.errstate(invalid="ignore", divide="ignore"):
            diff = np.where(good, s1 / np.where(n1 > 0, n1, 1) - s0 / np.where(n0 > 0, n0, 1), 0.0)
            wsum = (n1 * good).sum(-1)
            return np.where(wsum > 0, (diff * n1 * good).sum(-1) / np.where(wsum > 0, wsum, 1), np.nan)

    tot = A.sum(0)
    est = float(eff(tot))
    Wb = day_weights(len(du), n_boot, block, seed)
    boot = eff(Wb @ A)
    a = (1 - ci) / 2
    good = (tot[S:2 * S] > 0) & (tot[3 * S:] > 0)
    small = treat.sum() < MIN_N or (~treat).sum() < MIN_N
    return {"effect": est, "lo": float(np.nanpercentile(boot, 100 * a)), "hi": float(np.nanpercentile(boot, 100 * (1 - a))),
            "p": float("nan") if small else _two_sided_p(boot, est), "n_t": int(treat.sum()), "n_c": int((~treat).sum()),
            "n_days": int(len(du)), "strata_used": int(good.sum()), "treated_matched": int(tot[S:2 * S][good].sum()),
            "small_n": bool(small)}


def mean_ci(y, days, n_boot=2000, block=5, seed=11, ci=0.95):
    """Mean of y with a day-block bootstrap CI and two-sided p for mean = 0."""
    y = np.asarray(y, float)
    ok = ~np.isnan(y)
    y, days = y[ok], np.asarray(days)[ok]
    if not len(y):
        return {"effect": float("nan"), "lo": float("nan"), "hi": float("nan"), "p": float("nan"), "n": 0, "n_days": 0}
    du, di = np.unique(days, return_inverse=True)
    A = np.zeros((len(du), 2))
    np.add.at(A, (di, 0), y)
    np.add.at(A, (di, 1), 1.0)
    Wb = day_weights(len(du), n_boot, block, seed)
    tb = Wb @ A
    with np.errstate(invalid="ignore", divide="ignore"):
        boot = tb[:, 0] / tb[:, 1]
    est = float(y.mean())
    a = (1 - ci) / 2
    small = len(y) < MIN_N
    return {"effect": est, "lo": float(np.nanpercentile(boot, 100 * a)), "hi": float(np.nanpercentile(boot, 100 * (1 - a))),
            "p": float("nan") if small else _two_sided_p(boot, est), "n": int(len(y)), "n_days": int(len(du)), "small_n": bool(small)}


def diff_ci(y, grp, days, n_boot=2000, block=5, seed=11, ci=0.95):
    """mean(y | grp) - mean(y | ~grp), unmatched, day-block bootstrap."""
    return att(y, grp, np.zeros(len(np.asarray(y)), int), days, n_boot, block, seed, ci)


def bh(pvals):
    """Benjamini-Hochberg q-values in input order (nan p stays nan)."""
    p = np.asarray(pvals, float)
    q = np.full(len(p), np.nan)
    ok = np.flatnonzero(~np.isnan(p))
    m = len(ok)
    if not m:
        return q
    order = ok[np.argsort(p[ok], kind="stable")]
    ranked = p[order] * m / np.arange(1, m + 1)
    ranked = np.minimum.accumulate(ranked[::-1])[::-1]
    q[order] = np.minimum(ranked, 1.0)
    return q


class Ledger:
    """Every test and every configuration evaluated (the honest count). tests: rows with p; configs: a counter."""

    def __init__(self):
        self.tests, self.configs = [], 0

    def tried(self, n=1):
        self.configs += int(n)

    def add(self, exp, test_id, period, res, unit, note=""):
        row = {"exp": exp, "test": test_id, "period": period, "unit": unit, "note": note}
        row.update({k: (None if isinstance(v, float) and np.isnan(v) else v) for k, v in res.items()})
        self.tests.append(row)
        return row

    def finish(self):
        q = bh([np.nan if r.get("p") is None else r["p"] for r in self.tests])
        for r, qq in zip(self.tests, q):
            r["q_bh"] = None if np.isnan(qq) else float(qq)
        return self.tests


def verdict(rows: dict, mde: float, sign: int = 0, q_max=0.05, p_check=0.10) -> str:
    """Pre-registered verdict for one component from its per-period rows {period: row with effect lo hi p q_bh}.
    VALIDATED: discovery q_bh <= q_max, the check has the same sign with p <= p_check, and 2021-25 (when present) has the
      same sign. sign = +1 / -1 to require a direction (0 = the discovery sign).
    REJECTED: discovery significant (p <= 0.05) but the check sign is opposite with p <= p_check, OR neither 2026 half is
      significant (p > 0.05)
      and both 2026 CIs sit inside +-2 x mde (no tradable effect), OR the discovery sign is opposite to `sign`
      with q <= q_max.
    INCONCLUSIVE: everything else."""
    dz, ck, lg = rows.get(DISC), rows.get(CHECK), rows.get(LONG)
    if not dz or dz.get("effect") is None:
        return "INCONCLUSIVE"
    sd = int(np.sign(dz["effect"])) or 1
    want = sign or sd
    qd = dz.get("q_bh") if dz.get("q_bh") is not None else 1.0
    cs = int(np.sign(ck["effect"])) if ck and ck.get("effect") is not None else 0
    pc = ck.get("p") if ck and ck.get("p") is not None else 1.0
    if sd == want and qd <= q_max and cs == sd and pc <= p_check and (not lg or lg.get("effect") is None
                                                                       or np.sign(lg["effect"]) == sd):
        return "VALIDATED"
    if sign and sd != sign and qd <= q_max:
        return "REJECTED"
    pd_ = dz.get("p") if dz.get("p") is not None else 1.0
    if cs and cs != sd and pc <= p_check and pd_ <= 0.05:
        return "REJECTED"
    inside = all(r and r.get("lo") is not None and -2 * mde <= r["lo"] and r["hi"] <= 2 * mde for r in (dz, ck))
    if pd_ > 0.05 and pc > 0.05 and inside:
        return "REJECTED"
    return "INCONCLUSIVE"
