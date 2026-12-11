"""POSEIDON's eval rules LIVE (w1211 of-live 2026-12-11): HC (first-hour CVD continuation) first, DF (delta flip after a sweep)
second, decided bar by bar from the live 5m order-flow summary. READ-ONLY + PURE: it decides, it never routes, sizes or arms.

The rules are engine/of_candidates.py (FROZEN, the PC's full-year test: HC 96 trades PF 1.22 +$1,973 / micro, both 2026 halves
positive; DF 69 PF 1.44 +$1,650, halves + / -). This file mirrors of_candidates.signal's FIRST EVENT of the day without the risk
filter (the risk filter needs the live entry price), and tests/test_of_hc.py proves bar for bar on the 53 real tick days that
first_event + of_candidates.trade == of_candidates.signal (same day, side, entry bar, stop). A change to the rule = a new
pre-registration, never an edit here.

Live: after every 5m bar close k, decide(s, k) says whether the rule's first event of the day completes AT bar k (entry at the
open of bar k + 1). One trade a day across both rules, the first event to come (HC wins a tie); RESULT.md says how this reads the
DESIGN's "HC first, DF only if HC did not trade" (a DF before 10:30 is taken, then HC that day is not).

    session(frames, day)  -> the of_candidates session dict for `day` (partial: the bars closed so far) or None
    first_event(name, s)  -> (entry_index, dir, stop) of the day's first event, or None (no risk filter)
    decide(name, s, k, entry_px) -> {"rule", "d", "stop", "entry", "risk_pts", "target", "entry_i"} | {"skip": why} | None
"""
from __future__ import annotations

from . import of_candidates as C

TICK = C.TICK
RULES = ("HC", "DF")
RR = 2.0


def session(frames: list, day: str) -> dict | None:
    """frames = 5m summary bar frames (engine/ofsum columns t o h l c vol buy sell b20), any order, earlier days included for
    PDH / PDL / the overnight range. Returns the session dict of_candidates.sessions builds for `day`, from the RTH bars present
    (no 40-bar minimum: live it is partial), with the SAME levels (prior full RTH session = the last weekday session with >= 40
    bars before it; overnight = the 15.5 h before its 09:30 bar)."""
    import pandas as pd
    fr = [f[[c for c in ("t", "o", "h", "l", "c", "vol", "buy", "sell", "b20") if c in f.columns]] for f in frames
          if f is not None and len(f)]
    if not fr:
        return None
    B = pd.concat(fr, ignore_index=True).drop_duplicates("t").sort_values("t").reset_index(drop=True)
    if "b20" not in B.columns:
        B["b20"] = 0
    B["b20"] = pd.to_numeric(B["b20"], errors="coerce").fillna(0)
    et = pd.to_datetime(B.t, unit="s", utc=True).dt.tz_convert("America/New_York")
    B["date"], B["hm"], B["wd"] = et.dt.strftime("%Y-%m-%d"), et.dt.hour * 100 + et.dt.minute, et.dt.weekday
    B["delta"] = B.buy - B.sell
    rth = B[(B.wd < 5) & (B.hm >= 930) & (B.hm <= 1555)]
    g = rth[rth.date == day]
    if not len(g) or int(g.hm.values[0]) != 930:
        return None
    prev = None
    for d, gp in rth[rth.date < day].groupby("date"):
        if len(gp) >= 40:
            prev = gp
    t0 = int(g.t.values[0])
    on = B[(B.t < t0) & (B.t >= t0 - int(15.5 * 3600))]
    s = {k: g[k].values.astype(float) for k in ("o", "h", "l", "c", "vol", "delta", "b20")}
    s.update(date=day, hm=g.hm.values.astype(int), rh=float(g.h.max()), rl=float(g.l.min()),
             lv={"onh": float(on.h.max()) if len(on) else None, "onl": float(on.l.min()) if len(on) else None,
                 "pdh": float(prev.h.max()) if prev is not None else None,
                 "pdl": float(prev.l.min()) if prev is not None else None})
    return s


def first_event(name: str, s: dict):
    """(entry bar index j, dir, stop) of the day's first event for HC / DF (= of_candidates.signal before trade()), or None.
    Uses only bars < j (j itself is the entry bar; its open is the entry). Mirror of of_candidates.signal, FROZEN with it."""
    o, h, l, c, D, hm = s["o"], s["h"], s["l"], s["c"], s["delta"], s["hm"]
    if name in ("HC", "HP"):
        if len(o) < 12 or hm[11] != 1025:
            return None
        px, cv = c[11] - o[0], D[:12].sum()
        if px == 0 or (name == "HC" and not (cv != 0 and (cv > 0) == (px > 0))):
            return None
        d = 1 if px > 0 else -1
        return 12, d, float((l[:12].min() - TICK) if d > 0 else (h[:12].max() + TICK))
    if name != "DF":
        raise ValueError(name)
    for j in range(1, len(o)):                       # of_candidates scans j < len(o) - 1: the entry bar j + 1 must exist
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
                if ((c[j] < lv) if hi else (c[j] > lv)) and D[j] * d > 0:
                    ext = h[m:j + 1].max() if d < 0 else l[m:j + 1].min()
                    return j + 1, d, float((ext + TICK) if d < 0 else (ext - TICK))
    return None


def decide(name: str, s: dict, k: int, entry_px: float) -> dict | None:
    """The rule's decision right after bar k closed (s holds bars 0..k): None = no event completes at bar k (none yet, or the
    day's first event was earlier); {"skip": why} = the event is now but the risk is outside 3..CAP points (the day is done for
    this rule, as in the backtest); else the trade at entry_px (the open of bar k + 1)."""
    if s is None or len(s["o"]) != k + 1:
        return None
    ev = first_event(name, s)
    if ev is None or ev[0] != k + 1:
        return None
    _, d, stop = ev
    risk = (float(entry_px) - stop) * d
    cap = C.CAPS[name]
    if not (3 <= risk <= cap):
        return {"skip": f"{name}: stop {risk:.1f} pts away (rule: 3-{cap:.0f})", "rule": name, "d": d}
    return {"rule": name, "d": d, "stop": round(stop, 2), "entry": float(entry_px), "risk_pts": round(risk, 2),
            "target": round(float(entry_px) + d * RR * risk, 2), "entry_i": k + 1}


def day_pick(s: dict, k: int, entry_px: float, done: set) -> dict | None:
    """One trade a day across the rules: the first rule (in RULES order, so HC wins a tie at the same bar) whose event completes
    at bar k and that is not in `done` (rules already decided today; "<rule>+" = that rule TRADED). The first event to come
    trades (a DF before 10:30 takes the day; an HC risk-skip leaves the day to DF); a later event is {"skip": ...} with why."""
    for nm in RULES:
        if nm in done:
            continue
        r = decide(nm, s, k, entry_px)
        if r is None:
            continue
        traded = sorted(x[:-1] for x in done if x.endswith("+"))
        if traded:
            return {"skip": f"{nm}: {traded[0]} already traded today (one trade a day)", "rule": nm, "d": r.get("d")}
        return r
    return None
