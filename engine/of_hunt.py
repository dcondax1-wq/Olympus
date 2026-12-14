"""Order-flow HUNT pack (night-ofhunt 2026-12-14): 6 practitioner order-flow / footprint rules, each with its price-only twin,
PRE-REGISTERED in research/ofhunt-2026-12-14/DESIGN.md before any outcome was computed. FROZEN: engine/of_hunt_night.py records this
file's sha256 (FROZEN_SHA); a change here resets the PC's cache and must be a new pre-registration.
READ-ONLY + PAPER: pure functions over the PC's per-day order-flow summaries (engine/ofsum: 5m bars + the 5m footprint); never
trades, sizes, arms or routes; imports nothing that can trade.

Mechanics = engine/of_candidates.trade (frozen): entry at the OPEN of the bar after the signal (DE: after the confirmation bar),
1 micro MNQ ($2 a point), $2.90 a trade, stop 1 tick beyond the named signal extreme, ONE target 2R, else out at the 15:55 bar's
close, a bar touching both = the stop, risk 3..CAP points. One trade a day per rule:
  candidate = the FIRST price event of the day whose flow condition holds (and whose risk fits);
  twin      = the FIRST price event of the day (and whose risk fits), flow ignored;
  pool      = EVERY price event of every session as if taken (the placebo draws from it: does flow pick better than chance).

  AB  absorption at a new session extreme, measured AT PRICE: bar (10:00-14:55, spans >= 8 price levels) makes a new RTH high (low), closes
      in the lower (upper) half; flow = the top (bottom) 3 ticks of that bar traded >= 0.33 x the bar's mean volume per tick
      (a heavy extreme: ~2.5x the typical thin tail, median 0.13) AND aggressive volume there >= passive (buyers lifting into
      the high). Fade; stop beyond the bar. CAP 60.                                                         twin AP
  DE  delta climax then reversal: bar j (10:00-14:50) makes a new RTH high (low); bar j+1 makes no new extreme and closes beyond
      bar j's midpoint the other way; flow = bar j volume >= 1.5 x the median volume of the 12 bars before it AND its delta with
      the push AND |delta| >= the 75th pct of those 12 bars' |delta|. Fade at bar j+2's open; stop beyond bar j. CAP 80. twin DP
  SZ  stacked-imbalance zone, first retest: a bar (09:35-14:00) with a >= 3-level diagonal stack (3:1, >= 5 lots) in its close's
      direction (none against) leaves a zone; the first return >= 3 bars later that trades into it, holds (<= 1 tick through its
      far edge) and closes back outside it (10:00-14:55); flow = that bar's delta with the zone. Stop beyond the retest bar. CAP 60.
      twin ZP (same retests, delta ignored)
  VB  VWAP 2-sd band absorption: bar (10:30-14:55) trades to session VWAP +/- 2 sd, closes back inside the band in the half away
      from the band; flow = that bar's delta WITH the push (buyers at the upper band). Fade; stop beyond the bar. CAP 60. twin BP
  PD  prior-session delta trapped at the open: 09:30-09:55 drive >= 0.10 x the prior RTH range; flow = the drive is AGAINST the
      prior RTH session's CVD AND the 09:30-09:55 CVD is with the drive. Enter 10:00 with the drive; stop beyond the 09:30-09:55
      range. CAP 150.                                                                                       twin PP
  LV  developing-profile LVN pullback (Valentini): trend by price (prior close beyond session VWAP and the 09:30 open); today's
      footprint profile so far (2-pt bins, 3-bin mean) has an LVN (<= 35% of the POC, >= 60% bins both sides) below (above) the
      price; a bar (10:30-14:55) trades to it and closes back on the trend side in the trend half of its range; flow = session
      CVD with the trend AND that bar's delta with the trend. Stop beyond the bar. CAP 60.                 twin LP

Verdict (frozen before the year): sessions outside SAMPLE (every day the cloud has looked at); weak while < MIN_OOS trades; PASS
when PF >= 1.3, net > 0, each 2026 half with >= 5 trades net >= 0, mean R > the twin's on the same sessions, AND placebo p < 0.10
(random same-size picks from the pool); else FAIL. Holm over the 6 placebo p's is reported (a PASS is a lead, not a live rule).

    python -X utf8 -m engine.of_hunt <days_dir>          # the whole pack on a summary folder (prints JSON)
"""
from __future__ import annotations

