"""THE BOT'S MOCK-UPS ON THE CHART (chart wave 2026-12-25, docs/CHART_1225.md lane plan): what ATLAS's real rules saw, bar by bar,
for every recorded session the replay can show, and what they would do IF in the next one. READ ONLY: a drawing, never an order.

    python -X utf8 tools/mockups_build.py                 # -> tools/web_public/nq/mockups.json (nightly, about a minute)
    python -X utf8 tools/mockups_build.py --day 2026-12-22 --print

The rules are the engine's own: engine/second.py's config (second_model.json) run through tools/second_sr.py, second_md.py and
second_ema.py. Signals, fills, targets and exits all come from those functions; this file only writes down WHEN each thing was known.
A step's "t" is the moment it could be known (a bar's close; +1 s = the next bar's open), so a page playing the day back to time T shows
the steps with t <= T and never the future (tests/test_mockups.py cuts the data and compares).

The file (words live once, in "say"; tools/web_public/nq/planner_core.js turns a step into the brief's mock shape and a sentence):
  days[day].mock[]  {id, bot, kind sr|macd|ema, side, name, px, steps: [{t, s state, c code, e entry, st stop, tg target, risk $, win $,
                     usd (at the end), px, by}]}      $ = ONE micro, costs in ($1.90 + 1 tick a market fill, as the backtest)
  days[day].levels  the S/R member's levels: {id, name, px, k known from, tk first swept}
  hist / hist0      each kind's record with costs (hist = to the last session; hist0 = to the day before the first replay day)
  next              the next session: ctx (what the live planner needs from long history) + 2-3 scenarios
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import logging
import math
import os
import statistics
import sys
import time
from zoneinfo import ZoneInfo

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)
NY = ZoneInfo("America/New_York")
OUT = os.path.join(ROOT, "tools", "web_public", "nq", "mockups.json")
PV, COMM, TICK = 2.0, 1.90, 0.25
MAXR = 80.0                       # every member's widest stop (points)
KEYS = (("ema", "ema_lon_vix"), ("macd", "macd_sweep"), ("sr", "sr_nyreclaim"))     # the pool's order on one bar (tools/atlas.py)
MAX_KB = 148
POOL_MAX = 2                      # engine/account_b.MAX_PER_DAY
NEAR, FAR, SHOW = 1.0, 1.5, 3.0   # drawing only: "close" within 1 ATR of the level, back to "waiting" past 1.5, shown within 3
TYP_N = 40                        # the usual stop of a setup that has not happened yet = the median of the kind's last 40 trades
KIND = {"sr": "New York turn-back", "macd": "Fading push", "ema": "London pullback"}
HOURS = {"sr": "9:30 AM to noon ET", "macd": "2 to 5 AM and 9:30 to 11 AM ET", "ema": "3 to 9:30 AM ET, not Mondays"}

NAMES = {"pdh": "{prev}'s high", "pdl": "{prev}'s low", "onh": "the overnight high", "onl": "the overnight low", "ash": "the Asia high",
         "asl": "the Asia low", "loh": "the London high", "lol": "the London low", "orh": "the first half hour's high",
         "orl": "the first half hour's low", "pwh": "last week's high", "pwl": "last week's low", "pmh": "last month's high",
         "pml": "last month's low", "asia_h": "the evening high", "asia_l": "the evening low", "lon_h": "the London high", "lon_l": "the London low",
         "ny_h": "the morning high", "ny_l": "the morning low", "pre_h": "the pre-market high", "pre_l": "the pre-market low",
         "bu_h": "two equal highs", "bu_l": "two equal lows", "nwog": "the weekend gap", "ndog": "the overnight gap", "e50": "its 4-hour average"}

_IF = {"sr": "NQ {dips} {px} ({name}) and closes back {over} it, ATLAS would {buy} near {e}",
       "macd": "NQ {dips} {px} ({name}), then turns back with the push fading, ATLAS would {buy} near {e}",
       "ema": "NQ {eases} to about {px} ({name}), takes out a recent {low} and turns back {up}, ATLAS would {buy} near {e}"}
SAY = {
    "sr.wait": "About ${risk} at risk for ${win}: if " + _IF["sr"] + ".",
    "sr.near": "About ${risk} at risk for ${win}. Close now: if " + _IF["sr"] + ".",
    "macd.wait": "About ${risk} at risk for ${win}: if " + _IF["macd"] + ".",
    "ema.wait": "About ${risk} at risk for ${win}: if " + _IF["ema"] + ".",
    "ema.touch": "About ${risk} at risk for ${win}. Close now: NQ is back at {px} ({name}). If it takes out a recent {low} and a 5-minute bar closes back {over} {e}, ATLAS would {buy}.",
    "sr.swept": "At least ${risk} at risk, the goal is about twice that: NQ {dipped} {px} ({name}). If a 5-minute bar closes back {over} it by {by}, ATLAS would {buy} near {e}.",
    "macd.swept": "About ${risk} at risk for ${win}: NQ {dipped} {px} ({name}). If a 5-minute bar closes back {over} {e} by {by} and the push was fading, ATLAS would {buy}.",
    "nogoal": "No trade as it stands: the goal is too close for the risk.",
    "deep": "No trade as it stands: the {dip} is too deep. 1 contract would risk ${risk}, the limit is ${max}.",
    "signal": "${risk} at risk for ${win}: the turn back is there. ATLAS would {buy} at the next price, near {e}.",
    "on": "${risk} at risk for ${win}: ATLAS would have {bought} at {e}. Out at {st} if wrong, goal {tg}.",
    "be": "Risk about $0 now: price went far enough, so ATLAS would move its exit to {st}. Goal still {tg}.",
    "won.target": "+${usd}: NQ reached the goal at {x}.",
    "won.stop": "+${usd}: out at {x}.",
    "won.be": "About even: NQ came back to the entry, out at {x}.",
    "won.time": "+${usd}: no follow-through after 15 minutes, out at {x}.",
    "won.flat": "+${usd}: closed at the end of the day at {x}.",
    "lost.stop": "-${usd}: NQ hit the exit at {x}.",
    "lost.be": "About even: NQ came back to the entry, out at {x}.",
    "lost.time": "-${usd}: no follow-through after 15 minutes, out early at {x}.",
    "lost.flat": "-${usd}: closed at the end of the day at {x}.",
    "no.turn": "No trade: NQ went through {name} and did not turn back in time.",
    "no.body": "No trade: it turned back, but the bar was too weak.",
    "no.idm": "No trade: it turned back, but no smaller {low} was taken out first.",
    "no.div": "No trade: it turned back, but the push was not fading.",
    "no.sweep": "No trade: it turned back without taking out a recent {low}.",
    "no.wide": "No trade: the {dip} was too deep. 1 contract would risk ${risk}, the limit is ${max}.",
    "no.thin": "No trade: the stop would be too tight, only {pts} points away.",
    "no.goal": "No trade: the goal was too close for a risk of ${risk}.",
    "no.hours": "No trade: ATLAS's hours for this setup ended.",
    "no.one": "No trade: ATLAS already took this kind of setup today (one a day).",
    "no.busy": "No trade: ATLAS was already in a trade.",
    "no.two": "No trade: ATLAS already had its two trades that day.",
    "no.trend": "No trade: the trend no longer points one way.",
    "no.side": "No trade: price moved to the other side of {name}.",
}


# ------------------------------------------------------------------------------------------------ small helpers
def r2(x):
    v = math.floor(float(x) * 100 + 0.5 + 1e-6) / 100
    return int(v) if v == int(v) else v


def usd0(x):
    return int(math.floor(float(x) + 0.5))


def risk_usd(pts):
    """One micro's full stop-out: the distance, 1 tick of slippage on the stop, $1.90 costs."""
    return usd0((pts + TICK) * PV + COMM)


