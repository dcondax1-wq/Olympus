"""Order-flow FLOW pack (day-1215-flow 2026-12-15): the known, actually-taught footprint setups not yet tested here, plus the two
full-year near-misses (HC first-hour CVD, DF delta flip) rebuilt as COMPLETE strategies with the management the sources teach.
PRE-REGISTERED in research/day-1215-flow/DESIGN.md before any outcome was computed. FROZEN: engine/of_flow_night.py records
this file's sha256 (FROZEN_SHA); a change here resets the PC's cache and must be a new pre-registration.
READ-ONLY + PAPER: pure functions over the PC's per-day order-flow summaries (engine/ofsum: 5m bars + the 5m footprint); never
trades, sizes, arms or routes; imports nothing that can trade.

Data + sessions = engine/of_hunt.load / sessions (frozen): weekday RTH 09:30-15:55 ET 5m bars with aggressor buy / sell, delta,
the footprint per bar (k = ticks above the bar's low, b = sell volume, a = buy volume), PDH / PDL, ONH / ONL, session CVD.

Mechanics (every rule): signal on a bar close, entry at the NEXT bar's open (AK: the bar after the confirmation bar), 1 micro
(MNQ $2 a point), $2.90 a round trip, stop 1 tick beyond the named structure extreme, risk 3..CAP points, one trade a day per rule
(the FIRST qualifying event), out at the 15:55 bar's close at the latest. A bar touching the stop and a target = the stop.
MANAGEMENT "SO" (scale out, as Axia / Jigsaw / Dale teach it: pay yourself at the first target, stop to break-even, let the rest
run to the next objective): half the position at +1R; from the bar AFTER that the stop of the other half is the entry (BE); the
other half exits at T2 (per rule) or 15:55. usd = $2 x (0.5 x leg 1 points + 0.5 x leg 2 points) - $2.90 (= 1 micro-equivalent;
trade it as 2 micros = 2x). STRESS = usd - $2.45 (ATLAS's measured +4.9 ticks of slippage per entry, per micro).

  HCX first-hour CVD continuation, complete (= engine/of_candidates HC: 09:30 open -> 10:25 close and the CVD of 09:30-10:25 agree)
      enter 10:30 with them, stop beyond the 09:30-10:25 range; SO with NO T2 (trend day: the runner rides to 15:55). CAP 200.
      twin HPX = price sign only.
  DFX delta flip after a sweep, complete (= of_candidates DF: a bar first trades through PDH / ONH (PDL / ONL), within 3 bars a
      bar closes back inside with its delta against the sweep) -> fade; stop beyond the sweep extreme; SO with T2 = the opposite
      RTH extreme so far (at least 2R). CAP 80.                                  twin DPX = the same close-back-inside, delta ignored
  Level touch (AJ / AS / AK): bar j (signal 09:45-14:55) touches a resistance L (h >= L - 1 tick, o < L) and closes back below
      it (c < L); support mirror. Resistances: PDH, ONH, IBH (09:30-10:25 high, from the 10:30 bar), VWAP + 2 sd (to the prior
      bar); supports: PDL, ONL, IBL, VWAP - 2 sd. Fade at the next open; stop 1 tick beyond bar j; SO with T2 = 3R. CAP 60.
  AJ  absorption, Jigsaw "3x the regular volume at a level": footprint volume at L +/- 2 ticks in bar j >= 3 x (5 x the median
      per-tick volume of the session's earlier footprint rows) AND the aggressor INTO the level dominates there (buy >= sell at a
      resistance).                                                                twin LT = the level touch alone
  AS  absorption, classic footprint "high volume, small range, delta against price": touch + vol[j] >= 1.5 x the median of the
      12 bars before + range[j] <= the median range of those 12 + delta[j] into the level while price did not follow (delta > 0
      and c <= o at a resistance; mirror).                                        twin LT
  AK  absorption then confirmation (Axia: wait for the turn): an AS bar j, then bar j+1 closes beyond c[j] in the fade direction
      without a new extreme beyond bar j; enter at j+2's open; stop beyond the extreme of j..j+1.   twin AKP = touch + the same
      confirmation, flow ignored
  EX  exhaustion print (Valtos): bar j (10:00-14:55) makes a new RTH high, closes in its lower half, and at its TOP tick the
      buyers' volume <= 0.10 x the bar's mean volume per tick (buyers ran out); mirror at lows (sellers at the bottom tick). Fade;
      stop beyond bar j; SO T2 = 3R. CAP 60.                                      twin EXP = new extreme + weak close
  VC  volume cluster (Trader Dale): the prior RTH session's footprint POC (2-point bins, the bin with the most volume, its middle).
      The first bar (10:00-14:55) whose range reaches it after the previous bar was wholly on one side; flow = responsive: coming
      from above the bar's delta >= 0 and it closes above the POC (mirror from below) -> trade the bounce at the next open; stop
      beyond bar j; SO T2 = 3R. CAP 60.                                           twin VCP = the touch + the close on the approach side
  PB  absorption pullback (Axia "one-time-framing" continuation): an initiative bar i (signal 09:45-14:30) with range >= 1.5 x
      the median range of the 12 bars before; within 6 bars the first counter bar j that holds inside bar i (no trade through
      i's low for a long), then bar j+1 makes no lower low and closes above c[j] -> enter with i at j+2's open; stop beyond the
      extreme of j..j+1; SO T2 = 3R. CAP 60. flow = bar i's volume >= 1.5 x the 12-bar median with its delta WITH it, bar j's
      delta AGAINST it (sellers absorbed) and bar j's volume <= 0.6 x bar i's.    twin PBP = the price pattern alone

Verdict (frozen before the year): sessions outside SAMPLE (every day the cloud has looked at); weak while < MIN_OOS trades; PASS
when PF >= 1.3, net > 0, net after STRESS > 0, each 2026 half with >= 5 trades net >= 0, mean R > the twin's on the same
sessions, AND placebo p < 0.10 (random same-size picks from the pool of every price event); else FAIL. Holm over the 7.

    python -X utf8 -m engine.of_flow <days_dir>          # the whole pack on a summary folder (prints JSON)
"""
from __future__ import annotations

