"""Order-flow CONTINUATION pack (day-ofcont 2026-12-09): 6 rules that trade WITH the flow, each with its price-only twin, rules
PRE-REGISTERED in research/ofcont-2026-12-09/DESIGN.md (commit 7676ef0ce, before any run). FROZEN: engine/of_cont_night.py
records this file's sha256 (FROZEN_SHA); a change here resets the PC's cache and must be a new pre-registration.
READ-ONLY + PAPER: pure functions over one session dict (engine/of_candidates.sessions); never trades, sizes, arms or routes.

Mechanics = engine/of_candidates (frozen): entry at the next bar's open, 1 micro MNQ, $2.90 a trade, stop 1 tick beyond the
named extreme, ONE target 2R, else out at the 15:55 close, a bar touching both = stop, risk 3..CAP points, first event a day.
Each candidate = (price event) AND (flow condition); its twin = the same event without the flow condition, so the candidate's
trades are a subset of the twin's and "flow adds something" = candidate mean R > twin mean R.

  IB  initial-balance (09:30-10:25) break: first close beyond 10:30-14:55; flow = breakout bar's delta with the break and
      |delta| >= 80th pct of the session's earlier bars; stop beyond the breakout bar. CAP 80.            twin IP
  SG  sweep-and-GO: first trade through ONH/ONL/PDH/PDL, a close beyond within 3 bars; flow = that bar's delta and the
      sweep's summed delta with the break; stop beyond the sweep bars' opposite extreme. CAP 80.          twin SP
  OD  opening drive (09:30-09:55, >= 0.15 x prior RTH range) -> first pullback -> resumption close by 11:55; flow = drive
      CVD with it, pullback counter-delta < half of it, resumption bar delta with it; stop beyond the pullback. CAP 120. twin OP
  TD  noon trend day: 11:55 close in the outer quarter of the range; flow = session CVD with it and >= 18 of 30 bars' delta
      with it; entry 12:00; stop beyond the 11:00-11:55 swing. CAP 120.                                     twin TP
  AC  afternoon trend: 13:55 close in the outer third and beyond the 11:55 close; flow = session CVD and 12:00-13:55 CVD with
      it; entry 14:00; stop beyond the 13:00-13:55 swing. CAP 80.                                          twin AP
  VW  VWAP pullback: 12 closes on one side of session VWAP, then a bar 10:30-13:55 touches VWAP and closes on the trend side;
      flow = session CVD and that bar's delta with the trend; stop beyond that bar. CAP 80.                twin VP

Verdict (frozen before the year): sessions outside SAMPLE; weak < MIN_OOS trades; PASS when PF >= 1.3, net > 0, each 2026 half
with >= 5 trades net >= 0, and mean R > the twin's on the same sessions; else FAIL.

    python -X utf8 -m engine.of_cont <days_dir>          # the whole pack on a summary folder (prints JSON)
"""
from __future__ import annotations

import random

import numpy as np

from . import of_candidates as C

TICK = C.TICK
CANDS = ("IB", "SG", "OD", "TD", "AC", "VW")
TWIN = {"IB": "IP", "SG": "SP", "OD": "OP", "TD": "TP", "AC": "AP", "VW": "VP"}
NAMES = CANDS + tuple(TWIN[k] for k in CANDS)
CAPS = {"IB": 80.0, "SG": 80.0, "OD": 120.0, "TD": 120.0, "AC": 80.0, "VW": 80.0}
SAMPLE = C.SAMPLE                                   # 2026-09-27..11-26: in-sample forever
MIN_OOS, MIN_PF = 30, 1.3
HALVES = (("h1_2026", "2026-01-01", "2026-06-30"), ("h2_2026", "2026-07-01", "2026-12-31"))
DRAWS = 2000
V = 1


def _sg(x) -> int:
    return 1 if x > 0 else -1 if x < 0 else 0


# ------------------------------------------------------------------------------------------------ events
def ev_ib(s):
    o, h, l, c, D, hm = s["o"], s["h"], s["l"], s["c"], s["delta"], s["hm"]
    if len(o) <= 13 or hm[11] != 1025:
        return None
    ibh, ibl = float(h[:12].max()), float(l[:12].min())
    for j in range(12, len(o) - 1):
        if not (1030 <= hm[j] <= 1455):
            continue
        d = 1 if c[j] > ibh else -1 if c[j] < ibl else 0
        if not d:
            continue
        flow = D[j] * d > 0 and abs(D[j]) >= float(np.percentile(np.abs(D[:j]), 80))
        return dict(j=j, d=d, stop=(float(l[j]) - TICK) if d > 0 else (float(h[j]) + TICK), flow=bool(flow))
    return None