def win_usd(pts):
    return usd0(pts * PV - COMM)


def et(t):
    return dt.datetime.fromtimestamp(int(t), NY)


def name_of(code, prev):
    for a in ("asia", "lon", "ny"):                       # the many session boxes of one kind share a name
        if code.startswith(a) and code[-2:] in ("_h", "_l"):
            code = a + code[-2:]
    return NAMES.get(code, "a level").replace("{prev}", prev)


def plan(dr, e, stop, tg):
    """The numbers of a step: entry, stop, target, $ at risk and $ goal for one micro."""
    risk = (e - stop) * dr
    out = {"e": r2(e), "st": r2(stop), "tg": None if tg is None else r2(tg), "risk": risk_usd(risk)}
    out["win"] = None if tg is None else win_usd((tg - e) * dr)
    return out


def band(dr, e, stop, vix):
    """The VIX-band target (second_ema / second_md): the 18:00 open +/- one VIX day move, at least 1.5R away, banked at 8R."""
    risk = (e - stop) * dr
    if vix is None or risk <= 0:
        return None
    dist = (vix[0] + dr * vix[1] - e) * dr
    return None if dist < 1.5 * risk else e + dr * min(dist, 8.0 * risk)


def code_of(code, p):
    """A plan the rules would refuse as it stands says so: too deep (over 80 points) or the goal too close."""
    return "deep" if p["risk"] > risk_usd(MAXR) else "nogoal" if p["tg"] is None else code


class Mock:
    def __init__(self, kind, dr, name, px, prio=0):
        self.kind, self.dr, self.name, self.px, self.steps, self.done, self.held, self.prio = kind, dr, name, px, [], False, False, prio

    def step(self, t, s, c, **kw):
        x = {"t": int(t), "s": s, "c": c, **{k: v for k, v in kw.items() if v is not None}}
        if self.steps and self.steps[-1]["t"] == x["t"]:
            self.steps[-1] = x
        else:
            self.steps.append(x)
        if s in ("won", "lost", "cancelled"):
            self.done = True

    def no(self, t, why, **kw):
        if not self.done:
            self.step(t, "cancelled", "no." + why, **kw)


def end_step(m, t, how, e, x, dr):
    x = r2(x)
    usd = r2((x - r2(e)) * dr * PV - COMM)
    s = "won" if usd > 0 else "lost"
    m.step(t, s, f"{s}.{how}", x=x, usd=usd)


def trade_steps(m, T, tr, tg, be=None):
    """entry (+1 s), the stop moved to even (when the rule has it), the exit. tr = {"e", "stop", "exit", "exit_t", "how"} (exit None = open)."""
    p = plan(m.dr, tr["e"], tr["stop"], tg)
    m.held = True                                                         # in a trade: only its own exit ends it
    m.step(T + 1, "on", "on", **p)
    if be:
        m.step(be[0], "on", "be", **{**p, "st": r2(be[1]), "risk": 0})
    if tr.get("exit") is not None:
        end_step(m, tr["exit_t"], tr["how"], tr["e"], tr["exit"], m.dr)


