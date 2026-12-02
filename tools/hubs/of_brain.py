"""ORDER-FLOW BRAIN (lane `orderflow`, team "Market Brain", 2026-12-02): read the tape like a market maker, from the repo's real
order-flow days only. DESCRIPTIVE: it never trades, never filters LIT / ATLAS (those filters were rejected 0/22,
research/ofsignals-2026-12-02). Design frozen before any number: research/brain-orderflow-2026-12-02/DESIGN.md.

Data: data/pc_days/<day>/of (+ logs/datapipe/days) = engine.ofsum day summaries: 5-minute bars with aggressor buy / sell
volume and a per-bar footprint. Restore in a fresh cloud session with `python tools/of_backfill.py --restore-only`.

Walk-forward everywhere: thresholds are quantiles of PRIOR signal days only; a bar's features use bars up to it; forward
moves are only outcomes. Library for tools/hubs/build_orderflow.py and tools/hubs/grade_orderflow.py; read-only.
"""
from __future__ import annotations

import os
import re
import sys

import numpy as np
import pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

TICK = 0.25
BAR = 300
WARMUP = 5                     # first full weekdays only seed the thresholds
SPLIT = "2026-10-29"           # Confirm half starts here
SIG_FROM, SIG_TO = 120, 895    # 02:00 .. 14:55 ET, minutes of day
COOL = 12                      # bars between two calls of the same pattern + direction
H15, H60 = 3, 12
MIN_RTH_BARS = 60
_DAY = re.compile(r"^\d{4}-\d{2}-\d{2}$")

PATTERNS = {
    "P1": ("Absorption at a 1h extreme", "heavy aggression into a new 1h high/low, close back inside", "reversal"),
    "P2": ("Exhaustion", "volume spike at a new 1h extreme and the delta flips", "reversal"),
    "P3i": ("Initiative beyond value", "close outside yesterday's value area WITH the flow", "continuation"),
    "P3r": ("Responsive beyond value", "close outside yesterday's value area AGAINST the flow", "back to value"),
    "P4": ("Delta divergence at a sweep", "takes the 1h low/high, closes back in, delta the other way", "reversal"),
    "P4n": ("Sweep, no divergence", "same sweep, delta with the sweep (the control)", "reversal"),
    "P5": ("Stacked imbalance", "3+ stacked 300% diagonal imbalances", "continuation"),
    "P6d": ("CVD diverges from price", "1h price move without (against) the cumulative delta", "reversal"),
    "P6c": ("CVD confirms price", "1h price move with strong cumulative delta", "continuation"),
}
ORDER = list(PATTERNS)


# ------------------------------------------------------------------------------------------------ data
def day_dirs(root: str = ROOT) -> dict:
    out = {}
    for base in (os.path.join(root, "data", "pc_days"), os.path.join(root, "logs", "datapipe", "days")):
        if os.path.isdir(base):
            for d in sorted(os.listdir(base)):
                if _DAY.match(d) and os.path.exists(os.path.join(base, d, "of", "NQ_meta.json")):
                    out.setdefault(d, os.path.join(base, d))
    return out


def load(root: str = ROOT, upto: str | None = None) -> dict:
    """-> {"bars": one continuous DataFrame (all days), "fp": {global bar index: (prices, buy, sell, unk)}, "inv": inventory}."""
    from engine import ofsum
    frames, fps, inv = [], {}, []
    off = 0
    for day, path in sorted(day_dirs(root).items()):
        if upto and day > upto:
            continue
        R = ofsum.read(path)
        if R is None or R["bars"] is None or not len(R["bars"]):
            continue
        b = R["bars"].copy()
        b["file"] = day
        b["gi"] = np.arange(off, off + len(b))
        fp = R["fp"]
        if fp is not None and len(fp):
            for bi, g in fp.groupby("bar"):
                lo = float(b.l.iloc[int(bi)])
                fps[off + int(bi)] = (lo + g.k.to_numpy() * TICK, g.a.to_numpy(float), g.b.to_numpy(float), g.u.to_numpy(float))
        inv.append({"day": day, "rows": int(R["meta"].get("rows", 0)), "bars": int(len(b)),
                    "quote_rule": float(R["meta"].get("sides", {}).get("quote_rule", 0)), "depth": R.get("depth") is not None})
        frames.append(b)
        off += len(b)
    if not frames:
        return {"bars": pd.DataFrame(), "fp": {}, "inv": []}
    bars = pd.concat(frames, ignore_index=True)
    bars = bars.sort_values("t", kind="stable").drop_duplicates("t", keep="first").reset_index(drop=True)
    et = pd.to_datetime(bars.t, unit="s", utc=True).dt.tz_convert("America/New_York")
    bars["day"] = et.dt.strftime("%Y-%m-%d")
    bars["mod"] = et.dt.hour * 60 + et.dt.minute
    bars["hour"] = et.dt.hour
    bars["dow"] = et.dt.dayofweek
    bars["delta"] = (bars.buy - bars.sell).astype(float)
    bars["dr"] = bars.delta / bars.vol.clip(lower=1)
    rth = bars[(bars["mod"] >= 570) & (bars["mod"] < 960)]
    n_rth = rth.groupby("day").size()
    for r in inv:
        r["rth_bars"] = int(n_rth.get(r["day"], 0))
    return {"bars": bars, "fp": fps, "inv": inv}


