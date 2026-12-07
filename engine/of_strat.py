"""TRIDENT, the POSEIDON order-flow strategy (day-ofstrat 2026-12-07). Rules + proof plan PRE-REGISTERED in
research/orderflow/strategy/SPEC.md (commit 0408bcdb2, before any result). PAPER ONLY: it never trades, sizes a real order,
arms or routes; nothing in the bot imports it; it is not wired into any live loop. It runs (1) on the PC's per-day order-flow
summaries, nightly, inside engine/of_cands.pc_nightly (the full-year verdict), (2) on a raw tick day through engine/ofsum
(replay_ticks: tests, a later paper shadow that stays OFF until the lead + red team wire it; LE_OFSTRAT is not read anywhere yet).

Setup A (the S4 lead): the first 5m bar m (09:35 on) that trades through PDH / ONH (PDL / ONL) for the first time in the
session; within the next 3 bars a bar closes back inside with its delta (buy - sell) against the sweep -> fade at the next open;
stop 1 tick beyond the sweep extreme (bars m..flip); risk 3..80 pts; size = floor($250 / stop $) micros (<= 40); ONE target: the
VIX band (18:00 open +/- 1 VIX move, >= 1.5R else no trade, banked at 8R); out at the 15:50 bar's close; $2.90 a micro a trade.
AL = A only when the big lots (b20) in the sweep bars were with the sweep (trapped). AB = A + setup B, the frozen large-lot fade.
Controls: A2R (the lead's 2R target), APX (price-only twin: no delta test).

    python -X utf8 -m engine.of_strat <days_dir> [vix_csv]      # every variant on a summary folder + the verdict (prints JSON)
"""
from __future__ import annotations

import bisect
import csv
import datetime as dt
import math
import os

from . import of_candidates as C                     # the frozen session builder (levels PDH/PDL/ONH/ONL) + bar loader

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TICK, PV = 0.25, 2.0
COST = 1.90 + 2 * TICK * PV                          # $2.90 a micro a trade
RISK_USD = 250.0
MAX_MICROS = 40
MIN_PTS, MAX_PTS = 3.0, 80.0
MIN_RR, MAX_RR, VIX_K = 1.5, 8.0, 1.0
B20_TH = 200                                         # = engine/of_candidates.B20_TH (the frozen LF threshold)
SIG_FROM, SIG_TO = 935, 1455                         # the signal (flip) bar opens 09:35..14:55 ET
FLAT_HM = 1550                                       # out at the close of the 15:50 bar (flat by 15:55 ET)
VARIANTS = ("A", "AL", "AB")                          # pickable
CONTROLS = ("A2R", "APX")                             # never picked
ALL = VARIANTS + CONTROLS
PICK = ("2026-01-01", "2026-06-30")
CHECK = ("2026-07-01", "2026-12-31")
DISCOVERY = ("2026-09-27", "2026-11-26")             # the leads were found here: in-sample forever
PICK_MIN_N, PICK_MIN_PF = 20, 1.3
CHECK_MIN_N, ALL_MIN_N, MIN_PF = 10, 30, 1.3
V = 1


# ------------------------------------------------------------------------------------------------ context
def load_vix(path: str | None = None):
    """(sorted dates, closes) of data/VIX_1d.csv (columns date, close), or None."""
    path = path or os.path.join(ROOT, "data", "VIX_1d.csv")
    try:
        rows = []
        with open(path, encoding="utf-8") as fh:
            for r in csv.DictReader(fh):
                try:
                    c = float(r["close"])
                except (KeyError, TypeError, ValueError):
                    continue
                if c > 0 and r.get("date"):
                    rows.append((str(r["date"])[:10], c))
        rows.sort()
        return ([d for d, _ in rows], [c for _, c in rows]) if rows else None
    except OSError:
        return None


def vix_before(vix, day: str):
    """The last VIX close strictly BEFORE day (LIT's rule), or None."""
    if not vix:
        return None
    j = bisect.bisect_left(vix[0], day) - 1
    return float(vix[1][j]) if j >= 0 else None


def _ts18(day: str) -> int:
    """Unix seconds of 18:00 ET on the calendar day before `day` (Monday -> Sunday 18:00, the CME open)."""
    from zoneinfo import ZoneInfo
    d = dt.date.fromisoformat(day) - dt.timedelta(days=1)
    return int(dt.datetime(d.year, d.month, d.day, 18, 0, tzinfo=ZoneInfo("America/New_York")).timestamp())