import os
import random

import numpy as np

from . import of_candidates as C

TICK, PV, COST = C.TICK, C.PV, C.COST
CANDS = ("AB", "DE", "SZ", "VB", "PD", "LV")
TWIN = {"AB": "AP", "DE": "DP", "SZ": "ZP", "VB": "BP", "PD": "PP", "LV": "LP"}
NAMES = CANDS + tuple(TWIN[k] for k in CANDS)
CAPS = {"AB": 60.0, "DE": 80.0, "SZ": 60.0, "VB": 60.0, "PD": 150.0, "LV": 60.0}
SAMPLE = ("2026-09-27", "2026-12-11")               # every day the cloud has seen (53 of-days + Dec 3-11): in-sample forever
MIN_OOS, MIN_PF, MAX_P = 30, 1.3, 0.10
HALVES = (("h1_2026", "2026-01-01", "2026-06-30"), ("h2_2026", "2026-07-01", "2026-12-31"))
DRAWS, SEED = 2000, 1214
V = 1
# frozen thresholds (DESIGN.md)
AB_TOP, AB_MULT, AB_MIN_TICKS = 3, 0.33, 8
DE_VOL, DE_PCT, DE_WIN = 1.5, 75, 12
SZ_LEN, SZ_RATIO, SZ_MIN, SZ_GAP = 3, 3.0, 5, 3
VB_SD = 2.0
PD_DRIVE = 0.10
LV_BIN, LV_LOW, LV_SIDE = 8, 0.35, 0.60
MIN_MED_VOL = 300                                   # a session whose median RTH bar volume is under this is damaged (thin) -> skipped


# ------------------------------------------------------------------------------------------------ data
def load(days_dir: str, names=None):
    """(bars DataFrame like of_candidates.load_bars + t, footprint {bar open t: (k, bid vol, ask vol, no-side vol)}) of the given
    day folders (all when names is None), or (None, {})."""
    import pandas as pd
    try:
        names = sorted(names if names is not None else os.listdir(days_dir))
    except OSError:
        return None, {}
    Bs, fps = [], {}
    for d in names:
        p = os.path.join(days_dir, d, "of", "NQ_bars5m.csv.gz")
        f = os.path.join(days_dir, d, "of", "NQ_fp5m.csv.gz")
        if len(d) != 10 or not os.path.exists(p):
            continue
        try:
            b = pd.read_csv(p, usecols=["t", "o", "h", "l", "c", "vol", "buy", "sell", "b20"])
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
        tt = b.t.to_numpy(np.int64)
        F = F[(F.bar >= 0) & (F.bar < len(tt))].sort_values(["bar", "k"], kind="mergesort")
        bar = F.bar.to_numpy(np.int64)
        k, bb, aa = F.k.to_numpy(np.int64), F.b.to_numpy(float), F.a.to_numpy(float)
        uu = F.u.to_numpy(float) if "u" in F.columns else np.zeros(len(F))
        cut = np.flatnonzero(np.diff(bar)) + 1
        for lo, hi in zip(np.r_[0, cut], np.r_[cut, len(bar)]):
            if hi > lo:
                fps.setdefault(int(tt[bar[lo]]), (k[lo:hi], bb[lo:hi], aa[lo:hi], uu[lo:hi]))
    if not Bs:
        return None, {}
    B = pd.concat(Bs, ignore_index=True).drop_duplicates("t").sort_values("t").reset_index(drop=True)
    et = pd.to_datetime(B.t, unit="s", utc=True).dt.tz_convert("America/New_York")
    B["date"], B["hm"], B["wd"] = et.dt.strftime("%Y-%m-%d"), et.dt.hour * 100 + et.dt.minute, et.dt.weekday
    B["delta"] = B.buy - B.sell
    return B, fps