# ------------------------------------------------------------------------------------------------ S/R: New York sweep and reclaim
def sr_day(SR, d, key, s, typ, prev, second):
    a, b = next((a, b) for q, a, b in d["sess"] if q == s)
    b = min(b, d["n"])
    w0, w1 = SR.WINDOWS[key["win"]]
    scan = second.sr_scan(SR, d, key, s)
    frs = [fr for _, _, fr in SR.levels(d, SR.LV_SETS[key["lv"]]).get(s) or []]
    at = {rec["name"]: rec["px"] for rec in scan}
    picks = {(int(x["sig"]), at[x["nm"]]): (x, r) for x, r in SR.run_key(key) if x["s"] == s}
    levels, M, live = [], [], {}
    for rec, fr in zip(scan, frs):
        lv = {"id": rec["name"], "name": name_of(rec["name"], prev), "px": rec["px"]}
        if rec["known"]:
            lv["k"] = int(rec["known_t"])
            if rec.get("swept_t"):
                lv["tk"] = int(rec["swept_t"]) + 300
            levels.append(lv)
    took = False
    for i in range(a, b):
        T, nm = int(d["t"][i]) + 300, int(d["mod"][i]) + 5
        if nm >= 1080 or nm < w0 - 30:
            continue
        c, atr = float(d["c"][i]), float(d["atr"][i])
        in_hours = w0 <= nm < w1
        for q, (rec, fr) in enumerate(zip(scan, frs)):
            m = live.get(q)
            if m is not None and (m.done or m.held):
                continue
            if d["rel"][i] < fr:
                continue
            p = float(rec["px"])
            sw = rec.get("swept_t")
            if nm >= w1 or took is True:
                if m is not None:
                    m.no(T, "one" if took is True else "hours")
                continue
            if sw is None or sw > d["t"][i]:                              # not swept yet
                dr = 1 if c > p else -1 if c < p else 0
                if m is not None and dr != m.dr:
                    m.no(T, "side"); continue
                far = abs(c - p) / atr if atr > 0 else 99.0
                if dr == 0 or (m is None and far > SHOW):
                    continue
                if m is None:
                    if any(x.px == p and x.dr == dr for x in M):          # two levels at one price = one plan
                        continue
                    m = live[q] = Mock("sr", dr, name_of(rec["name"], prev), p); M.append(m)
                was = m.steps[-1]["c"] if m.steps else None
                now = "near" if far <= NEAR or (was == "sr.near" and far <= FAR) else "wait"
                if was != "sr." + now:
                    m.step(T, "close" if now == "near" else "waiting", "sr." + now, **plan(dr, p, p - dr * typ, p + dr * 2 * typ))
                continue
            dr = rec["dir"]
            jj = int(d["t"].searchsorted(sw))
            if rec.get("sig") is not None and rec["sig"] < i:
                continue                                                  # resolved on an earlier bar
            if rec.get("sig") is None and i >= jj + key["W"]:
                continue
            if m is None:
                if not in_hours and rec.get("sig") == i:
                    continue                                              # turned back before the hours: used up, never drawn
                if any(x.px == p and x.dr == dr for x in M):
                    continue
                m = Mock("sr", dr, name_of(rec["name"], prev), p); live[q] = m; M.append(m)
            if m.dr != dr:
                m.no(T, "side"); continue
            seg = slice(jj, i + 1)
            ext = float(d["l"][seg].min()) if dr > 0 else float(d["h"][seg].max())
            stop = ext - dr * TICK
            if rec.get("sig") == i:                                       # the close back over the level
                if not rec["body_ok"]:
                    m.no(T, "body"); continue
                if not rec["idm_ok"]:
                    m.no(T, "idm"); continue
                if not in_hours:
                    m.no(T, "hours"); continue
                p0 = plan(dr, c, stop, c + dr * 2 * (c - stop) * dr)
                m.step(T, "close", code_of("signal", p0), **p0)
                if i + 1 >= b:
                    if i + 1 < d["n"]:
                        m.no(T + 1, "hours")
                    continue
                e = float(d["o"][i + 1]) + dr * TICK
                risk = (e - stop) * dr
                pk = picks.get((i, rec["px"]))
                if pk is None:
                    if risk > MAXR or risk < 6:
                        m.no(T + 1, "wide" if risk > MAXR else "thin", risk=risk_usd(risk), pts=r2(risk))
                    else:
                        m.no(T + 1, "one")
                    continue
                x, r = pk
                k = x["k0"] + r[1]
                kind = r[2]
                op = kind.startswith("OPEN")
                tr = {"e": e, "stop": stop, "exit": None if op else dr * (x["e"] + r[0]), "exit_t": int(d["t"][k]) + (1 if kind == "T15" else 300),
                      "how": {"TARGET": "target", "STOP": "stop", "T15": "time", "FLAT": "flat", "BE": "be"}.get(kind)}
                trade_steps(m, T, tr, e + dr * 2 * risk)
                took = "now"
                continue
            if i == jj + key["W"] - 1 or d["rel"][i] >= 1315:
                m.no(T, "turn"); continue
            e = p + dr * TICK
            if m.steps and m.steps[-1]["c"] in ("sr.swept", "deep") and m.steps[-1]["st"] == r2(stop):
                continue
            p0 = plan(dr, e, stop, e + dr * 2 * (e - stop) * dr)
            m.step(T, "close", code_of("sr.swept", p0), by=int(d["t"][i]) + 300 * (jj + key["W"] - i), **p0)
        if took == "now":                                                 # one a day: the other plans end when this one is taken
            took = True
            for m in M:
                if not m.done and not any(z["s"] == "on" for z in m.steps):
                    m.no(T + 1, "one")
    return M, levels


# ------------------------------------------------------------------------------------------------ MACD: a fading push at a sweep
class Md:
    """The member's candidates, outcomes and picks on one frame (engine/second._md_run's own calls)."""

    def __init__(self, w, one, cfg):
        from engine import lit as L
        from engine import lit_live
        from engine.data import from_frame
        from tools import second_md as SM
        self.SM, self.cfg = SM, cfg
        w5 = lit_live._clean5(w)
        M = L.Market(bars=from_frame("NQ", "5m", w5))
        B1 = "none"
        if one is not None and len(one):
            src = lit_live.feed_1m(one, int(w5["time"].min()))
            if src is not None and len(src):
                B1 = L.bars_1m(M, src=src, tol=lit_live.LIVE_TOL_1M)
        self.X = X = SM.Ctx(M, B1)
        self.C = SM.md_cands(X, **cfg["gen"])
        self.O = [SM.sim_x(X, z, cfg["sim"], live=True) for z in self.C]
        F = cfg["flt"]
        self.T = SM.greedy(X, self.C, self.O, F["kz"], F["maxpd"], SM.md_filter(F))
        self.pick = {(z["j"], z["dir"]): (z, r) for z, r in self.T}
        self.by = {(z["j"], z["dir"]): z for z in self.C}
        self.ev = SM.sweep_events(X, SM.LV[cfg["gen"]["lv"]])