import random

import numpy as np

from . import of_candidates as C
from . import of_hunt as H

TICK, PV, COST = C.TICK, C.PV, C.COST
SLIP = 4.9 * TICK * PV                              # $2.45: ATLAS's measured slippage per entry per micro (stress)
CANDS = ("HCX", "DFX", "AJ", "AS", "AK", "EX", "VC", "PB")
TWIN = {"HCX": "HPX", "DFX": "DPX", "AJ": "LT", "AS": "LT2", "AK": "AKP", "EX": "EXP", "VC": "VCP", "PB": "PBP"}
NAMES = CANDS + tuple(TWIN[k] for k in CANDS)
CAPS = {"HCX": 200.0, "DFX": 80.0, "AJ": 60.0, "AS": 60.0, "AK": 60.0, "EX": 60.0, "VC": 60.0, "PB": 60.0}
T2R = {"HCX": None, "DFX": "opp", "AJ": 3.0, "AS": 3.0, "AK": 3.0, "EX": 3.0, "VC": 3.0, "PB": 3.0}
SAMPLE = ("2026-07-23", "2026-12-15")               # every day the cloud has seen (110 summary days): in-sample forever
MIN_OOS, MIN_PF, MAX_P = 30, 1.3, 0.10
HALVES = (("h1_2026", "2026-01-01", "2026-06-30"), ("h2_2026", "2026-07-01", "2026-12-31"))
DRAWS, SEED = 2000, 1215
V = 1
# frozen thresholds (DESIGN.md)
AJ_ZONE, AJ_MULT = 2, 3.0
AS_VOL, AS_WIN = 1.5, 12
EX_FRAC = 0.10
PB_INIT, PB_PULL, PB_LOOK = 1.5, 0.6, 6
VC_BIN = 8                                          # ticks (2 points)
MIN_MED_VOL = H.MIN_MED_VOL