def signal_days(bars: pd.DataFrame) -> list:
    rth = bars[(bars["mod"] >= 570) & (bars["mod"] < 960) & (bars["dow"] < 5)]
    n = rth.groupby("day").size()
    return sorted(n[n >= MIN_RTH_BARS].index)


# ------------------------------------------------------------------------------------------------ profile
def profile(fp: dict, gis) -> pd.Series:
    """Volume at price over the given global bar indices (buy + sell + unknown)."""
    acc = {}
    for gi in gis:
        x = fp.get(int(gi))
        if x is None:
            continue
        p, a, b, u = x
        for pi, v in zip(p, a + b + u):
            acc[pi] = acc.get(pi, 0.0) + v
    return pd.Series(acc, dtype=float).sort_index()


def value_area(prof: pd.Series, share: float = 0.70) -> tuple | None:
    """(POC, VAH, VAL): start at the POC, add the bigger neighbour one price at a time until 70 % of volume."""
    if prof is None or not len(prof) or prof.sum() <= 0:
        return None
    px, v = prof.index.to_numpy(float), prof.to_numpy(float)
    i = int(np.argmax(v))
    lo = hi = i
    tot, cur = v.sum(), v[i]
    while cur < share * tot and (lo > 0 or hi < len(v) - 1):
        up = v[hi + 1] if hi < len(v) - 1 else -1
        dn = v[lo - 1] if lo > 0 else -1
        if up >= dn:
            hi += 1
            cur += up
        else:
            lo -= 1
            cur += dn
    return float(px[i]), float(px[hi]), float(px[lo])


def rth_index(bars: pd.DataFrame, day: str) -> np.ndarray:
    m = (bars.day == day) & (bars["mod"] >= 570) & (bars["mod"] < 960)
    return np.flatnonzero(m.to_numpy())


def session_read(D: dict, day: str) -> dict | None:
    """One RTH session: value area, delta, extremes and whether each extreme is 'unfinished' (both sides traded at the tick)."""
    bars, fp = D["bars"], D["fp"]
    ix = rth_index(bars, day)
    if len(ix) < 10:
        return None
    s = bars.iloc[ix]
    va = value_area(profile(fp, s.gi))
    if va is None:
        return None
    hi, lo = float(s.h.max()), float(s.l.min())

    def at_px(px):
        a = b = 0.0
        for gi in s.gi:
            x = fp.get(int(gi))
            if x is None:
                continue
            m = np.isclose(x[0], px)
            a += float(x[1][m].sum())
            b += float(x[2][m].sum())
        return a, b
    ha, hb = at_px(hi)
    la, lb = at_px(lo)
    return {"day": day, "poc": va[0], "vah": va[1], "val": va[2], "hi": hi, "lo": lo, "open": float(s.o.iloc[0]),
            "close": float(s.c.iloc[-1]), "delta": float(s.delta.sum()), "vol": float(s.vol.sum()),
            "poor_high": bool(ha >= 1 and hb >= 1), "poor_low": bool(la >= 1 and lb >= 1),
            "hi_ab": (ha, hb), "lo_ab": (la, lb), "bars": int(len(ix))}