def md_day(D, day, prev, vix):
    X, SM, F = D.X, D.SM, D.cfg["flt"]
    if day not in X.dates:
        return []
    k = X.dates.index(day)
    _, a, b = X.M.days[k]
    names = {}
    for side, px, ki, nm, cls in X.M.levels(k):
        names.setdefault((1 if side == "low" else -1, float(px)), nm)
    evs = {}
    for i, dr, px in D.ev:
        if a <= i < b:
            evs.setdefault(i, []).append((dr, float(px)))
    W, M = 24, []
    act = {1: [], -1: []}
    shown = {1: None, -1: None}
    took = False
    for j in range(a, b):
        T, nm = int(X.t[j]) + 300, int(X.mod[j]) + 5
        if 930 <= X.mod[j] < 1080:
            break
        hours = SM.in_kz(nm % 1440, F["kz"])
        for dr in (1, -1):
            for q, px in evs.get(j, ()):
                if q == dr:
                    act[dr].append({"i": j, "px": px, "ext": float(X.l[j] if dr > 0 else X.h[j]), "x": j})
            turned, late, stay = False, False, []
            for g in act[dr]:
                v = float(X.l[j] if dr > 0 else X.h[j])
                if (v - g["ext"]) * dr < 0:
                    g["ext"], g["x"] = v, j
                lev = SM.cisd_level(X.c, X.o, g["x"], dr) if j != g["x"] else None
                if lev is not None and (X.c[j] - lev) * dr > 0:
                    turned = True
                elif j >= g["i"] + W - 1:
                    late = True
                else:
                    stay.append(g)
            act[dr] = stay
            m = shown[dr]
            if took or not hours:
                if m is not None:
                    m.no(T, "one" if took else "hours"); shown[dr] = None
                continue
            z = D.by.get((j, dr)) if turned else None
            if z is not None and z["f"]["depth"] >= F["depth"]:
                if m is None:
                    m = Mock("macd", dr, name_of(names.get((dr, z["level"]), ""), prev), z["level"]); M.append(m)
                shown[dr] = None
                stop, c = z["stops"]["ext"], float(X.c[j])
                p0 = plan(dr, c, stop, band(dr, c, stop, vix))
                m.step(T, "close", code_of("signal", p0), **p0)
                if j + 1 >= b:
                    if j + 1 < X.n:
                        m.no(T + 1, "hours")
                    continue
                e = float(X.Xo[int(X.x_of5[j + 1])]) + dr * TICK
                risk = (e - stop) * dr
                pk = D.pick.get((j, dr))
                if pk is None:
                    if risk > MAXR or risk < 6:
                        m.no(T + 1, "wide" if risk > MAXR else "thin", risk=risk_usd(risk), pts=r2(risk))
                    elif band(dr, e, stop, vix) is None:
                        m.no(T + 1, "goal", risk=risk_usd(risk))
                    else:
                        m.no(T + 1, "one")
                    continue
                r = pk[1]
                kind = r["kind"]
                x1 = r["x1"]
                tr = {"e": e, "stop": stop, "exit": None if kind == "OPEN" else r["ex"],
                      "exit_t": int(X.Xt[x1]) + 1 if kind == "cut" else int(X.Xe[x1]), "how": {"cut": "time"}.get(kind, kind)}
                trade_steps(m, T, tr, r["tp"])
                took = True
                o = shown[-dr]
                if o is not None:
                    o.no(T + 1, "one"); shown[-dr] = None
                continue
            if m is not None and not stay:
                m.no(T, "div" if turned else "turn"); shown[dr] = None
                continue
            if not stay:
                continue
            g = stay[0]
            if (g["px"] - g["ext"]) * dr < F["depth"] * float(X.atr[g["i"]]):
                continue
            if m is None:
                m = shown[dr] = Mock("macd", dr, name_of(names.get((dr, g["px"]), ""), prev), g["px"]); M.append(m)
            stop = g["ext"] - dr * TICK                                    # it turns back when a bar closes beyond the push's own start
            lev = SM.cisd_level(X.c, X.o, g["x"], dr)
            e = lev if lev is not None else float(X.c[j])
            if (e - stop) * dr < 6:                                       # the smallest stop the rules allow
                e = stop + dr * 6
            p0 = plan(dr, e, stop, band(dr, e, stop, vix))
            code, last = code_of("macd.swept", p0), m.steps[-1] if m.steps else None
            if last and last["c"] == code and (code == "nogoal" or (last["st"], last["e"]) == (p0["st"], p0["e"])):
                continue
            m.step(T, "close", code, by=int(X.t[g["i"]]) + 300 * W, **p0)
    return M


# ------------------------------------------------------------------------------------------------ EMA: London trend pullback
def ema_track(d, FL, a, b, dr):
    """tools/second_ema.candidates' pullback tracker for one session and direction: per bar ("run", start, lvl, low) or ("turn", ...)."""
    O, L, C = d["o"] * dr, (d["l"] if dr > 0 else -d["h"]), d["c"] * dr
    out, act, pb = {}, None, -9
    for i in range(a, b):
        if C[i] < O[i]:
            if act is None:
                act = [i, O[i], L[i]]
            elif i != pb + 1 and L[i] < act[2]:
                act[1] = O[i]
            pb = i
            act[2] = min(act[2], L[i])
            out[i] = ("run", *act)
            continue
        if act is None:
            continue
        act[2] = min(act[2], L[i])
        if i - act[0] > 24:
            act = None
            continue
        out[i] = ("turn" if C[i] > act[1] else "run", *act)
        if C[i] > act[1]:
            act = None
    return out


def ema_facts(d, FL, i, dr, run):
    """touch of the EMA 50 and the swept swing, as second_ema.candidates computes them at bar i."""
    L = d["l"] if dr > 0 else -d["h"]
    _, start, lvl, low = run
    at = float(d["atr"][i])
    sw, seen = False, 0
    for q in range(i - 2, max(-1, i - 49), -1):                           # the last 20 confirmed swings, at most 48 bars old
        if FL[q]:
            seen += 1
            if seen > 20:
                break
            if q + 2 < start and L[q] > low and L[q] - low < 1.5 * at:
                sw = True
    lb = start + int(L[start:i + 1].argmin())
    return bool(low <= dr * float(d["e50"][lb]) + 0.1 * at), sw