def sessions(B, fps: dict) -> list:
    """engine/of_candidates.sessions (same RTH bars, levels, >= 40 bars) + t, the footprint per bar, cvd, the prior session's cvd."""
    S, prev = [], None
    if B is None:
        return S
    for d, g in B[(B.wd < 5) & (B.hm >= 930) & (B.hm <= 1555)].groupby("date"):
        if len(g) < 40:
            continue
        t0 = int(g.t.values[0])
        on = B[(B.t < t0) & (B.t >= t0 - int(15.5 * 3600))]
        s = {k: g[k].values.astype(float) for k in ("o", "h", "l", "c", "vol", "delta", "b20")}
        s.update(date=d, t=g.t.values.astype(np.int64), hm=g.hm.values.astype(int), rh=float(g.h.max()), rl=float(g.l.min()),
                 lv={"onh": float(on.h.max()) if len(on) else None, "onl": float(on.l.min()) if len(on) else None,
                     "pdh": prev["rh"] if prev else None, "pdl": prev["rl"] if prev else None},
                 cvd=float(s["delta"].sum()), pcvd=prev["cvd"] if prev else None)
        s["fp"] = [fps.get(int(t)) for t in s["t"]]
        S.append(s)
        prev = s
    return S


def _vwap_sd(s):
    """Session VWAP and volume-weighted sd of the typical price over bars 0..i (inclusive), per bar."""
    tp = (s["h"] + s["l"] + s["c"]) / 3.0
    v = s["vol"]
    cv = np.cumsum(v)
    safe = np.where(cv > 0, cv, 1.0)
    vw = np.where(cv > 0, np.cumsum(tp * v) / safe, tp)
    m2 = np.where(cv > 0, np.cumsum(tp * tp * v) / safe, tp * tp)
    return vw, np.sqrt(np.maximum(0.0, m2 - vw * vw))


# ------------------------------------------------------------------------------------------------ events (price) + flow
def ev_ab(s) -> list:
    o, h, l, c, hm, fp = s["o"], s["h"], s["l"], s["c"], s["hm"], s["fp"]
    out = []
    for j in range(6, len(o) - 1):
        if not (1000 <= hm[j] <= 1455):
            continue
        up, dn = h[j] > h[:j].max(), l[j] < l[:j].min()
        if up == dn:
            continue
        mid = (h[j] + l[j]) / 2.0
        ticks = int(round((h[j] - l[j]) / TICK)) + 1          # price levels the bar spans
        if (up and c[j] > mid) or (dn and c[j] < mid) or ticks < AB_MIN_TICKS:
            continue
        d = -1 if up else 1
        flow = False
        x = fp[j]
        if x is not None:
            k, bb, aa, uu = x
            tot = bb + aa + uu
            sel = k >= ticks - AB_TOP if up else k < AB_TOP
            vt = float(tot[sel].sum())
            per = float(tot.sum()) / ticks
            agg, pas = (float(aa[sel].sum()), float(bb[sel].sum())) if up else (float(bb[sel].sum()), float(aa[sel].sum()))
            flow = per > 0 and vt / AB_TOP >= AB_MULT * per and agg >= pas
        out.append(dict(j=j, e=j + 1, d=d, stop=(float(h[j]) + TICK) if d < 0 else (float(l[j]) - TICK), flow=bool(flow)))
    return out


def ev_de(s) -> list:
    o, h, l, c, v, D, hm = s["o"], s["h"], s["l"], s["c"], s["vol"], s["delta"], s["hm"]
    out = []
    for j in range(6, len(o) - 2):
        if not (1000 <= hm[j] <= 1450):
            continue
        up, dn = h[j] > h[:j].max(), l[j] < l[:j].min()
        if up == dn:
            continue
        mid = (h[j] + l[j]) / 2.0
        if up and not (h[j + 1] <= h[j] and c[j + 1] < mid):
            continue
        if dn and not (l[j + 1] >= l[j] and c[j + 1] > mid):
            continue
        d = -1 if up else 1
        push = -d
        w = slice(max(0, j - DE_WIN), j)
        flow = v[j] >= DE_VOL * float(np.median(v[w])) and D[j] * push > 0 and \
            abs(D[j]) >= float(np.percentile(np.abs(D[w]), DE_PCT))
        out.append(dict(j=j, e=j + 2, d=d, stop=(float(h[j]) + TICK) if d < 0 else (float(l[j]) - TICK), flow=bool(flow)))
    return out