def sessions(B, vix=None) -> list:
    """engine/of_candidates.sessions (frozen) + each session's 18:00 open, VIX close and band {+1: long target, -1: short}."""
    S = C.sessions(B)
    if not S:
        return S
    o18 = dict(zip(B.t.values.astype("int64").tolist(), B.o.values.astype(float).tolist()))
    for s in S:
        op = o18.get(_ts18(s["date"]))
        vx = vix_before(vix, s["date"])
        s["open18"], s["vix"] = op, vx
        if op is not None and vx is not None:
            mv = vx / 100.0 / math.sqrt(252.0) * op * VIX_K
            s["band"] = {1: op + mv, -1: op - mv}
        else:
            s["band"] = None
    return S


# ------------------------------------------------------------------------------------------------ signals
def sig_a(s: dict, flip: bool = True) -> dict | None:
    """Setup A's FIRST signal of the day (the frozen DF search order: flip bar j, then ONH / ONL / PDH / PDL, then sweep bar m).
    flip=False = the price-only twin APX (close back inside, no delta test)."""
    o, h, l, c, D, b20, hm = s["o"], s["h"], s["l"], s["c"], s["delta"], s["b20"], s["hm"]
    for j in range(1, len(o) - 1):
        if not (SIG_FROM <= hm[j] <= SIG_TO):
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
                if ((c[j] < lv) if hi else (c[j] > lv)) and (not flip or D[j] * d > 0):
                    ext = float(h[m:j + 1].max() if d < 0 else l[m:j + 1].min())
                    big = float(sum(b20[m:j + 1])) * (-d)          # signed WITH the sweep: > 0 = big lots trapped
                    return dict(setup="A", j=j, m=m, d=d, stop=(ext + TICK) if d < 0 else (ext - TICK), level=nm, lv=float(lv),
                                big=big)
    return None


def sig_b(s: dict) -> dict | None:
    """Setup B = the frozen large-lot fade (engine/of_candidates LF): the first 09:35..14:55 bar with |b20| >= 200, against it."""
    o, h, l, b20, hm = s["o"], s["h"], s["l"], s["b20"], s["hm"]
    for j in range(1, len(o) - 1):
        if not (SIG_FROM <= hm[j] <= SIG_TO):
            continue
        if abs(b20[j]) >= B20_TH:
            d = -1 if b20[j] > 0 else 1
            return dict(setup="B", j=j, d=d, stop=float(l[j] - TICK) if d > 0 else float(h[j] + TICK))
    return None


def _last_bar(hm) -> int:
    k = -1
    for i, x in enumerate(hm):
        if x <= FLAT_HM:
            k = i
    return k