# ------------------------------------------------------------------------------------------------ management
def so_trade(s, j, d, stop, cap, name, t2r=3.0, opp=None):
    """Scale-out trade from bar j's open. t2r None = runner to 15:55; "opp" = T2 at the level opp (>= 2R)."""
    n = len(s["o"])
    if j >= n:
        return None
    e = float(s["o"][j])
    risk = (e - stop) * d
    if not (3 <= risk <= cap):
        return None
    t1 = e + d * risk
    if t2r == "opp":
        t2 = opp if (opp is not None and (opp - e) * d >= 2 * risk) else e + d * 2 * risk
    elif t2r is None:
        t2 = None
    else:
        t2 = e + d * t2r * risk
    leg1 = leg2 = None
    st2 = stop
    how = "close"
    for i in range(j, n):
        hi, lo = s["h"][i], s["l"][i]
        hit_stop = (lo <= st2) if d > 0 else (hi >= st2)
        if leg1 is None:
            if hit_stop:
                leg1 = leg2 = stop - e if d > 0 else e - stop
                how = "stop"
                break
            if (hi >= t1) if d > 0 else (lo <= t1):
                leg1 = risk
                if t2 is not None and ((hi >= t2) if d > 0 else (lo <= t2)):
                    leg2 = (t2 - e) * d
                    how = "t2"
                    break
                st2 = e                                # break-even from the next bar
            continue
        if hit_stop:
            leg2, how = 0.0, "be"
            break
        if t2 is not None and ((hi >= t2) if d > 0 else (lo <= t2)):
            leg2, how = (t2 - e) * d, "t2"
            break
    last = (float(s["c"][-1]) - e) * d
    if leg1 is None:
        leg1 = leg2 = last
    elif leg2 is None:
        leg2 = last
        how = "close" if how not in ("be", "t2") else how
    usd = PV * (0.5 * leg1 + 0.5 * leg2) - COST
    return dict(c=name, date=s["date"], dir=d, entry=e, stop=float(stop), risk_pts=float(risk), exit=how, usd=float(usd),
                R=float(usd / (risk * PV)), stress=float(usd - SLIP))


# ------------------------------------------------------------------------------------------------ session extras
def _ib(s):
    hm = s["hm"]
    m = hm <= 1025
    if m.sum() < 12:
        return None, None
    return float(s["h"][m].max()), float(s["l"][m].min())


def _levels_at(s, j, vw, sd, ib):
    """(resistances, supports) known at bar j's close (VWAP bands to the prior bar; IB from the 10:30 bar)."""
    lv = s["lv"]
    res = [lv.get("pdh"), lv.get("onh")]
    sup = [lv.get("pdl"), lv.get("onl")]
    if s["hm"][j] >= 1030 and ib[0] is not None:
        res.append(ib[0])
        sup.append(ib[1])
    if j >= 1 and sd[j - 1] > 0:
        res.append(float(vw[j - 1] + 2 * sd[j - 1]))
        sup.append(float(vw[j - 1] - 2 * sd[j - 1]))
    return [x for x in res if x is not None], [x for x in sup if x is not None]


def _touch(s, j, res, sup):
    """-> (direction of the fade, level) for the first level bar j touches and closes back from, else None."""
    o, h, l, c = s["o"][j], s["h"][j], s["l"][j], s["c"][j]
    for L in res:
        if h >= L - TICK and o < L and c < L:
            return -1, L
    for L in sup:
        if l <= L + TICK and o > L and c > L:
            return 1, L
    return None


def _fp_zone(fp, low, L, zone):
    """(total volume, buy volume, sell volume) traded at L +/- zone ticks in one bar's footprint."""
    if fp is None:
        return None
    k, bb, aa, uu = fp
    px = low + k * TICK
    m = np.abs(px - L) <= zone * TICK + 1e-9
    return float((bb[m] + aa[m] + uu[m]).sum()), float(aa[m].sum()), float(bb[m].sum())