def ema_day(SE, d, cfg, s, typ, prev, vix, picks, one_day):
    E, X = cfg["entry"], cfg["exit"]
    ix = (d["sid"] == s).nonzero()[0]
    a, b = int(ix[0]), int(ix[-1]) + 1
    w0, w1 = SE.WINS[E["win"]]
    fh, fl = d["_fr"]
    tr = {1: ema_track(d, fl, a, b, 1), -1: ema_track(d, fh, a, b, -1)}
    M, m = [], None
    for i in range(a, b):
        T, nm = int(d["t"][i]) + 300, int(d["mod"][i]) + 5
        if nm >= 1080 or not (w0 <= nm < w1) or int(d["dow"][i]) == 0:
            if m is not None and not m.done:
                m.no(T, "hours")
            m = None
            continue
        t15, t60 = float(d["t15"][i]), float(d["t60"][i])
        dr = 1 if t15 > 0 and t60 > 0 else -1 if t15 < 0 and t60 < 0 else 0
        if m is not None and dr != m.dr:
            m.no(T, "trend"); m = None
        if dr == 0:
            continue
        e50, atr = float(d["e50"][i]), float(d["atr"][i])
        run = tr[dr].get(i)
        touch, sw = ema_facts(d, fl if dr > 0 else fh, i, dr, run) if run else (False, False)
        if m is None:
            m = Mock("ema", dr, NAMES["e50"], r2(e50)); M.append(m)
        if run and run[0] == "turn" and touch:
            if not sw:
                m.no(T, "sweep"); m = None
                continue
            stop, c = dr * run[3] - dr * TICK, float(d["c"][i])
            p0 = plan(dr, c, stop, band(dr, c, stop, vix))
            m.step(T, "close", code_of("signal", p0), px=r2(e50), **p0)
            if i + 1 >= b:
                if i + 1 < d["n"]:
                    m.no(T + 1, "hours")
                m = None
                continue
            e = float(d["o"][i + 1]) + dr * TICK
            risk = (e - stop) * dr
            u = picks.get((i, dr))
            if u is None:
                if risk > MAXR or risk < 6:
                    m.no(T + 1, "wide" if risk > MAXR else "thin", risk=risk_usd(risk), pts=r2(risk))
                else:
                    m.no(T + 1, "goal", risk=risk_usd(risk))
                m = None
                continue
            op = u["exit_kind"].startswith("OPEN")
            tgt = band(dr, e, stop, vix)
            be = None
            if X.get("be") is not None:                                   # the stop goes to entry + costs once price is 1R ahead
                last = d["n"] - 1 if op else u["exit_i"] - 1
                H = d["h"] if dr > 0 else -d["l"]
                k = next((k for k in range(i + 1, last + 1) if H[k] >= dr * e + X["be"] * risk), None)
                if k is not None:
                    be = (int(d["t"][k]) + 300, e + dr * X["beo"])
            trade_steps(m, T, {"e": e, "stop": stop, "exit": None if op else u["exit"], "exit_t": u["exit_t"],
                               "how": {"TARGET": "target", "STOP": "stop", "BE": "be", "FLAT": "flat"}.get(u["exit_kind"])}, tgt, be)
            return M
        code = "ema.touch" if run and run[0] == "run" and touch else "ema.wait"
        last = m.steps[-1] if m.steps else None
        if code == "ema.touch":                                           # it turns back when a bar closes beyond the pullback's own start
            stop = dr * run[3] - dr * TICK
            e = dr * max(dr * stop + 6, float(run[2]))
        else:
            e, stop = e50, e50 - dr * typ
        p0 = plan(dr, e, stop, band(dr, e, stop, vix))
        c0, st = code_of(code, p0), "close" if code == "ema.touch" else "waiting"
        if last and last["s"] == st and last["c"] == c0 and (c0 == "nogoal" or (abs(last["px"] - e50) < atr if st == "waiting"
                                                                                 else (last["st"], last["e"]) == (p0["st"], p0["e"]))):
            continue
        m.step(T, st, c0, px=r2(e50), **p0)
    return M


# ------------------------------------------------------------------------------------------------ one frame -> the days
def pool(M):
    """ATLAS's account: one position at a time, at most two trades a day; the pool's order on one bar = EMA, MACD, S/R."""
    order = {k: i for i, (k, _) in enumerate(KEYS)}
    busy, n = 0, 0
    for m in sorted((m for m in M if any(z["s"] == "on" for z in m.steps)), key=lambda m: (next(z["t"] for z in m.steps if z["s"] == "on"), order[m.kind])):
        t = next(z["t"] for z in m.steps if z["s"] == "on")
        why = "busy" if t - 1 < busy else "two" if n >= POOL_MAX else None
        if why:
            m.steps = [z for z in m.steps if z["t"] < t]
            m.done = False
            m.no(t, why)
            continue
        n += 1
        busy = m.steps[-1]["t"] if m.done else 1 << 60
    M = [m for m in M if m.steps]
    M.sort(key=lambda m: (m.steps[0]["t"], order[m.kind], -m.dr, m.px, m.name))
    return M


def slim(z, px):
    """The stored step: risk and win follow from entry / stop / target (planner_core.js works them out), so they are not stored twice."""
    drop = {"risk", "win"} if "e" in z else set()
    return {k: v for k, v in z.items() if k not in drop and v is not None and not (k == "px" and v == px)}


def pack(M):
    out = []
    for i, m in enumerate(M):
        out.append({"id": f"{m.kind}{i + 1}", "kind": m.kind, "side": "long" if m.dr > 0 else "short", "name": m.name, "px": r2(m.px), "steps": [slim(z, m.px) for z in m.steps]})
    return out


def weekday(day):
    return dt.date.fromisoformat(day).strftime("%A")