def _stack_runs(k, bb, aa):
    """[(side, lo tick, hi tick)] of every diagonal stack run >= SZ_LEN in one bar (ticks above the bar's low); of_drivestack's
    definition: buy at tick i when ask(i) >= 3 x max(bid(i-1), 0.5) and ask(i) >= 5; sell at i when bid(i) >= 3 x max(ask(i+1), 0.5)
    and bid(i) >= 5."""
    if len(k) < SZ_LEN + 1:
        return []
    n = int(k.max()) + 1
    B = np.zeros(n + 1)
    A = np.zeros(n + 1)
    B[k] = bb
    A[k] = aa
    buy = [(i, A[i] >= SZ_RATIO * max(B[i - 1], 0.5) and A[i] >= SZ_MIN) for i in range(1, n)]
    sell = [(i, B[i] >= SZ_RATIO * max(A[i + 1], 0.5) and B[i] >= SZ_MIN) for i in range(0, n - 1)]
    out = []
    for side, xs in ((1, buy), (-1, sell)):
        st = None
        for idx, (i, ok) in enumerate(xs):
            if ok and st is None:
                st = i
            last = idx == len(xs) - 1
            if st is not None and (not ok or last):
                end = i if ok else xs[idx - 1][0]
                if end - st + 1 >= SZ_LEN:
                    out.append((side, st, end))
                st = None
    return out


def ev_sz(s) -> list:
    o, h, l, c, D, hm, fp = s["o"], s["h"], s["l"], s["c"], s["delta"], s["hm"], s["fp"]
    n = len(o)
    zones = []                                         # [side, lo px, hi px, made at, alive]
    out = []
    for j in range(1, n - 1):
        if hm[j] > 1455:
            break
        if hm[j] >= 1000:
            for z in zones:
                side, zlo, zhi, k0, alive = z
                if not alive or j < k0 + SZ_GAP:
                    continue
                if side > 0:
                    touch = l[j] <= zhi
                    if not touch:
                        continue
                    z[4] = False                       # a zone gets ONE retest (held or not)
                    if l[j] >= zlo - TICK and c[j] > zhi:
                        out.append(dict(j=j, e=j + 1, d=1, stop=float(l[j]) - TICK, flow=bool(D[j] > 0)))
                else:
                    touch = h[j] >= zlo
                    if not touch:
                        continue
                    z[4] = False
                    if h[j] <= zhi + TICK and c[j] < zlo:
                        out.append(dict(j=j, e=j + 1, d=-1, stop=float(h[j]) + TICK, flow=bool(D[j] < 0)))
        if 935 <= hm[j] <= 1400 and fp[j] is not None:  # a new zone from bar j (usable from j + SZ_GAP)
            k, bb, aa, _ = fp[j]
            runs = _stack_runs(k, bb, aa)
            sides = {r[0] for r in runs}
            if len(sides) == 1:
                side = sides.pop()
                if (c[j] - o[j]) * side > 0:
                    st, en = max(((r[1], r[2]) for r in runs), key=lambda r: (r[1] - r[0], -r[0]))
                    zones.append([side, float(l[j]) + st * TICK, float(l[j]) + en * TICK, j, True])
    out.sort(key=lambda x: x["j"])
    return out


def ev_vb(s) -> list:
    o, h, l, c, D, hm = s["o"], s["h"], s["l"], s["c"], s["delta"], s["hm"]
    vw, sd = _vwap_sd(s)
    out = []
    for j in range(1, len(o) - 1):
        if not (1030 <= hm[j] <= 1455) or sd[j] <= 0:
            continue
        ub, lb, mid = vw[j] + VB_SD * sd[j], vw[j] - VB_SD * sd[j], (h[j] + l[j]) / 2.0
        if h[j] >= ub and c[j] < ub and c[j] <= mid:
            out.append(dict(j=j, e=j + 1, d=-1, stop=float(h[j]) + TICK, flow=bool(D[j] > 0)))
        elif l[j] <= lb and c[j] > lb and c[j] >= mid:
            out.append(dict(j=j, e=j + 1, d=1, stop=float(l[j]) - TICK, flow=bool(D[j] < 0)))
    return out