def ev_sg(s):
    o, h, l, c, D, hm = s["o"], s["h"], s["l"], s["c"], s["delta"], s["hm"]
    best = None
    for nm in ("onh", "onl", "pdh", "pdl"):
        lv = s["lv"].get(nm)
        if lv is None:
            continue
        hi = nm in ("onh", "pdh")
        for m in range(1, len(o) - 1):
            if hm[m] < 935 or hm[m] > 1455:
                continue
            crossed = (h[m] > lv and h[:m].max() <= lv) if hi else (l[m] < lv and l[:m].min() >= lv)
            if not crossed:
                continue
            for j in range(m, min(m + 3, len(o) - 1)):
                if hm[j] > 1455:
                    break
                if (c[j] > lv) if hi else (c[j] < lv):
                    if best is None or j < best["j"]:
                        d = 1 if hi else -1
                        flow = D[j] * d > 0 and float(D[m:j + 1].sum()) * d > 0
                        stop = (float(l[m:j + 1].min()) - TICK) if d > 0 else (float(h[m:j + 1].max()) + TICK)
                        best = dict(j=j, d=d, stop=stop, flow=bool(flow), level=nm)
                    break
            break                                    # the first cross of this level only
    return best


def ev_od(s):
    o, h, l, c, D, hm = s["o"], s["h"], s["l"], s["c"], s["delta"], s["hm"]
    pdh, pdl = s["lv"].get("pdh"), s["lv"].get("pdl")
    if len(o) <= 8 or hm[5] != 955 or pdh is None or pdl is None:
        return None
    mv = float(c[5] - o[0])
    d = _sg(mv)
    if not d or abs(mv) < 0.15 * (pdh - pdl):
        return None
    far = float(l[:6].min()) if d > 0 else float(h[:6].max())       # the drive's opposite extreme
    p = None
    for k in range(6, len(o) - 1):
        if hm[k] > 1155:
            return None
        if (l[k] < far) if d > 0 else (h[k] > far):
            return None
        if p is None:
            if (c[k] - o[k]) * d < 0:
                p = k
            continue
        if (c[k] > h[k - 1]) if d > 0 else (c[k] < l[k - 1]):
            cvd = float(D[:6].sum())
            pull = float(D[p:k].sum()) * d                           # < 0 = counter flow in the pullback
            flow = cvd * d > 0 and -pull < 0.5 * abs(cvd) and D[k] * d > 0
            stop = (float(l[6:k + 1].min()) - TICK) if d > 0 else (float(h[6:k + 1].max()) + TICK)
            return dict(j=k, d=d, stop=stop, flow=bool(flow))
    return None


def _outer(c, H, L, d, q) -> bool:
    if H <= L:
        return False
    x = (c - L) / (H - L)
    return x >= 1 - q if d > 0 else x <= q


def ev_td(s):
    o, h, l, c, D, hm = s["o"], s["h"], s["l"], s["c"], s["delta"], s["hm"]
    if len(o) <= 31 or hm[29] != 1155:
        return None
    d = _sg(float(c[29] - o[0]))
    if not d or not _outer(float(c[29]), float(h[:30].max()), float(l[:30].min()), d, 0.25):
        return None
    flow = float(D[:30].sum()) * d > 0 and int(((D[:30] * d) > 0).sum()) >= 18
    stop = (float(l[18:30].min()) - TICK) if d > 0 else (float(h[18:30].max()) + TICK)
    return dict(j=29, d=d, stop=stop, flow=bool(flow))


def ev_ac(s):
    o, h, l, c, D, hm = s["o"], s["h"], s["l"], s["c"], s["delta"], s["hm"]
    if len(o) <= 55 or hm[29] != 1155 or hm[53] != 1355:
        return None
    d = _sg(float(c[53] - o[0]))
    if not d or not _outer(float(c[53]), float(h[:54].max()), float(l[:54].min()), d, 1 / 3) or (c[53] - c[29]) * d <= 0:
        return None
    flow = float(D[:54].sum()) * d > 0 and float(D[30:54].sum()) * d > 0
    stop = (float(l[42:54].min()) - TICK) if d > 0 else (float(h[42:54].max()) + TICK)
    return dict(j=53, d=d, stop=stop, flow=bool(flow))