def run_days(d5, d1, days=None, typ=None, cfg=None):
    """{day: {"mock", "levels"}} for the wanted days of a 5m frame (days None = the last session). The engine's own functions on the
    window the live bot keeps; the data's end is "now"."""
    from engine import second
    from tools import retail_standalone as RS
    from tools import second_ema as SE
    from tools import second_sr as SR
    quiet = logging.root.manager.disable
    logging.disable(logging.WARNING)
    S = (cfg or second.load_cfg())["strategies"]
    C = {k: S[key] for k, key in KEYS}
    typ = typ or {"sr": 30.0, "macd": 30.0, "ema": 30.0}
    w = second._window(d5)
    last_t = int(w["time"].iloc[-1])
    now = last_t + 300
    D = Md(w, d1, C["macd"])
    out = {}
    with second._LOCK:
        saved, saved_sr, saved_oc = dict(RS.D), dict(SR.D), dict(SR._OC)
        try:
            d = second._ema_load(RS, SE, w, now, last_t)
            U = SE.trades_of(C["ema"]["entry"], C["ema"]["exit"], span=(str(d["days"][0]), "9999"))
            picks = {(int(u["sig_i"]), int(u["dir"])): u for u in U}
            d["_fr"] = SE.fractal_masks(d["h"], d["l"])
            SR.D.clear(); SR._OC.clear(); SR.data()
            SR.D["open_sid"] = d["open_sid"]
            q = SR.D
            all_days = [str(x) for x in d["days"]]
            for day in (days or [all_days[-1]]):
                if day not in all_days:
                    continue
                s = all_days.index(day)
                prev = weekday(all_days[s - 1]) if s else "The day before"
                vix = (float(d["open18"][s]), float(d["vmove"][s])) if math.isfinite(d["vmove"][s]) else None
                M = ema_day(SE, d, C["ema"], s, typ["ema"], prev, vix, picks, None) if C["ema"].get("on") else []
                M += md_day(D, day, prev, vix) if C["macd"].get("on") else []
                sm, lv = sr_day(SR, q, C["sr"]["key"], s, typ["sr"], prev, second) if C["sr"].get("on") else ([], [])
                out[day] = {"mock": pack(pool(M + sm)), "levels": lv}
        finally:
            RS.D.clear(); RS.D.update(saved)
            SR.D.clear(); SR.D.update(saved_sr)
            SR._OC.clear(); SR._OC.update(saved_oc)
            logging.disable(quiet)
    return out


# ------------------------------------------------------------------------------------------------ the record of each kind, costs in
def history():
    """Every trade of each member since late 2021 from the research functions on the full files, live settings:
    {kind: [(day, risk pts, $ a micro, exit kind)]}."""
    from engine import second
    from tools import retail_standalone as RS
    from tools import second_ema as SE
    from tools import second_md as SM
    from tools import second_sr as SR
    S = second.load_cfg()["strategies"]
    out = {}
    with second._LOCK:
        for x in (RS.D, SR.D, SR._OC):
            x.clear()
        c = S["ema_lon_vix"]
        out["ema"] = [(str(u["day"]), float(u["risk_pts"]), float(u["r"]) * float(u["risk_pts"]) * PV, u["exit_kind"])
                      for u in SE.trades_of(c["entry"], c["exit"], span=("2021-11-01", "9999"))]
        key = S["sr_nyreclaim"]["key"]
        SR.data()
        out["sr"] = [(str(SR.D["days"][x["s"]]), float(x["risk"]), float(r[0]) * PV - COMM, r[2]) for x, r in SR.run_key(key)]
        for x in (RS.D, SR.D, SR._OC):
            x.clear()
    c, X = S["macd_sweep"], SM.ctx_full()
    C = SM.md_cands(X, **c["gen"])
    O = [SM.sim_x(X, z, c["sim"]) for z in C]
    out["macd"] = [(X.dates[int(X.Xday[r["x0"]])], float(r["risk"]), float(r["pts"]) * PV - COMM, r["kind"].upper())
                   for z, r in SM.greedy(X, C, O, c["flt"]["kz"], c["flt"]["maxpd"], SM.md_filter(c["flt"]))]
    SM.G.clear()
    return {k: [x for x in v if x[0] >= "2021-11-01"] for k, v in out.items()}


def real_usd(x):
    """The trade at the fills ATLAS really gets (engine/costs.py: entry 12 ticks, stop / market exits 10 ticks worse than the model's price;
    the backtest carries 1 of each)."""
    from engine import costs
    off = costs.entry_slip("ATLAS") - TICK + (0.0 if x[3].upper().startswith("TARGET") else (costs.stop_slip_ticks("ATLAS") - 1) * TICK)
    return x[2] - off * PV


def record(rows, until="9999"):
    """n, won, average $ and R for one micro: all, 2026 Jan-Jun, 2026 Jul on, 2021-25. avg = at ATLAS's real fills, test = the backtest's 1 tick."""
    rows = [x for x in rows if x[0] <= until]

    def cut(a, z):
        R = [x for x in rows if a <= x[0] <= z]
        if not R:
            return {"n": 0, "won": 0, "avg": None, "avgR": None, "test": None}
        u = [real_usd(x) for x in R]
        return {"n": len(R), "won": sum(v > 0 for v in u), "avg": r2(statistics.mean(u)), "avgR": r2(statistics.mean(v / (x[1] * PV) for v, x in zip(u, R))),
                "test": r2(statistics.mean(x[2] for x in R))}
    out = {**cut("0", "9999"), "since": rows[0][0] if rows else None, "h1": cut("2026-01-01", "2026-06-30"), "h2": cut("2026-07-01", "2026-12-31"),
           "old": cut("2021-01-01", "2025-12-31")}
    out["note"] = hist_words(out)
    return out


def _m(v):
    if abs(v) < 0.5:
        return "about $0"
    return ("+" if v >= 0 else "-") + f"${abs(v):,.0f}"


def hist_words(h):
    if not h["n"]:
        return "No past trades of this kind."
    a = f"Won {h['won']} of {h['n']} since {h['since'][:4]}, {_m(h['avg'])} a trade for 1 contract after real costs."
    p = [("2021-25", h["old"]), ("Jan-Jun 2026", h["h1"]), ("since July 2026", h["h2"])]
    a += " " + ", ".join(f"{nm} {_m(x['avg'])} ({x['n']})" for nm, x in p if x["n"]) + "."
    bad = [nm for nm, x in p if x["n"] and x["avg"] <= 0]
    if bad:
        a += f" It lost money in {' and '.join(bad)}."
    if any(0 < x["n"] < 30 for _, x in p[1:]):
        a += " Few 2026 trades, so take it with care."
    return a


def ref_qty(risk, tgt=None):
    """Micros the bot's own size rule (engine/account_b.qty) gives on a NEW funded Builder 25K, nothing made or lost yet. The real accounts'
    room is private and moves every day, so the public drawing uses this one named case and never a real account."""
    from engine import account_b as AB
    spec = AB.normalize({"account": "SIM", "plan": "builder25k", "stage": "funded", "funded_start": "2026-01-01"})
    if spec["problem"]:
        raise ValueError(spec["problem"])
    return int(AB.qty(spec, {"risk_pts": risk, "tgt_pts": tgt}, {"room": float(spec["rules"]["mll"]), "cum": 0.0, "locked": False, "loss_streak": 0})["qty"])