def ev_pd(s) -> list:
    o, h, l, c, D, hm = s["o"], s["h"], s["l"], s["c"], s["delta"], s["hm"]
    pdh, pdl, pc = s["lv"].get("pdh"), s["lv"].get("pdl"), s.get("pcvd")
    if len(o) <= 8 or hm[5] != 955 or pdh is None or pdl is None or pc is None:
        return []
    mv = float(c[5] - o[0])
    if mv == 0 or abs(mv) < PD_DRIVE * (pdh - pdl):
        return []
    d = 1 if mv > 0 else -1
    flow = pc * d < 0 and float(D[:6].sum()) * d > 0
    stop = (float(l[:6].min()) - TICK) if d > 0 else (float(h[:6].max()) + TICK)
    return [dict(j=5, e=6, d=d, stop=stop, flow=bool(flow))]


def _profile_lvns(px_bins: dict) -> list:
    """LVN bin centres of a {bin index: volume} profile: smoothed (3-bin mean) <= LV_LOW x POC with a bin >= LV_SIDE x POC on
    both sides."""
    if len(px_bins) < 5:
        return []
    lo, hi = min(px_bins), max(px_bins)
    raw = np.array([px_bins.get(i, 0.0) for i in range(lo, hi + 1)])
    sm = np.convolve(np.r_[raw[0], raw, raw[-1]], np.ones(3) / 3.0, mode="valid")
    poc = sm.max()
    if poc <= 0:
        return []
    big = sm >= LV_SIDE * poc
    first, last = np.argmax(big), len(big) - 1 - np.argmax(big[::-1])
    return [(lo + i) for i in range(len(sm)) if sm[i] <= LV_LOW * poc and first < i < last]


def ev_lv(s) -> list:
    o, h, l, c, D, hm, fp = s["o"], s["h"], s["l"], s["c"], s["delta"], s["hm"], s["fp"]
    vw, _ = _vwap_sd(s)
    bw = LV_BIN * TICK
    prof: dict = {}
    out = []
    cvd = 0.0
    for j in range(0, len(o) - 1):
        if j >= 1:                                     # the profile of bars 0..j-1
            x = fp[j - 1]
            if x is not None:
                k, bb, aa, uu = x
                px = l[j - 1] + k * TICK
                for b_, v_ in zip(np.floor(px / bw + 1e-9).astype(np.int64), bb + aa + uu):
                    prof[int(b_)] = prof.get(int(b_), 0.0) + float(v_)
            cvd += float(D[j - 1])
        if j < 1 or not (1030 <= hm[j] <= 1455) or not prof:
            continue
        pc = c[j - 1]
        d = 1 if (pc > vw[j - 1] and pc > o[0]) else -1 if (pc < vw[j - 1] and pc < o[0]) else 0
        if not d:
            continue
        lv = [(b + 0.5) * bw for b in _profile_lvns(prof)]
        lv = [x for x in lv if (x < pc if d > 0 else x > pc)]
        if not lv:
            continue
        x = max(lv) if d > 0 else min(lv)
        mid = (h[j] + l[j]) / 2.0
        if d > 0 and l[j] <= x < c[j] and c[j] >= mid:
            out.append(dict(j=j, e=j + 1, d=1, stop=float(l[j]) - TICK, flow=bool(cvd > 0 and D[j] > 0)))
        elif d < 0 and h[j] >= x > c[j] and c[j] <= mid:
            out.append(dict(j=j, e=j + 1, d=-1, stop=float(h[j]) + TICK, flow=bool(cvd < 0 and D[j] < 0)))
    return out


EVENTS = {"AB": ev_ab, "DE": ev_de, "SZ": ev_sz, "VB": ev_vb, "PD": ev_pd, "LV": ev_lv}


def day(s: dict) -> dict:
    """One session -> {name: trade or None for every candidate and twin, "pool": {cand: [every event's trade R + flow]}};
    {"thin": 1} for a damaged session (median RTH bar volume < MIN_MED_VOL: e.g. a recorder gap / wrong contract)."""
    if float(np.median(s["vol"])) < MIN_MED_VOL:
        return {"thin": 1}
    out, pool = {}, {}
    for k in CANDS:
        evs = EVENTS[k](s)
        trs = []
        for e in evs:
            t = C.trade(s, e["e"], e["d"], e["stop"], CAPS[k], TWIN[k])
            if t:
                trs.append((e, t))
        tw = trs[0][1] if trs else None
        cd = next((dict(t, c=k) for e, t in trs if e["flow"]), None)
        out[TWIN[k]], out[k] = tw, cd
        pool[k] = [[round(float(t["R"]), 4), 1 if e["flow"] else 0] for e, t in trs]
    out["pool"] = pool
    return out