def _poc(s):
    """The session's footprint POC (VC_BIN-tick bins, the middle of the heaviest bin), or None."""
    vol = {}
    for i, fp in enumerate(s["fp"]):
        if fp is None:
            continue
        k, bb, aa, uu = fp
        pk = np.rint(s["l"][i] / TICK).astype(np.int64) + k
        for p, v in zip(pk // VC_BIN, bb + aa + uu):
            vol[int(p)] = vol.get(int(p), 0.0) + float(v)
    if not vol:
        return None
    b = max(vol, key=vol.get)
    return (b * VC_BIN + VC_BIN / 2.0) * TICK


def bar_poc(s):
    """Price-only stand-in for history (no footprint): each bar's volume spread evenly over its range."""
    vol = {}
    for i in range(len(s["o"])):
        lo, hi = int(np.floor(s["l"][i] / TICK)), int(np.ceil(s["h"][i] / TICK))
        n = max(1, hi - lo + 1)
        for p in range(lo // VC_BIN, hi // VC_BIN + 1):
            a, b = max(lo, p * VC_BIN), min(hi, p * VC_BIN + VC_BIN - 1)
            if b >= a:
                vol[p] = vol.get(p, 0.0) + float(s["vol"][i]) * (b - a + 1) / n
    if not vol:
        return None
    b = max(vol, key=vol.get)
    return (b * VC_BIN + VC_BIN / 2.0) * TICK


# ------------------------------------------------------------------------------------------------ events: (bar to enter, dir, stop, flow)
def ev_hc(s):
    o, c, D, hm = s["o"], s["c"], s["delta"], s["hm"]
    if len(o) <= 12 or hm[11] != 1025:
        return []
    px, cv = c[11] - o[0], D[:12].sum()
    if px == 0:
        return []
    d = 1 if px > 0 else -1
    stop = (s["l"][:12].min() - TICK) if d > 0 else (s["h"][:12].max() + TICK)
    return [dict(e=12, d=d, stop=float(stop), flow=bool(cv != 0 and (cv > 0) == (px > 0)))]


def ev_df(s):
    o, h, l, c, D, hm = s["o"], s["h"], s["l"], s["c"], s["delta"], s["hm"]
    out = []
    for j in range(1, len(o) - 1):
        if not (935 <= hm[j] <= 1455):
            continue
        for nm, lv in s["lv"].items():
            if lv is None:
                continue
            hi = nm in ("pdh", "onh")
            for m in range(max(1, j - 3), j):
                crossed = (h[m] > lv and h[:m].max() <= lv) if hi else (l[m] < lv and l[:m].min() >= lv)
                if not crossed:
                    continue
                d = -1 if hi else 1
                if (c[j] < lv) if hi else (c[j] > lv):
                    ext = h[m:j + 1].max() if d < 0 else l[m:j + 1].min()
                    opp = float(l[:j + 1].min()) if d < 0 else float(h[:j + 1].max())
                    out.append(dict(e=j + 1, d=d, stop=float(ext + TICK if d < 0 else ext - TICK), flow=bool(D[j] * d > 0),
                                    opp=opp))
                    break
            else:
                continue
            break
    return out


def _touch_events(s, kind):
    o, h, l, c, v, D, hm = s["o"], s["h"], s["l"], s["c"], s["vol"], s["delta"], s["hm"]
    vw, sd = H._vwap_sd(s)
    ib = _ib(s)
    rng = h - l
    out = []
    for j in range(AS_WIN, len(o) - 2):
        if not (945 <= hm[j] <= 1455):
            continue
        res, sup = _levels_at(s, j, vw, sd, ib)
        tt = _touch(s, j, res, sup)
        if tt is None:
            continue
        d, L = tt
        stop = (h[j] + TICK) if d < 0 else (l[j] - TICK)
        if kind == "AJ":
            z = _fp_zone(s["fp"][j], l[j], L, AJ_ZONE)
            prior = [fp for fp in s["fp"][:j] if fp is not None]
            flow = False
            if z is not None and prior:
                per = np.concatenate([fp[1] + fp[2] + fp[3] for fp in prior])
                reg = (2 * AJ_ZONE + 1) * float(np.median(per)) if len(per) else 0.0
                into = (z[1] >= z[2]) if d < 0 else (z[2] >= z[1])
                flow = bool(reg > 0 and z[0] >= AJ_MULT * reg and into)
            out.append(dict(e=j + 1, d=d, stop=float(stop), flow=flow))
            continue
        w = slice(j - AS_WIN, j)
        absorb = bool(v[j] >= AS_VOL * np.median(v[w]) and rng[j] <= np.median(rng[w])
                      and ((D[j] > 0 and c[j] <= o[j]) if d < 0 else (D[j] < 0 and c[j] >= o[j])))
        if kind == "AS":
            out.append(dict(e=j + 1, d=d, stop=float(stop), flow=absorb))
            continue
        k = j + 1                                            # AK: the confirmation bar
        conf = (c[k] < c[j] and h[k] <= h[j]) if d < 0 else (c[k] > c[j] and l[k] >= l[j])
        if conf:
            ext = max(h[j], h[k]) + TICK if d < 0 else min(l[j], l[k]) - TICK
            out.append(dict(e=j + 2, d=d, stop=float(ext), flow=absorb))
    return out


def ev_aj(s):
    return _touch_events(s, "AJ")


def ev_as(s):
    return _touch_events(s, "AS")


def ev_ak(s):
    return _touch_events(s, "AK")


def ev_ex(s):
    o, h, l, c, hm = s["o"], s["h"], s["l"], s["c"], s["hm"]
    out = []
    for j in range(1, len(o) - 1):
        if not (1000 <= hm[j] <= 1455):
            continue
        mid = (h[j] + l[j]) / 2.0
        if h[j] > h[:j].max() and c[j] < mid:
            d = -1
        elif l[j] < l[:j].min() and c[j] > mid:
            d = 1
        else:
            continue
        flow = False
        fp = s["fp"][j]
        if fp is not None and len(fp[0]):
            k, bb, aa, uu = fp
            tot = bb + aa + uu
            span = int(k.max()) + 1
            mean = float(tot.sum()) / max(1, span)
            at = (k == k.max()) if d < 0 else (k == k.min())
            agg = float(aa[at].sum()) if d < 0 else float(bb[at].sum())
            flow = bool(mean > 0 and agg <= EX_FRAC * mean)
        out.append(dict(e=j + 1, d=d, stop=float(h[j] + TICK if d < 0 else l[j] - TICK), flow=flow))
    return out


def ev_vc(s):
    P = s.get("ppoc")
    if P is None:
        return []
    o, h, l, c, D, hm = s["o"], s["h"], s["l"], s["c"], s["delta"], s["hm"]
    for j in range(1, len(o) - 1):
        if l[j] <= P <= h[j]:
            if not (1000 <= hm[j] <= 1455):
                return []                                    # first touch only (an earlier touch ends the day's chance)
            if l[j - 1] > P:
                d = 1
                ok, flow = c[j] > P, D[j] >= 0
            elif h[j - 1] < P:
                d = -1
                ok, flow = c[j] < P, D[j] <= 0
            else:
                return []
            if not ok:
                return []
            return [dict(e=j + 1, d=d, stop=float(l[j] - TICK if d > 0 else h[j] + TICK), flow=bool(flow))]
    return []


def ev_pb(s):
    o, h, l, c, v, D, hm = s["o"], s["h"], s["l"], s["c"], s["vol"], s["delta"], s["hm"]
    rng = h - l
    out = []
    for i in range(AS_WIN, len(o) - 3):
        if not (945 <= hm[i] <= 1430):
            continue
        w = slice(i - AS_WIN, i)
        d = 1 if c[i] > o[i] else -1 if c[i] < o[i] else 0
        if d == 0 or rng[i] < PB_INIT * np.median(rng[w]):
            continue
        init_flow = bool(v[i] >= PB_INIT * np.median(v[w]) and D[i] * d > 0)
        for j in range(i + 1, min(i + 1 + PB_LOOK, len(o) - 2)):
            if (c[j] - o[j]) * d >= 0:
                continue                                     # the pullback bar is a counter bar
            if (l[j] <= l[i]) if d > 0 else (h[j] >= h[i]):
                break                                        # pulled back through the initiative bar: no setup
            k = j + 1
            if (l[k] >= l[j] and c[k] > c[j]) if d > 0 else (h[k] <= h[j] and c[k] < c[j]):
                flow = init_flow and D[j] * d < 0 and v[j] <= PB_PULL * v[i]
                ext = min(l[j], l[k]) - TICK if d > 0 else max(h[j], h[k]) + TICK
                out.append(dict(e=k + 1, d=d, stop=float(ext), flow=bool(flow)))
                break
    return out


EVENTS = {"PB": ev_pb, "HCX": ev_hc, "DFX": ev_df, "AJ": ev_aj, "AS": ev_as, "AK": ev_ak, "EX": ev_ex, "VC": ev_vc}


def sessions(B, fps: dict, poc_from_bars: bool = False) -> list:
    """engine/of_hunt.sessions + "ppoc" = the prior session's POC (footprint; bar stand-in when poc_from_bars)."""
    S = H.sessions(B, fps)
    prev = None
    for s in S:
        s["ppoc"] = prev
        prev = bar_poc(s) if poc_from_bars else _poc(s)
    return S


def day(s: dict) -> dict:
    """One session -> {name: trade or None for every candidate and twin, "pool": {cand: [[R, flow], ...]}}; {"thin": 1} for a
    damaged session (median RTH bar volume < MIN_MED_VOL)."""
    if float(np.median(s["vol"])) < MIN_MED_VOL:
        return {"thin": 1}
    out, pool = {}, {}
    for k in CANDS:
        trs = []
        for e in EVENTS[k](s):
            t = so_trade(s, e["e"], e["d"], e["stop"], CAPS[k], TWIN[k], T2R[k], e.get("opp"))
            if t:
                trs.append((e, t))
        out[TWIN[k]] = trs[0][1] if trs else None
        out[k] = next((dict(t, c=k) for e, t in trs if e["flow"]), None)
        pool[k] = [[round(float(t["R"]), 4), 1 if e["flow"] else 0] for e, t in trs]
    out["pool"] = pool
    return out


# ------------------------------------------------------------------------------------------------ verdicts
def stats(tr: list, n_sessions: int) -> dict:
    st = C.stats(tr, n_sessions)
    if tr:
        st["win"] = round(sum(1 for t in tr if t["usd"] > 0) / len(tr), 3)
        st["net_stress"] = round(sum(t.get("stress", t["usd"] - SLIP) for t in tr))
    return st


def placebo(cand: list, pool: list, draws: int = DRAWS, seed: int = SEED):
    if not cand or len(pool) <= len(cand):
        return None
    m = sum(cand) / len(cand)
    rng = random.Random(seed)
    hit = sum(1 for _ in range(draws) if sum(rng.sample(pool, len(cand))) / len(cand) >= m - 1e-12)
    return round(hit / draws, 4)


def _halves(tr):
    return {k: stats([t for t in tr if lo <= t["date"] <= hi], 1) for k, lo, hi in HALVES}


def verdict(days: dict, k: str) -> dict:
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
        ok = (st["pf"] or 0) >= MIN_PF and st["net"] > 0 and (st.get("net_stress") or 0) > 0 \
            and all(h["n"] < 5 or h["net"] >= 0 for h in out["halves"].values())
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
    out["holm"] = H.holm({k: out[k]["placebo_p"] for k in CANDS})
    return out


def run(days_dir: str) -> dict:
    """The whole pack on a summary folder (no cache): cloud / tests."""
    B, fps = H.load(days_dir)
    if B is None:
        return {"error": f"no order-flow days in {days_dir}"}
    return evaluate({s["date"]: day(s) for s in sessions(B, fps)})


if __name__ == "__main__":
    import json
    import sys
    print(json.dumps(run(sys.argv[1]), indent=1, default=str))