def ref_size():
    """ref_qty as a small table for the page: [[risk points up to, micros]...], and the most one win may pay (it lowers the micros)."""
    from engine import account_b as AB
    spec = AB.normalize({"account": "SIM", "plan": "builder25k", "stage": "funded", "funded_start": "2026-01-01"})
    out = []
    for k in range(int(6 / TICK), int(MAXR / TICK) + 1):
        q = ref_qty(k * TICK)
        if out and out[-1][1] == q:
            out[-1][0] = k * TICK
        else:
            out.append([k * TICK, q])
    return {"label": "a new funded 25K", "q": out, "max_win": float(AB.funded_cfg(spec)["funded"]["max_win"])}


def usual(rows, until="9999"):
    R = [x[1] for x in rows if x[0] <= until][-TYP_N:]
    return r2(statistics.median(R)) if R else 30.0


# ------------------------------------------------------------------------------------------------ the next session
def next_session(now):
    """(trading day, its 18:00 ET open) that is running or comes next: weekends and full CME holidays skipped."""
    from engine import cme_calendar as cal
    e = et(now)
    day = (e + dt.timedelta(hours=6 if e.hour >= 17 else 0)).date() if e.hour < 17 or e.hour >= 18 else e.date() + dt.timedelta(days=1)
    while day.weekday() >= 5 or cal.full_closure(day):
        day += dt.timedelta(days=1)
    o = dt.datetime.combine(day - dt.timedelta(days=1), dt.time(18, 0), NY)
    return day.isoformat(), int(o.timestamp())


def context(d5, day, t0):
    """What the rules need from before the session opens, from bars before t0 only, so the phone can go on alone: levels, build-ups,
    running averages (as they stood at the start of the tail) and the tail of 5-minute bars. The engine computes it: the frame gets one
    flat bar at the open and its own functions are asked for the day's levels."""
    import numpy as np
    import pandas as pd
    from engine import lit as L
    from engine import lit_live, second
    from engine.data import from_frame
    from tools import retail_standalone as RS
    from tools import second_ema as SE
    from tools import second_md as SM
    from tools import second_sr as SR
    S = second.load_cfg()["strategies"]
    d5 = d5[d5["time"] < t0]
    d5 = d5[d5["time"] >= lit_live.window_start(int(d5["time"].max()))].reset_index(drop=True)
    px = float(d5["close"].iloc[-1])
    w = pd.concat([d5, pd.DataFrame([{"time": t0, "open": px, "high": px, "low": px, "close": px, "volume": 1.0}])], ignore_index=True)
    M = L.Market(bars=from_frame("NQ", "5m", lit_live._clean5(w)))
    k = len(M.days) - 1
    a = M.days[k][1]
    x = M.ctx[k]
    lv = [[side, r2(p), nm, cls] for side, p, ki, nm, cls in M.levels(k) if cls in SM.LV[S["macd_sweep"]["gen"]["lv"]] and ki < a and cls != "gap"]
    tail = M.days[max(0, k - 2)][1]                                       # two whole sessions: every look-back of the rules fits
    with second._LOCK:
        saved, s_sr = dict(RS.D), dict(SR.D)
        try:
            RS.load_frame(w)
            d = SE.load()
            SR.D.clear(); SR.data()
            s = len(d["days"]) - 1
            sr = [[r2(p), nm] for p, nm, fr in SR.levels(SR.D, SR.LV_SETS[S["sr_nyreclaim"]["key"]["lv"]])[s] if fr == 0]
            q = int(np.searchsorted(d["t"], M.t[tail]))
            e12, e26, line, sg, _ = SM.macd_state(d["c"])
            seed = {"atr": float(d["atr"][q - 1]), "e50": float(d["e50"][q - 1]), "e12": float(e12[q - 1]), "e26": float(e26[q - 1]), "sg": float(sg[q - 1]), "c": float(d["c"][q - 1])}
            for tf in (15, 60):
                H = RS.htf(tf)
                j = int(np.searchsorted(H["last"], q)) - 1
                seed[f"h{tf}"] = [float(RS.ema(H["c"], 21)[j]), float(RS.ema(H["c"], 50)[j])]
            vm = float(d["vix"][s]) / 100 / math.sqrt(252.0)
        finally:
            RS.D.clear(); RS.D.update(saved)
            SR.D.clear(); SR.D.update(s_sr)
    ps, pe = M.days[k - 1][1], M.days[k - 1][2]
    gap = {"day": float(M.c[pe - 1])}
    wk = int(M.week_id[a])
    first = next(i for i, (_, s0, _) in enumerate(M.days) if int(M.week_id[s0]) == wk)
    if first > 0:
        gap["week"] = [float(M.c[M.days[first][1] - 1]), None if first == k else float(M.o[M.days[first][1]])]
    return {"day": day, "t0": t0, "dow": dt.date.fromisoformat(day).weekday(), "prev": weekday(M.days[k - 1][0]), "last": r2(px),
            "asof": int(M.t[a - 1]) + 300, "vix": vm, "sr": sr, "lit": lv, "gap": gap, "seed": seed,
            "tail": [[int(M.t[i]), r2(M.o[i]), r2(M.h[i]), r2(M.l[i]), r2(M.c[i])] for i in range(tail, a)]}