def ev_vw(s):
    o, h, l, c, D, hm, v = s["o"], s["h"], s["l"], s["c"], s["delta"], s["hm"], s["vol"]
    tp = (h + l + c) / 3.0
    cv = np.cumsum(v)
    vw = np.where(cv > 0, np.cumsum(tp * v) / np.where(cv > 0, cv, 1), tp)
    for j in range(12, len(o) - 1):
        if not (1030 <= hm[j] <= 1355):
            continue
        side = c[j - 12:j] - vw[j - 12:j]
        d = 1 if (side > 0).all() else -1 if (side < 0).all() else 0
        if not d:
            continue
        if (l[j] <= vw[j] < c[j]) if d > 0 else (h[j] >= vw[j] > c[j]):
            flow = float(D[:j + 1].sum()) * d > 0 and D[j] * d > 0
            return dict(j=j, d=d, stop=(float(l[j]) - TICK) if d > 0 else (float(h[j]) + TICK), flow=bool(flow))
    return None


EVENTS = {"IB": ev_ib, "SG": ev_sg, "OD": ev_od, "TD": ev_td, "AC": ev_ac, "VW": ev_vw}


def day(s: dict) -> dict:
    """One session -> {name: trade dict or None} for every candidate and twin (candidate = twin's trade when the flow agreed)."""
    out = {}
    for k in CANDS:
        e = EVENTS[k](s)
        t = C.trade(s, e["j"] + 1, e["d"], e["stop"], CAPS[k], TWIN[k]) if e else None
        out[TWIN[k]] = t
        out[k] = dict(t, c=k) if (t and e["flow"]) else None
    return out


# ------------------------------------------------------------------------------------------------ verdicts
def stats(tr: list, n_sessions: int) -> dict:
    st = C.stats(tr, n_sessions)
    if tr:
        st["win"] = round(sum(1 for t in tr if t["usd"] > 0) / len(tr), 3)
    return st


def placebo(cand: list, twin: list, draws: int = DRAWS, seed: int = 7):
    """Share of random same-size subsets of the twin's R with mean >= the candidate's (does flow pick better than a coin)."""
    if not cand or len(twin) <= len(cand):
        return None
    m = sum(cand) / len(cand)
    rng = random.Random(seed)
    hit = sum(1 for _ in range(draws) if sum(rng.sample(twin, len(cand))) / len(cand) >= m - 1e-12)
    return round(hit / draws, 3)


def _halves(tr):
    return {k: stats([t for t in tr if lo <= t["date"] <= hi], 1) for k, lo, hi in HALVES}


def verdict(days: dict, k: str) -> dict:
    """days = {date: day(s) entry (+ "ses": 1)}. The frozen verdict for candidate k, plus its twin and the flow-against trades."""
    dates = sorted(d for d, e in days.items() if e.get("ses", 1))
    oos = [d for d in dates if not (SAMPLE[0] <= d <= SAMPLE[1])]
    tw = TWIN[k]
    tr = [days[d][k] for d in oos if days[d].get(k)]
    twr = [days[d][tw] for d in oos if days[d].get(tw)]
    ag = [days[d][tw] for d in oos if days[d].get(tw) and not days[d].get(k)]
    st, tst = stats(tr, len(oos)), stats(twr, len(oos))
    out = {"all": stats([days[d][k] for d in dates if days[d].get(k)], len(dates)),
           "twin_all": stats([days[d][tw] for d in dates if days[d].get(tw)], len(dates)),
           "oos": st, "halves": _halves(tr), "twin": tst, "against": stats(ag, len(oos)),
           "placebo_p": placebo([t["R"] for t in tr], [t["R"] for t in twr])}
    beat = (st["mean_R"] if st["mean_R"] is not None else -9) > (tst["mean_R"] if tst["mean_R"] is not None else -9)
    out["beats_twin"] = bool(st["n"] and beat)
    if st["n"] < MIN_OOS:
        out["verdict"] = "weak"
    else:
        ok = (st["pf"] or 0) >= MIN_PF and st["net"] > 0 and all(h["n"] < 5 or h["net"] >= 0 for h in out["halves"].values())
        out["verdict"] = "pass" if ok and beat else "fail"
    return out


def evaluate(days: dict) -> dict:
    dates = sorted(d for d, e in days.items() if e.get("ses", 1))
    out = {"v": V, "sessions": len(dates), "first": dates[0] if dates else None, "last": dates[-1] if dates else None,
           "oos_sessions": sum(1 for d in dates if not (SAMPLE[0] <= d <= SAMPLE[1]))}
    for k in CANDS:
        out[k] = verdict(days, k)
    return out


def run(days_dir: str) -> dict:
    """The whole pack on a summary folder (no cache): cloud / tests."""
    B = C.load_bars(days_dir)
    if B is None:
        return {"error": f"no order-flow days in {days_dir}"}
    return evaluate({s["date"]: day(s) for s in C.sessions(B)})


if __name__ == "__main__":
    import json
    import sys
    print(json.dumps(run(sys.argv[1]), indent=1, default=str))