# ------------------------------------------------------------------------------------------------ verdicts
def stats(tr: list, n_sessions: int) -> dict:
    st = C.stats(tr, n_sessions)
    if tr:
        st["win"] = round(sum(1 for t in tr if t["usd"] > 0) / len(tr), 3)
    return st


def placebo(cand: list, pool: list, draws: int = DRAWS, seed: int = SEED):
    """Share of random same-size picks from the pool (every price event's R) with mean >= the candidate's."""
    if not cand or len(pool) <= len(cand):
        return None
    m = sum(cand) / len(cand)
    rng = random.Random(seed)
    hit = sum(1 for _ in range(draws) if sum(rng.sample(pool, len(cand))) / len(cand) >= m - 1e-12)
    return round(hit / draws, 4)


def holm(ps: dict) -> dict:
    items = sorted((p, k) for k, p in ps.items() if p is not None)
    m, out, run = len(items), {}, 0.0
    for i, (p, k) in enumerate(items):
        run = max(run, min(1.0, (m - i) * p))
        out[k] = round(run, 4)
    return out


def _halves(tr):
    return {k: stats([t for t in tr if lo <= t["date"] <= hi], 1) for k, lo, hi in HALVES}


def verdict(days: dict, k: str) -> dict:
    """days = {date: day(s) (+ "ses": 1)}. The frozen verdict for candidate k on the sessions outside SAMPLE."""
    dates = sorted(d for d, e in days.items() if e.get("ses", 1) and not e.get("thin"))
    oos = [d for d in dates if not (SAMPLE[0] <= d <= SAMPLE[1])]
    tw = TWIN[k]
    tr = [days[d][k] for d in oos if days[d].get(k)]
    twr = [days[d][tw] for d in oos if days[d].get(tw)]
    pool = [r for d in oos for r, _f in ((days[d].get("pool") or {}).get(k) or [])]
    st, tst = stats(tr, len(oos)), stats(twr, len(oos))
    out = {"all": stats([days[d][k] for d in dates if days[d].get(k)], len(dates)),
           "twin_all": stats([days[d][tw] for d in dates if days[d].get(tw)], len(dates)),
           "oos": st, "halves": _halves(tr), "twin": tst, "twin_halves": _halves(twr),
           "pool_n": len(pool), "pool_mean_R": round(sum(pool) / len(pool), 3) if pool else None,
           "placebo_p": placebo([t["R"] for t in tr], pool)}
    beat = (st["mean_R"] if st["mean_R"] is not None else -9) > (tst["mean_R"] if tst["mean_R"] is not None else -9)
    out["beats_twin"] = bool(st["n"] and beat)
    if st["n"] < MIN_OOS:
        out["verdict"] = "weak"
    else:
        ok = (st["pf"] or 0) >= MIN_PF and st["net"] > 0 and all(h["n"] < 5 or h["net"] >= 0 for h in out["halves"].values())
        pp = out["placebo_p"]
        out["verdict"] = "pass" if ok and beat and pp is not None and pp < MAX_P else "fail"
    return out


def evaluate(days: dict) -> dict:
    dates = sorted(d for d, e in days.items() if e.get("ses", 1) and not e.get("thin"))
    out = {"v": V, "sessions": len(dates), "first": dates[0] if dates else None, "last": dates[-1] if dates else None,
           "oos_sessions": sum(1 for d in dates if not (SAMPLE[0] <= d <= SAMPLE[1])),
           "thin": sorted(d for d, e in days.items() if e.get("thin"))[-20:]}
    for k in CANDS:
        out[k] = verdict(days, k)
    out["holm"] = holm({k: out[k]["placebo_p"] for k in CANDS})
    return out


def run(days_dir: str) -> dict:
    """The whole pack on a summary folder (no cache): cloud / tests."""
    B, fps = load(days_dir)
    if B is None:
        return {"error": f"no order-flow days in {days_dir}"}
    return evaluate({s["date"]: day(s) for s in sessions(B, fps)})


if __name__ == "__main__":
    import json
    import sys
    print(json.dumps(run(sys.argv[1]), indent=1, default=str))