# ------------------------------------------------------------------------------------------------ features
def features(D: dict) -> pd.DataFrame:
    """Per-bar features, all from bars up to and including the bar (no look-ahead)."""
    b = D["bars"].copy()
    n = len(b)
    t = b.t.to_numpy()
    cont = np.r_[False, np.diff(t) == BAR]               # bar i follows bar i-1 with no gap
    # run length of continuity: number of continuous prior bars
    run = np.zeros(n, int)
    for i in range(1, n):
        run[i] = run[i - 1] + 1 if cont[i] else 0
    b["run"] = run
    h, l, c = b.h.to_numpy(float), b.l.to_numpy(float), b.c.to_numpy(float)
    hs, ls = pd.Series(h), pd.Series(l)
    b["hi12"] = hs.shift(1).rolling(12).max().to_numpy()
    b["lo12"] = ls.shift(1).rolling(12).min().to_numpy()
    b["rng12"] = (hs - ls).shift(1).rolling(12).mean().to_numpy()
    b["dp12"] = c - pd.Series(c).shift(12).to_numpy()
    d = b.delta.to_numpy(float)
    b["dcvd12"] = pd.Series(d).rolling(12).sum().to_numpy()
    b["vol12"] = b.vol.rolling(12).sum().to_numpy()
    b["cr12"] = b.dcvd12 / b.vol12.clip(lower=1)
    b["d3prev"] = pd.Series(d).shift(1).rolling(3).sum().to_numpy()
    ok12 = run >= 12
    for col in ("hi12", "lo12", "rng12", "dp12", "dcvd12", "cr12"):
        b.loc[~ok12, col] = np.nan
    b.loc[run < 3, "d3prev"] = np.nan
    # relative volume: same 5-min slot, median of up to 10 PRIOR days
    days = sorted(b.day.unique())
    dpos = {dd: k for k, dd in enumerate(days)}
    b["dk"] = b.day.map(dpos)
    piv = b.pivot_table(index="dk", columns="mod", values="vol", aggfunc="first")
    med = piv.shift(1).rolling(10, min_periods=3).median()
    b["rv"] = [b.vol.iat[i] / med.at[b.dk.iat[i], b["mod"].iat[i]] if pd.notna(med.at[b.dk.iat[i], b["mod"].iat[i]]) and med.at[b.dk.iat[i], b["mod"].iat[i]] > 0 else np.nan
               for i in range(n)]
    # stacked imbalances from the footprint
    sb = np.zeros(n, bool)
    ss = np.zeros(n, bool)
    for i in range(n):
        x = D["fp"].get(int(b.gi.iat[i]))
        if x is None:
            continue
        sb[i], ss[i] = stacks(*x)
    b["stack_buy"], b["stack_sell"] = sb, ss
    # forward outcomes (only for scoring)
    f3 = pd.Series(c).shift(-H15).to_numpy() - c
    f12 = pd.Series(c).shift(-H60).to_numpy() - c
    run_fwd3 = pd.Series(run).shift(-H15).to_numpy()
    run_fwd12 = pd.Series(run).shift(-H60).to_numpy()
    f3[~(run_fwd3 >= run + H15)] = np.nan
    f12[~(run_fwd12 >= run + H60)] = np.nan
    b["f15"], b["f60"] = f3, f12
    return b


def stacks(px, a, s, u, k: int = 3, ratio: float = 3.0, floor: float = 5.0) -> tuple:
    """(buy stack, sell stack): >= k consecutive prices with a diagonal 300 % imbalance (buy[i] vs sell[i-1] one tick lower)."""
    if len(px) < k + 1:
        return False, False
    order = np.argsort(px)
    px, a, s = px[order], a[order], s[order]
    full = np.round((px - px[0]) / TICK).astype(int)
    m = full[-1] + 1
    A = np.zeros(m)
    S = np.zeros(m)
    A[full], S[full] = a, s
    bi = np.zeros(m, bool)
    si = np.zeros(m, bool)
    bi[1:] = (A[1:] >= ratio * S[:-1]) & (A[1:] >= floor) & (S[:-1] >= 0)
    si[:-1] = (S[:-1] >= ratio * A[1:]) & (S[:-1] >= floor)
    return _runk(bi, k), _runk(si, k)


def _runk(x, k):
    r = 0
    for v in x:
        r = r + 1 if v else 0
        if r >= k:
            return True
    return False


# ------------------------------------------------------------------------------------------------ detectors
def thresholds(F: pd.DataFrame, prior_days: list) -> dict | None:
    """Quantiles from PRIOR signal days' window bars only."""
    p = F[F.day.isin(prior_days) & (F["mod"] >= SIG_FROM) & (F["mod"] <= SIG_TO)]
    if len(p) < 100:
        return None
    dr = p.dr.dropna()
    return {"dr80": float(dr.quantile(.8)), "dr20": float(dr.quantile(.2)), "dr60": float(dr.quantile(.6)),
            "dr40": float(dr.quantile(.4)), "rv90": float(p.rv.dropna().quantile(.9)),
            "adp60": float(p.dp12.abs().dropna().quantile(.6)), "acr80": float(p.cr12.abs().dropna().quantile(.8))}