def take(s: dict, sig: dict, target: str = "vix", risk_usd: float = RISK_USD) -> dict:
    """One trade from a signal (entry at the next bar's open). A dict with "skip" when a check says no trade."""
    o, h, l, c = s["o"], s["h"], s["l"], s["c"]
    j, d, stop = sig["j"], sig["d"], float(sig["stop"])
    ei = j + 1
    e = float(o[ei])
    risk = (e - stop) * d
    row = dict(date=s["date"], setup=sig["setup"], dir=d, j=j, entry=e, stop=stop, risk_pts=round(risk, 2))
    if not (MIN_PTS <= risk <= MAX_PTS):
        return {**row, "skip": "risk"}
    micros = min(MAX_MICROS, int(risk_usd // (risk * PV)))
    if micros < 1:
        return {**row, "skip": "size"}
    banked = False
    if target == "2r":
        tgt = e + d * 2.0 * risk
    else:
        band = s.get("band")
        if not band:
            return {**row, "skip": "no context"}
        dist = (band[d] - e) * d
        if dist < MIN_RR * risk:
            return {**row, "skip": "target too close"}
        banked = dist > MAX_RR * risk
        tgt = e + d * min(dist, MAX_RR * risk)
    last = _last_bar(s["hm"])
    if ei > last:
        return {**row, "skip": "too late"}
    px, how, x = float(c[last]), "close", last
    for i in range(ei, last + 1):
        if (l[i] <= stop) if d > 0 else (h[i] >= stop):
            px, how, x = stop, "stop", i
            break
        if (h[i] >= tgt) if d > 0 else (l[i] <= tgt):
            px, how, x = tgt, "target", i
            break
    usd1 = (px - e) * d * PV - COST
    return {**row, "tgt": round(tgt, 2), "banked": banked, "exit": how, "x": x, "micros": micros, "usd1": round(usd1, 2),
            "usd": round(usd1 * micros, 2), "R": round(usd1 / (risk * PV), 4)}


def day_trades(s: dict, variant: str) -> list:
    """The day's real trades (no skips) of one variant, in time order."""
    if variant in ("A", "AL", "A2R", "APX"):
        sg = sig_a(s, flip=variant != "APX")
        if sg is None or (variant == "AL" and not sg["big"] > 0):
            return []
        t = take(s, sg, "2r" if variant == "A2R" else "vix")
        return [] if "skip" in t else [t]
    if variant == "AB":
        tr = [t for t in (take(s, g) for g in (sig_a(s), sig_b(s)) if g) if "skip" not in t]
        tr.sort(key=lambda t: (t["j"], t["setup"]))           # A wins a tie on the same bar
        if len(tr) == 2 and tr[1]["j"] < tr[0]["x"]:          # the second signal came while the first trade was open
            tr = tr[:1]
        return tr
    raise ValueError(variant)


def day_all(s: dict) -> dict:
    """{variant: [trades]} for every variant + the day's context flag (cached per session by engine/of_cands)."""
    return {"ctx": bool(s.get("band")), **{v: day_trades(s, v) for v in ALL}}


# ------------------------------------------------------------------------------------------------ verdict (SPEC.md "proof plan")
def win(d: str) -> str:
    if PICK[0] <= d <= PICK[1]:
        return "pick"
    if DISCOVERY[0] <= d <= DISCOVERY[1]:
        return "disc"
    if CHECK[0] <= d <= CHECK[1]:
        return "check"
    return "pre" if d < PICK[0] else "after"


def stats(tr: list, n_sessions: int, key: str = "usd") -> dict:
    if not tr:
        return dict(n=0, tpw=0.0, win=None, pf=None, net=0, pm=0, dd=0, mean_R=None)
    u = [float(t[key]) for t in tr]
    eq = pk = dd = 0.0
    for x in u:
        eq += x
        pk = max(pk, eq)
        dd = min(dd, eq - pk)
    gw, gl = sum(x for x in u if x > 0), -sum(x for x in u if x < 0)
    wk = max(n_sessions / 5.0, 1e-9)
    return dict(n=len(u), tpw=round(len(u) / wk, 2), win=round(100.0 * sum(x > 0 for x in u) / len(u)),
                pf=round(gw / gl, 2) if gl > 0 else (99.0 if gw > 0 else None), net=round(sum(u)),
                pm=round(sum(u) / wk * 52 / 12), dd=round(dd), mean_R=round(sum(t["R"] for t in tr) / len(tr), 3))


def eval_speed(days: list, trades: list, risk_key: str = "usd") -> dict | None:
    """A fresh MFFU Builder 50K eval started on every session in `days` (engine/analytics.rolling_evals; $250 risk trades)."""
    try:
        from . import analytics
        by = {}
        for t in trades:
            by[t["date"]] = by.get(t["date"], 0.0) + float(t[risk_key])
        r = analytics.rolling_evals([{"date": d, "pnl": by.get(d, 0.0)} for d in days], analytics.PLANS["builder_50k"])
        return {k: r.get(k) for k in ("completed", "pass", "fail", "open", "pass_rate", "avg_days_to_pass")}
    except Exception:  # noqa: BLE001
        return None


def evaluate(per_day: dict) -> dict:
    """per_day = {date: day_all(...)} over the sessions the PC has. -> every variant x window + the pre-registered verdict."""
    dates = sorted(per_day)
    W = {}
    for d in dates:
        W.setdefault(win(d), []).append(d)
    clean = sorted(W.get("pick", []) + W.get("check", []))
    out = {"v": V, "sessions": len(dates), "windows": {k: len(v) for k, v in W.items()}, "clean_sessions": len(clean),
           "no_context": sum(1 for d in dates if not per_day[d].get("ctx")), "variants": {}}
    for v in ALL:
        row = {}
        for w, ds in list(W.items()) + [("clean", clean), ("all", dates)]:
            tr = [t for d in ds for t in per_day[d].get(v) or []]
            row[w] = stats(tr, len(ds))
            if w in ("clean", "all"):
                row[w + "_1micro"] = stats(tr, len(ds), key="usd1")
        out["variants"][v] = row
    pk = W.get("pick", [])
    cand = [(v, out["variants"][v].get("pick") or stats([], 0)) for v in VARIANTS]
    ok = [(v, s) for v, s in cand if s["n"] >= PICK_MIN_N and (s["pf"] or 0) >= PICK_MIN_PF and s["net"] > 0]
    pick = max(ok, key=lambda x: x[1]["net"])[0] if ok else None
    out["pick"] = pick
    if not pk:
        out.update(verdict="weak", why="no Jan-Jun 2026 sessions on this machine: nothing to pick on")
        return out
    if pick is None:
        out.update(verdict="fail", why="no variant made >= 20 trades, PF >= 1.3 and net > 0 on Jan-Jun 2026 (the pick half)")
        return out
    P = out["variants"][pick]
    ck, cl, tw = P.get("check") or stats([], 0), P["clean"], out["variants"]["APX"]["clean"]
    if ck["n"] < CHECK_MIN_N:
        out.update(verdict="weak", why=f"pick {pick}: {ck['n']} clean check trades (needs {CHECK_MIN_N})")
    else:
        fails = []
        if not (ck["net"] > 0 and (ck["pf"] or 0) >= MIN_PF):
            fails.append(f"check half PF {ck['pf']} ${ck['net']:+,}")
        if not (cl["n"] >= ALL_MIN_N and (cl["pf"] or 0) >= MIN_PF and cl["net"] > 0):
            fails.append(f"pick+check {cl['n']} trades PF {cl['pf']} ${cl['net']:+,}")
        if not (P["pick"]["net"] >= 0 and ck["net"] >= 0):
            fails.append("a 2026 half below $0")
        if not ((cl["mean_R"] or -9) > (tw["mean_R"] or -9)):
            fails.append(f"no better than price alone ({cl['mean_R']}R vs {tw['mean_R']}R)")
        out["verdict"] = "pass" if not fails else "fail"
        out["why"] = (f"pick {pick}: " + ("; ".join(fails) if fails else
                      f"{cl['n']} trades PF {cl['pf']} ${cl['net']:+,} at $250 risk, {cl['tpw']}/wk")
                      + ("" if fails or cl["tpw"] >= 2 else " - too rare for an eval: paper forward only"))
    out["eval"] = eval_speed(W.get("check", []), [t for d in W.get("check", []) for t in per_day[d].get(pick) or []])
    return out


def tiny(ev: dict) -> list:
    """[verdict letter, trades, PF, net $, halves '+-.' (Jan-Jun, clean Jul-Nov), pick] for the status post (~35 bytes)."""
    pk = ev.get("pick") or "A"
    P = (ev.get("variants") or {}).get(pk) or {}
    cl = P.get("clean") or {}

    def sg(x):
        x = x or {}
        return "." if (x.get("n") or 0) < 5 else ("+" if (x.get("net") or 0) >= 0 else "-")
    return [{"pass": "P", "fail": "F"}.get(ev.get("verdict"), "W"), cl.get("n"), cl.get("pf"), cl.get("net"),
            sg(P.get("pick")) + sg(P.get("check")), ev.get("pick") or "-"]


# ------------------------------------------------------------------------------------------------ tick replay
def bars_from_ticks(ticks_by_day: dict):
    """{ET day: tick DataFrame (engine.tickrec columns)} -> the bar frame of_candidates.load_bars would build from their
    engine/ofsum summaries (same summarize code, same post-processing)."""
    import io
    import pandas as pd
    from . import ofsum
    out = []
    for day in sorted(ticks_by_day):
        files = ofsum.summarize(ticks_by_day[day], day)
        if files:
            out.append(pd.read_csv(io.BytesIO(files["NQ_bars5m.csv.gz"]), compression="gzip",
                                   usecols=["t", "o", "h", "l", "c", "vol", "buy", "sell", "b20"]))
    if not out:
        return None
    B = pd.concat(out, ignore_index=True).drop_duplicates("t").sort_values("t").reset_index(drop=True)
    et = pd.to_datetime(B.t, unit="s", utc=True).dt.tz_convert("America/New_York")
    B["date"], B["hm"], B["wd"] = et.dt.strftime("%Y-%m-%d"), et.dt.hour * 100 + et.dt.minute, et.dt.weekday
    B["delta"] = B.buy - B.sell
    return B


def replay_ticks(ticks_by_day: dict, vix=None, variant: str = "A") -> list:
    """Replay raw tick days (the session day + the days before it, for the levels / 18:00 open) -> that variant's trades."""
    B = bars_from_ticks(ticks_by_day)
    if B is None:
        return []
    return [t for s in sessions(B, vix) for t in day_trades(s, variant)]


def run(days_dir: str, vix_csv: str | None = None) -> dict:
    B = C.load_bars(days_dir)
    if B is None:
        return {"error": f"no order-flow days in {days_dir}"}
    S = sessions(B, load_vix(vix_csv))
    ev = evaluate({s["date"]: day_all(s) for s in S})
    ev["first"], ev["last"] = (S[0]["date"], S[-1]["date"]) if S else (None, None)
    return ev


if __name__ == "__main__":
    import json
    import sys
    r = run(sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, "data", "pc_days"), sys.argv[2] if len(sys.argv) > 2 else None)
    print(json.dumps(r, indent=1, default=str))