def small_tail(T):
    """The tail for the file: [first bar's time, first open, then per bar: 5-minute steps since the last bar, and open / high / low / close
    in ticks from the close before]."""
    out, t, c = [T[0][0], T[0][1]], T[0][0] - 300, T[0][1]
    for b in T:
        out += [(b[0] - t) // 300] + [round((x - c) / TICK) for x in b[1:]]
        t, c = b[0], b[4]
    return out


def scenarios(ctx, typ, H):
    """Two or three plans for the next session from the levels known at the last close. No view on direction: one below, one above, and
    the London pullback on days it trades. The stop is not known before the dip happens, so the numbers use the kind's usual stop."""
    last, prev = ctx["last"], ctx["prev"]
    vix = (last, ctx["vix"] * last)
    out = []

    def add(kind, dr, name, px, tg_kind):
        t = typ[kind]
        tg = px + dr * 2 * t if tg_kind == "2r" else band(dr, px, px - dr * t, vix)
        p = plan(dr, px, px - dr * t, tg)
        out.append({"id": f"next-{kind}-{'long' if dr > 0 else 'short'}", "kind": kind, "side": "long" if dr > 0 else "short", "name": name,
                    "px": r2(px), "about": True, "steps": [{"t": ctx["t0"], "s": "waiting", "c": f"{kind}.wait" if tg is not None else "nogoal", **slim(p, None)}]})
    below = sorted((x for x in ctx["sr"] if x[0] < last), key=lambda x: -x[0])
    above = sorted((x for x in ctx["sr"] if x[0] > last), key=lambda x: x[0])
    if below:
        add("sr", 1, name_of(below[0][1], prev), below[0][0], "2r")
    if above:
        add("sr", -1, name_of(above[0][1], prev), above[0][0], "2r")
    s15, s60 = ctx["seed_end"]["t15"], ctx["seed_end"]["t60"]
    if ctx["dow"] != 0 and s15 == s60 != 0:
        add("ema", s15, NAMES["e50"], ctx["seed_end"]["e50"], "vix")
    else:                                                                 # Monday, or the trend disagrees: the other London setup
        named = [(1 if x[0] == "low" else -1, x[1], x[2]) for x in ctx["lit"] if x[3] != "buildup"]
        named = [x for x in named if (last - x[1]) * x[0] > 0 and not any(m["px"] == r2(x[1]) for m in out)]
        if named:
            dr, p, nm = min(named, key=lambda x: (abs(x[1] - last), -x[0]))
            add("macd", dr, name_of(nm, prev), p, "vix")
    return out


def seed_end(ctx):
    """The averages at the last close (the seeds run through the tail): trend signs and the 5-minute EMA 50."""
    f = lambda v, x, n: v + 2 / (n + 1) * (x - v)
    e50 = ctx["seed"]["e50"]
    H = {15: list(ctx["seed"]["h15"]), 60: list(ctx["seed"]["h60"])}
    T = ctx["tail"]
    for i, b in enumerate(T):
        e50 = f(e50, b[4], 50)
        for tf, v in H.items():
            if i + 1 == len(T) or T[i + 1][0] // (tf * 60) != b[0] // (tf * 60):
                v[0], v[1] = f(v[0], b[4], 21), f(v[1], b[4], 50)
    sg = lambda v: 1 if v[0] > v[1] else -1 if v[0] < v[1] else 0
    return {"t15": sg(H[15]), "t60": sg(H[60]), "e50": r2(e50)}


def missing(ctx):
    """Plain words when the recorded bars stop before the last session really closed (the PC was off): the levels can still move."""
    a = et(ctx["asof"])
    day, _ = next_session(ctx["asof"] + 60)
    whole = a.hour * 60 + a.minute >= 1020 and day == ctx["day"]
    if whole:
        return None
    return (f"The recorded prices stop {a.strftime('%A')} at {a.strftime('%I:%M %p').lstrip('0')} ET. Any trading after that is not in these levels: "
            "they update when the PC sends the missing prices.")


def build_next(d5, H, now):
    day, t0 = next_session(now)
    ctx = context(d5, day, t0)
    ctx["seed_end"] = seed_end(ctx)
    typ = {k: usual(v) for k, v in H.items()}
    sc = scenarios(ctx, typ, H)
    ctx.pop("seed_end")
    ctx["tail"] = small_tail(ctx["tail"])
    note = ["The stop is only known after the dip, so these use the usual stop of each setup's last 40 trades."]
    if ctx["dow"] == 0:
        note.append("The London pullback setup sits out Mondays.")
    return {"day": day, "opens": t0, "asof": ctx["asof"], "last": ctx["last"], "src": "from last night's numbers", "missing": missing(ctx), "notes": note,
            "typ": typ, "mock": sc, "ctx": ctx}


# ------------------------------------------------------------------------------------------------ the file
def frames():
    import pandas as pd
    return pd.read_csv(os.path.join(ROOT, "data", "NQ_5m.csv")), pd.read_csv(os.path.join(ROOT, "data", "NQ_1m.csv"))


def replay_days():
    d = json.load(open(os.path.join(ROOT, "tools", "web_public", "nq", "replay", "index.json"), encoding="utf-8"))
    return sorted(x["day"] for x in d["days"])


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--day")
    ap.add_argument("--now", type=int, help="unix time the next session is picked from (tests)")
    ap.add_argument("--print", action="store_true")
    ap.add_argument("--out", default=OUT)
    a = ap.parse_args(argv)
    d5, d1 = frames()
    days = [a.day] if a.day else replay_days()
    H = history()
    before = (dt.date.fromisoformat(days[0]) - dt.timedelta(days=1)).isoformat()
    typ0 = {k: usual(v, before) for k, v in H.items()}
    R = run_days(d5, d1, days, typ0)
    doc = {"v": 1, "kind": "nq-mockups", "made": int(d5["time"].max()) + 300, "bot": "ATLAS", "tick": TICK,
           "about": "What ATLAS's own rules saw on recorded bars, for ONE micro, costs in. A drawing: nothing here places an order.",
           "kinds": {k: {"name": KIND[k], "hours": HOURS[k]} for k in KIND}, "max_risk": risk_usd(MAXR), "say": SAY,
           "hist0": {k: record(v, before) for k, v in H.items()}, "hist": {k: record(v) for k, v in H.items()}, "days": R}
    doc["typ0"] = typ0
    doc["size"] = ref_size()
    doc["next"] = build_next(d5, H, a.now or time.time())
    if a.print:
        print(json.dumps(R, indent=0)[:12000])
        return 0
    while True:                                                           # small for the phone: the oldest days go first
        s = json.dumps(doc, separators=(",", ":"), ensure_ascii=False)
        if len(s.encode()) <= MAX_KB * 1024 or len(R) < 2:
            break
        R.pop(min(R))
    with open(a.out, "w", encoding="utf-8") as fh:
        fh.write(s)
    print(f"mock-ups: {len(R)} days, {sum(len(x['mock']) for x in R.values())} plans, {len(s) / 1024:.0f} KB -> {os.path.relpath(a.out, ROOT)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