def raw_calls(r, th: dict, va: tuple | None) -> list:
    """[(pattern, d)] for one feature row r (a namedtuple / Series) - no cooldown here."""
    out = []
    if not np.isfinite(r.hi12):
        return out
    dr, h, l, c = r.dr, r.h, r.l, r.c
    # P1 absorption
    if h > r.hi12 and dr >= th["dr80"] and c <= r.hi12:
        out.append(("P1", -1))
    if l < r.lo12 and dr <= th["dr20"] and c >= r.lo12:
        out.append(("P1", +1))
    # P2 exhaustion
    if np.isfinite(r.rv) and r.rv >= th["rv90"] and np.isfinite(r.d3prev):
        if h > r.hi12 and dr < 0 and r.d3prev > 0:
            out.append(("P2", -1))
        if l < r.lo12 and dr > 0 and r.d3prev < 0:
            out.append(("P2", +1))
    # P3 initiative / responsive vs yesterday's value
    if va is not None:
        _, vah, val = va
        if c > vah:
            if dr >= th["dr60"]:
                out.append(("P3i", +1))
            elif dr <= th["dr40"]:
                out.append(("P3r", -1))
        elif c < val:
            if dr <= th["dr40"]:
                out.append(("P3i", -1))
            elif dr >= th["dr60"]:
                out.append(("P3r", +1))
    # P4 sweep: divergence vs control
    if l < r.lo12 and c > r.lo12:
        out.append(("P4" if dr > 0 else "P4n", +1))
    if h > r.hi12 and c < r.hi12:
        out.append(("P4" if dr < 0 else "P4n", -1))
    # P5 stacked imbalance
    if r.stack_buy and not r.stack_sell:
        out.append(("P5", +1))
    elif r.stack_sell and not r.stack_buy:
        out.append(("P5", -1))
    # P6 CVD vs price
    if np.isfinite(r.dp12) and abs(r.dp12) >= th["adp60"] and r.dp12 != 0:
        sp = 1 if r.dp12 > 0 else -1
        if np.sign(r.dcvd12) == -sp and abs(r.cr12) >= 0.02:
            out.append(("P6d", -sp))
        if np.sign(r.cr12) == sp and abs(r.cr12) >= th["acr80"]:
            out.append(("P6c", sp))
    return out


def detect(D: dict, F: pd.DataFrame | None = None, upto: str | None = None) -> tuple:
    """Walk-forward calls over every signal day after the warm-up. -> (calls DataFrame, F, per-day reads)."""
    if F is None:
        F = features(D)
    days = signal_days(F)
    if upto:
        days = [d for d in days if d <= upto]
    reads = {}
    rows = []
    for k, day in enumerate(days):
        if k < WARMUP:
            continue
        th = thresholds(F, days[:k])
        if th is None:
            continue
        prev = reads.get(days[k - 1]) or session_read(D, days[k - 1])
        reads[days[k - 1]] = prev
        va = (prev["poc"], prev["vah"], prev["val"]) if prev else None
        sub = F[(F.day == day) & (F["mod"] >= SIG_FROM) & (F["mod"] <= SIG_TO)]
        last = {}
        for i, r in zip(sub.index, sub.itertuples()):
            for pat, d in raw_calls(r, th, va):
                key = (pat, d)
                if key in last and i - last[key] < COOL:
                    continue
                last[key] = i
                race = _race(F, i, d)
                rows.append({"i": int(i), "day": day, "mod": int(r.mod), "hour": int(r.hour), "pat": pat, "d": d,
                             "px": float(r.c), "f15": d * r.f15 if np.isfinite(r.f15) else np.nan,
                             "f60": d * r.f60 if np.isfinite(r.f60) else np.nan, "race": race})
    return pd.DataFrame(rows), F, reads


def _race(F: pd.DataFrame, i: int, d: int):
    """+-2 x rng12 from the close within 12 bars: 1 = target first, 0 = stop first or both in one bar, nan = neither / no data."""
    r = F.rng12.iat[i] if i < len(F) else np.nan
    if not np.isfinite(r) or r <= 0:
        return np.nan
    c = F.c.iat[i]
    up, dn = c + 2 * r, c - 2 * r
    for j in range(i + 1, min(i + 1 + H60, len(F))):
        if F.run.iat[j] < F.run.iat[i] + (j - i):
            return np.nan
        hit_up, hit_dn = F.h.iat[j] >= up, F.l.iat[j] <= dn
        if hit_up and hit_dn:
            return 0.0
        if hit_up:
            return 1.0 if d > 0 else 0.0
        if hit_dn:
            return 1.0 if d < 0 else 0.0
    return np.nan


# ------------------------------------------------------------------------------------------------ statistics
def baseline_table(F: pd.DataFrame, calls: pd.DataFrame, days: list) -> pd.DataFrame:
    """Per (day, hour): mean f60 / hit rate of eligible bars that are NOT a call of that pattern (computed per pattern below)."""
    w = F[F.day.isin(days) & (F["mod"] >= SIG_FROM) & (F["mod"] <= SIG_TO) & F.f60.notna()]
    return w


def pattern_stats(calls: pd.DataFrame, F: pd.DataFrame, pat: str, days: list, draws: int = 2000, seed: int = 7) -> dict:
    """Mean signed f60 / f15, hit rate, race, the same-hour no-pattern baseline and a day-block bootstrap of the edge."""
    w = F[F.day.isin(days) & (F["mod"] >= SIG_FROM) & (F["mod"] <= SIG_TO) & F.f60.notna()]
    c = calls[(calls.pat == pat) & calls.day.isin(days) & calls.f60.notna()]
    if not len(c):
        return {"n": 0}
    callset = set(c.i)
    base = w[~w.index.isin(callset)]
    # hour drift: per hour, mean f60 and P(f60>0) / P(f60<0) of non-call bars
    hm = base.groupby("hour").f60.mean()
    hu = base.groupby("hour").f60.apply(lambda x: (x > 0).mean())
    hd = base.groupby("hour").f60.apply(lambda x: (x < 0).mean())
    c = c.assign(bmean=[d * hm.get(h, 0.0) for d, h in zip(c.d, c.hour)],
                 bhit=[(hu if d > 0 else hd).get(h, 0.5) for d, h in zip(c.d, c.hour)])
    edge = c.f60 - c.bmean
    out = {"n": int(len(c)), "days": int(c.day.nunique()), "f15": round(float(c.f15.mean()), 2),
           "f60": round(float(c.f60.mean()), 2), "hit": round(float((c.f60 > 0).mean()), 3),
           "base_hit": round(float(c.bhit.mean()), 3), "base_f60": round(float(c.bmean.mean()), 2),
           "edge": round(float(edge.mean()), 2), "race": round(float(c.race.dropna().mean()), 3) if c.race.notna().any() else None,
           "race_n": int(c.race.notna().sum()), "sd": round(float(c.f60.std()), 1)}
    # day-block bootstrap of the mean edge and the hit-rate lift
    rng = np.random.default_rng(seed)
    g = c.assign(e=edge, hl=(c.f60 > 0).astype(float) - c.bhit).groupby("day")
    es, hs, ns = g.e.sum().to_numpy(), g.hl.sum().to_numpy(), g.size().to_numpy()
    k = len(es)
    idx = rng.integers(0, k, size=(draws, k))
    be = es[idx].sum(1) / ns[idx].sum(1)
    bh = hs[idx].sum(1) / ns[idx].sum(1)
    out["edge_ci"] = [round(float(np.quantile(be, .05)), 2), round(float(np.quantile(be, .95)), 2)]
    out["lift_ci"] = [round(float(np.quantile(bh, .05)), 3), round(float(np.quantile(bh, .95)), 3)]
    p1 = float((be <= 0).mean()) if out["edge"] > 0 else float((be >= 0).mean())
    out["p"] = round(min(1.0, 2 * p1), 4)
    return out


def holm(ps: dict) -> dict:
    items = sorted(ps.items(), key=lambda kv: kv[1])
    m, run, out = len(items), 0.0, {}
    for j, (k, p) in enumerate(items):
        run = max(run, min(1.0, (m - j) * p))
        out[k] = round(run, 4)
    return out


def verdict(all_: dict, a: dict, b: dict, ph: float) -> str:
    if all_.get("n", 0) < 30:
        return "TOO FEW"
    same = a.get("n", 0) and b.get("n", 0) and np.sign(a["edge"]) == np.sign(b["edge"]) == np.sign(all_["edge"]) != 0
    lo, hi = all_["edge_ci"]
    if same and (lo > 0 or hi < 0) and ph < 0.10:
        return "PREDICTS"
    if same:
        return "HINT"
    return "NO"


def days_needed(st: dict, days_now: int) -> int | None:
    """Days of order flow for the 90 % CI half-width to shrink below |edge| (1/sqrt(days))."""
    if not st.get("n") or not st.get("edge"):
        return None
    hw = (st["edge_ci"][1] - st["edge_ci"][0]) / 2
    if abs(st["edge"]) < 1e-9:
        return None
    return int(np.ceil(days_now * (hw / abs(st["edge"])) ** 2))
