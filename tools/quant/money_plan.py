"""The January money plan (lane day-1220-quant-money, 2026-12-20). PAPER RESEARCH ONLY: reads stored trades and the live sizing
functions, changes nothing live (no live_model*.json, no engine/ file, no orders). Pre-registered: research/quant/money/PREREG.md.

Engine = research/aegis/fleet/fleet_sim.py (every account stepped trade by trade on the same market path, live sizing, MFFU
rules, open losses vs the floor, floor lock, one-winner eval sizing). This wrapper adds:
  * bot trades to 2026-12-17: the live LIT re-run and the ATLAS refresh (tools/refresh_backtests logic) after the stored books,
    cached in research/quant/money/fresh_trades.json (build once: --build);
  * the FRESH condition (2026-10-19..12-17) next to H1 / H2 / REF;
  * today's balances (board 2026-12-20), the 7 plans, funded-slot limits (Builder 50K x1, 25K x2, 5 in all), spare evals that
    wait for a slot, and money windows Jan 2027 / Jan-Mar 2027 on the CME calendar from Mon 2026-12-21.

    python -X utf8 tools/quant/money_plan.py --build            # once: replay LIT + ATLAS to the newest bar (~40 s)
    python -X utf8 tools/quant/money_plan.py [--n 1000] [--jobs 3]   -> research/quant/money/results.json
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import math
import os
import sys
import time
from multiprocessing import Pool

import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
for p in (ROOT, os.path.join(ROOT, "tools"), os.path.join(ROOT, "tools", "money"), os.path.join(ROOT, "research", "aegis", "fleet")):
    if p not in sys.path:
        sys.path.insert(0, p)
sys.dont_write_bytecode = True

OUTDIR = os.path.join(ROOT, "research", "quant", "money")
FRESH_FILE = os.path.join(OUTDIR, "fresh_trades.json")
OUT = os.path.join(OUTDIR, "results.json")
FRESH_SPAN = ("2026-10-19", "2026-12-17")
START_DAY = "2026-12-21"
CONDS = ("H1", "H2", "FRESH", "REF")
COND_NAME = {"H1": "2026 Jan-Jun", "H2": "2026 Jul-Oct", "FRESH": "Oct 17-Dec 17 (fresh)", "REF": "2021-25"}
TICK = 0.25


# ================================================================================================ fresh trades (build once)
def _mae(entry_t, exit_t, d, entry, T, H, L):
    """worst open excursion in points (<= 0) from the 1m bars between entry and exit."""
    a = int(np.searchsorted(T, entry_t - 59, side="left"))
    z = int(np.searchsorted(T, exit_t, side="right"))
    if z <= a:
        return 0.0
    worst = (L[a:z].min() - entry) if d > 0 else (entry - H[a:z].max())
    return float(min(0.0, worst))


def build():
    """Replay LIT (live_model.json) over every session and ATLAS (live engine/second) after its stored book, as
    tools/refresh_backtests does, and keep the trades after the stored books in fresh_trades.json."""
    import pandas as pd
    from tools import refresh_backtests as R
    from tools import export_backtest as EB
    from tools import lit_final as F
    from engine import lit as L
    lm = R._load("live_model.json")
    P = {**L.DEFAULTS, **(lm.get("lit") or {})}
    bt = R._load("research/lab/backtest_live.json")
    end = bt["trades"][-1]["day"]
    first = (bt.get("meta", {}).get("data") or {}).get("first_session") or bt["trades"][0]["day"]
    M, C = F.market(P["ref"], P["extra_boxes"])
    sess = sorted({str(d) for d, w in zip(M.dates, M.dow) if w < 5 and str(d) >= first})
    T = sorted(F.run(P, sess), key=lambda t: t["entry_t"])
    cand = {(z["i"], z["dir"]): z for z in C}
    rows = [EB.lit_row(t, cand[(t["i"], t["dir"])], P, lm.get("label") or "LIT") for t in T]
    lit_new = [r for r in rows if r["day"] > "2026-10-16"]
    A = R.atlas([r for r in rows if r["day"] > end])
    b = pd.read_csv(os.path.join(ROOT, "data", "NQ_1m.csv"), usecols=["time", "high", "low"])
    T1, H1, L1 = b["time"].values, b["high"].values, b["low"].values
    out = {"built": dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%d %H:%M UTC"), "data_to": sess[-1],
           "lit_rerun_n": len(rows), "lit_stored_n": len(bt["trades"]), "atlas_parity_ok": A["ok"], "lit": [], "atlas": []}
    for r in lit_new:
        d = 1 if r["side"] == "LONG" else -1
        ex = {"TIME": "EOD"}.get(r["exit"], r["exit"])
        out["lit"].append({"day": r["day"], "entry_t": int(r["entry_t"]), "exit_t": int(r["exit_t"]), "dir": d,
                           "risk": float(r["risk_pts"]), "tgt": abs(float(r["target"]) - float(r["entry"])),
                           "pts": round((float(r["exit_price"]) - float(r["entry"])) * d, 4),
                           "w1": round(_mae(r["entry_t"], r["exit_t"], d, float(r["entry"]), T1, H1, L1), 4), "exit": ex})
    for t in A["trades"]:
        d = int(t["dir"])
        out["atlas"].append({"day": t["day"], "entry_t": int(t["entry_t"]), "exit_t": int(t["exit_t"]), "dir": d,
                             "risk": abs(float(t["entry"]) - float(t["stop"])), "tgt": abs(float(t["target"]) - float(t["entry"])),
                             "pts": round((float(t["exit"]) - float(t["entry"])) * d, 4),
                             "w1": round(_mae(t["entry_t"], t["exit_t"], d, float(t["entry"]), T1, H1, L1), 4),
                             "exit": t["exit_kind"], "src": {"EMA": "EMA", "MACD": "MD", "S/R": "SR"}.get(t["member"], t["member"])})
    os.makedirs(OUTDIR, exist_ok=True)
    with open(FRESH_FILE, "w", encoding="utf-8") as fh:
        json.dump(out, fh, indent=0)
    return out


# ================================================================================================ wire the fresh trades into the engine
_READY = {}


def atlas_priced(units):
    """ATLAS units at engine/costs slippage (atlas_fills.priced: 12 ticks entry, 10 ticks non-target exits; stored = 1 + 1),
    one position at a time and at most 2 a day (engine/account_b), the fleet_sim trade shape."""
    from engine import costs as C
    se, sx = C.ENTRY_SLIP_TICKS["ATLAS"], C.stop_slip_ticks("ATLAS")
    out, cur, busy, nday = [], None, 0, 0
    for u in sorted(units, key=lambda x: x["entry_t"]):
        if u["day"] != cur:
            cur, busy, nday = u["day"], 0, 0
        if u["entry_t"] < busy or nday >= 2:
            continue
        busy, nday = u["exit_t"], nday + 1
        ex = 0.0 if str(u["exit"]).upper().startswith("TARGET") else (sx - 1) * TICK
        pts = float(u["pts"]) - (se - 1) * TICK - ex
        w1 = min(0.0, float(u["w1"]) - (se - 1) * TICK, pts)
        out.append({"day": u["day"], "risk": float(u["risk"]), "tgt": float(u["tgt"]) or None, "pts": round(pts, 4), "w1": round(w1, 4),
                    "entry_t": int(u["entry_t"]), "exit_t": int(u["exit_t"]), "dir": int(u["dir"]), "strat": "ATLAS", "src": u["src"]})
    return out


def clean(fr, last_day=FRESH_SPAN[1]):
    """Trades to last_day only (the brief: bot trades through 12-17). The worst open excursion from 1m bars includes the parts of
    the entry / exit bars outside the trade, so it is clipped to the stop + 1 tick (a stop caps the open loss) and to the
    closed result."""
    out = {**fr, "data_to": min(fr["data_to"], last_day)}
    for b in ("lit", "atlas"):
        out[b] = [{**t, "w1": round(min(0.0, t["pts"], max(float(t["w1"]), -(float(t["risk"]) + TICK))), 4)}
                  for t in fr[b] if t["day"] <= last_day]
    return out


def setup(fresh=None):
    """Load fleet_sim with the stored books + the fresh trades; adds U.SPAN['FRESH']; calendar from START_DAY. Idempotent."""
    if _READY:
        return _READY["FS"]
    import account4_sim as A4
    import atlas_risk as AR
    import stack_one_account as SOA
    import uprisk as U
    import fleet_sim as FS
    fr = clean(fresh if fresh is not None else json.load(open(FRESH_FILE, encoding="utf-8")))
    S, BY = A4.load()
    S, BY = list(S), [list(x) for x in BY]
    last = S[-1]
    new_days = sorted({t["day"] for t in fr["lit"]} | {t["day"] for t in fr["atlas"]} | set(_weekdays(last, fr["data_to"])))
    new_days = [d for d in new_days if d > last]
    by = {}
    for t in fr["lit"]:
        by.setdefault(t["day"], []).append({**t, "risk_pts": t["risk"], "tgt_pts": t["tgt"], "size_mult": 1.0, "ref": False})
    for d in new_days:
        S.append(d)
        BY.append(sorted(by.get(d, []), key=lambda x: x["entry_t"]))
    A4._D.clear()
    A4._D.update(S=S, BY=BY)
    new_atlas = atlas_priced([t for t in fr["atlas"]])
    orig = AR.rapid_patch

    def patched(T):
        orig(T)
        base = SOA._atlas()
        last_a = max(t["day"] for t in base)
        SOA._atlas = lambda: base + [t for t in new_atlas if t["day"] > last_a]
        SOA._D.clear()
    AR.rapid_patch = patched
    U.SPAN["FRESH"] = FRESH_SPAN
    FS.HOL_START = START_DAY
    FS._CAL.clear()
    FS._D.clear()
    FS._PATHS.clear()
    FS.load()
    _READY["FS"] = FS
    return FS


def _weekdays(a, z):
    from engine import cme_calendar as CC
    d, out = dt.date.fromisoformat(a) + dt.timedelta(days=1), []
    while d.isoformat() <= z:
        if d.weekday() < 5 and not CC.full_closure(d):
            out.append(d.isoformat())
        d += dt.timedelta(days=1)
    return out


# ================================================================================================ plans
PRICE = {"b50": 91.80, "b25": 63.00, "r25": 97.20}
CAPS = {"b50": 1, "b25": 2, "r25": 3}
TOTAL_FUNDED = 5
LIT_ATLAS = ("LIT", "ATLAS")

# slot -> (kind, stage, book, ATLAS eval multiplier on a Builder eval)
BASE = {"Z50": ("b50", "eval", LIT_ATLAS, 0.5), "A25": ("b25", "funded", ("ATLAS",), 0.5), "Z25": ("b25", "eval", LIT_ATLAS, 0.5)}
RAPIDS = {"R1": ("r25", "eval", LIT_ATLAS, 0.5), "R2": ("r25", "eval", LIT_ATLAS, 0.5)}
PLANS = {
    "A": dict(BASE),
    "A+R": {**BASE, **RAPIDS},
    "A-LIT": {**BASE, "Z50": ("b50", "eval", ("LIT",), 0.5), "Z25": ("b25", "eval", ("LIT",), 0.5)},
    "B1": {**BASE, "X25a": ("b25", "eval", ("ATLAS",), 1.0)},
    "B2": {**BASE, "X50": ("b50", "eval", LIT_ATLAS, 0.5)},
    "B3": {**BASE, "X25a": ("b25", "eval", ("ATLAS",), 1.0), "X25b": ("b25", "eval", ("ATLAS",), 1.0),
           "X50": ("b50", "eval", LIT_ATLAS, 0.5)},
    "C": {**BASE, "Z50": ("b50", "eval", LIT_ATLAS, 1.0)},
}
PLAN_NAME = {"A": "A today (Rapids closed 12-22)", "A+R": "A + both Rapids survive", "A-LIT": "A, LIT only on the evals",
             "B1": "A + 1 Builder 25K (ATLAS)", "B2": "A + 1 Builder 50K (LIT+ATLAS)",
             "B3": "A + 2x25K (ATLAS) + 1x50K", "C": "C both bots full size on the 50K"}
REBUY = {"r25": False, "b50": True, "b25": True}


def make_acct(FS, slot, spec, fp=250.0):
    kind, stage, book, mult = spec

    class Acct(FS.Acct):
        def _want_eval(self, t, room):
            if t["strat"] == "ATLAS" and not self.rapid and abs(self.amult - 0.5) > 1e-9:
                if room < 200.0:
                    return 0
                q0 = self._lit_eval_q(t, room)
                q = max(1, int(math.floor(q0 * self.amult))) if q0 > 0 else 0
                return max(0, int(self._dll_guard(q, t)))
            return super()._want_eval(t, room)
    a = Acct(slot, kind, stage, book=book, fp=fp)
    a.amult = mult
    a.spec = spec
    return a


def start_state(FS, plan, fp=250.0):
    """Board 2026-12-20 10:45 ET (PC live). Peaks / floors: NinjaTrader (Z50, A25), PC day-by-day record (Z25 = profit - room,
    Rapids: the 12-10 floors, balances lower since). Session counts = 12-10 counts + 7 sessions."""
    P = PLANS[plan]
    A = {}
    for s, spec in P.items():
        A[s] = make_acct(FS, s, spec, fp)
    z = A["Z50"]
    z.bal, z.peak, z.floor, z.s, z.dtr, z.best = 1456.0, 2079.0, 79.0, 46, 26, 1014.0
    a = A["A25"]
    a.bal, a.peak, a.floor, a.s, a.dtr = 532.0, 883.0, -117.0, 25, 10
    a.cyc, a.cyc_start = [676.0, -144.0], 0.0
    z = A["Z25"]
    z.bal, z.peak, z.floor, z.s, z.dtr, z.best = 338.0, 881.0, -119.0, 22, 9, 338.0
    if "R1" in A:
        r = A["R1"]
        r.bal, r.peak, r.floor, r.s, r.dtr, r.best = 231.0, 376.0, -624.0, 20, 8, 338.0
        r = A["R2"]
        r.bal, r.peak, r.floor, r.s, r.dtr, r.best = -111.0, 12.0, -988.0, 11, 4, 20.0
    return A


def _funded_ok(A, kind, strict):
    fund = [a for a in A.values() if a.stage == "funded" and not a.dead]
    if len(fund) >= TOTAL_FUNDED:
        return False
    if strict and kind in ("b50", "b25"):
        return sum(1 for a in fund if a.kind in ("b50", "b25")) < 1
    return sum(1 for a in fund if a.kind == kind) < CAPS[kind]


def run_path(FS, plan, seq, horizon=126, strict=False, fp=250.0, hol="A", start=None, rebuy=None):
    """One market path through the plan. -> dict of events by session index k (0 = Mon 2026-12-21).
    Parity hooks (tests only): hol=None (no CME calendar), start=fleet dict, rebuy={kind: bool}."""
    A = start if start is not None else start_state(FS, plan, fp)
    rb = {**REBUY, **(rebuy or {})}
    waiting = []                         # slots whose eval passed and wait for a funded slot
    res = {"cash": [], "fees": [], "pass": [], "fail": [], "lost": [], "first": {}, "worst_day": 0.0}
    for s, spec in PLANS[plan].items():
        if s.startswith("X"):            # the plan's new evals, bought on day 1
            res["fees"].append((0, PRICE[spec[0]]))
    for k, si in enumerate(seq[:horizon]):
        lit_dir, lit_until = 0, 0
        ts_day, nm = FS.hol_session(si, k, hol, None, None)
        for t in ts_day:
            if t["strat"] == "ATLAS" and lit_dir and t["dir"] != lit_dir and t["entry_t"] < lit_until:
                continue
            took = False
            for a in A.values():
                if a.stage in ("passed", "closed"):
                    continue
                tv = t
                if a.rapid and a.stage == "funded":
                    tv = nm.get((t["strat"], t["entry_t"]))
                    if tv is None:
                        continue
                q = a.want(tv)
                if q > 0:
                    a.book_trade(tv, q)
                    took = True
            if took and t["strat"] == "LIT":
                lit_dir, lit_until = t["dir"], int(t["exit_t"])
        res["worst_day"] = min(res["worst_day"], sum(a.cum for a in A.values() if a.stage not in ("passed", "closed")))
        for s in list(A):
            a = A[s]
            if a.stage in ("passed", "closed"):
                continue
            ev = a.end_day()
            if ev is None:
                continue
            spec = a.spec
            if isinstance(ev, tuple):
                _, cash, closed, gross = ev
                res["cash"].append((k, cash, s))
                if closed:               # payout #4: the bot stops there; the slot re-buys an eval
                    A[s] = _rebuy(FS, s, spec, res, k, fp)
                continue
            if ev == "pass":
                res["pass"].append((k, s))
                res["first"].setdefault(s, ("pass", k + 1))
                p = make_acct(FS, s, (spec[0], "passed", spec[2], spec[3]), fp)
                p.stage = "passed"
                A[s] = p
                waiting.append(s)
                continue
            if a.stage == "eval":
                res["fail"].append((k, s))
                res["first"].setdefault(s, ("fail", k + 1))
            else:
                res["lost"].append((k, s))
            if rb[a.kind]:
                A[s] = _rebuy(FS, s, spec, res, k, fp)
            else:
                d = make_acct(FS, s, spec, fp)
                d.dead = "closed"
                d.stage = "closed"
                A[s] = d
        for s in list(waiting):          # passed evals take a free funded slot (MFFU paperwork: trading 2 sessions later)
            a = A[s]
            if _funded_ok(A, a.kind, strict):
                f = make_acct(FS, s, (a.spec[0], "funded", a.spec[2], a.spec[3]), fp)
                f.wait = FS.GAP
                A[s] = f
                waiting.remove(s)
    res["end_funded"] = sum(1 for a in A.values() if a.stage == "funded" and not a.dead)
    res["end_waiting"] = len(waiting)
    return res


def _rebuy(FS, s, spec, res, k, fp):
    res["fees"].append((k, PRICE[spec[0]]))
    a = make_acct(FS, s, (spec[0], "eval", spec[2], spec[3]), fp)
    a.wait = 1
    return a


# ================================================================================================ summary
def windows(FS, horizon):
    cal = FS.calendar(horizon)
    ks = {"dec": [k for k, (d, _) in enumerate(cal) if d < "2027-01-01"],
          "jan": [k for k, (d, _) in enumerate(cal) if "2027-01-01" <= d < "2027-02-01"],
          "q1": [k for k, (d, _) in enumerate(cal) if "2027-01-01" <= d < "2027-04-01"],
          "to_mar": [k for k, (d, _) in enumerate(cal) if d < "2027-04-01"]}
    return {w: (min(v), max(v)) for w, v in ks.items() if v}, cal


def summarize(FS, plan, rows, horizon=126):
    W, cal = windows(FS, horizon)
    n = len(rows)

    def net(r, lo, hi):
        return sum(c for k, c, _ in r["cash"] if lo <= k <= hi) - sum(f for k, f in r["fees"] if lo <= k <= hi)

    def stats(v):
        v = np.asarray(v, dtype=float)
        return {"mean": round(float(v.mean())), "p50": round(float(np.percentile(v, 50))), "p10": round(float(np.percentile(v, 10))),
                "p5": round(float(np.percentile(v, 5))), "min": round(float(v.min())), "max": round(float(v.max())),
                "p_below0": round(100.0 * float(np.mean(v < 0)), 1)}
    out = {"plan": plan, "name": PLAN_NAME[plan], "n": n, "sessions": {w: [cal[a][0], cal[b][0], b - a + 1] for w, (a, b) in W.items()}}
    for w, (a, b) in W.items():
        out["net_" + w] = stats([net(r, a, b) for r in rows])
    mo = horizon / 21.0
    cash = np.array([sum(c for _, c, _ in r["cash"]) for r in rows])
    fees = np.array([sum(f for _, f in r["fees"]) for r in rows])
    out["cash_mo_6m"] = round(float(cash.mean()) / mo)
    out["fees_mo_6m"] = round(float(fees.mean()) / mo, 1)
    out["net_mo_6m"] = round(float((cash - fees).mean()) / mo)
    out["net_6m"] = stats(cash - fees)
    npass = np.array([len(r["pass"]) for r in rows])
    out["fee_per_pass"] = round(float(fees.sum() / max(1, npass.sum())), 0)
    out["passes_6m"] = round(float(npass.mean()), 2)
    out["lost_6m_any"] = round(100.0 * float(np.mean([len(r["lost"]) > 0 for r in rows])), 1)
    out["lost_6m_mean"] = round(float(np.mean([len(r["lost"]) for r in rows])), 2)
    out["fails_6m_mean"] = round(float(np.mean([len(r["fail"]) for r in rows])), 2)
    out["worst_day_p5"] = round(float(np.percentile([r["worst_day"] for r in rows], 5)))
    out["first_cash_med"] = _med([min([k for k, _, _ in r["cash"]], default=None) for r in rows])
    out["no_cash_by_mar"] = round(100.0 * float(np.mean([not any(k <= W["to_mar"][1] for k, _, _ in r["cash"]) for r in rows])), 1)
    ev = {}
    for s, spec in PLANS[plan].items():
        if spec[1] != "eval":
            continue
        f = [r["first"].get(s) for r in rows]
        pk = [x[1] for x in f if x and x[0] == "pass"]
        ev[s] = {"pass_6m": round(100.0 * len(pk) / n, 1), "fail_6m": round(100.0 * sum(1 for x in f if x and x[0] == "fail") / n, 1),
                 "pass_by_jan31": round(100.0 * sum(1 for x in pk if x - 1 <= W["jan"][1]) / n, 1),
                 "med_sessions": _med(pk)}
    out["evals"] = ev
    out["end_funded"] = round(float(np.mean([r["end_funded"] for r in rows])), 2)
    out["end_waiting"] = round(float(np.mean([r["end_waiting"] for r in rows])), 2)
    return out


def _med(v):
    v = [x for x in v if x is not None]
    return float(np.median(v)) if v else None


# ================================================================================================ bot stats per condition (per 1 MNQ)
def bot_stats(FS):
    import uprisk as U
    D = FS.load()
    S = D["S"]
    out = {}
    for c in CONDS:
        a, z = U.SPAN[c]
        idx = [i for i, d in enumerate(S) if a <= d <= z]
        weeks = len(idx) / 5.0
        for bot in ("LIT", "ATLAS"):
            usd = []
            day = []
            for i in idx:
                dd = 0.0
                for t in D["base"][i]:
                    if t["strat"] == bot:
                        x = t["pts"] * 2.0 - 1.90
                        usd.append(x)
                        dd += x
                day.append(dd)
            u = np.array(usd)
            eq = np.cumsum(day)
            mdd = float((eq - np.maximum.accumulate(np.concatenate([[0.0], eq]))[1:]).min()) if len(eq) else 0.0
            gw, gl = u[u > 0].sum(), -u[u < 0].sum()
            out[f"{bot}_{c}"] = {"trades": int(len(u)), "per_week": round(len(u) / weeks, 2), "win_pct": round(100.0 * float(np.mean(u > 0)), 1),
                                 "pf": round(float(gw / gl), 2) if gl else None, "net_1mnq": round(float(u.sum())),
                                 "per_month_1mnq": round(float(u.sum()) / (len(idx) / 21.0)), "max_dd_1mnq": round(mdd)}
    return out


# ================================================================================================ run
def job(args):
    plan, cond, n, horizon, strict = args
    FS = setup()
    P = FS.paths(cond, n, horizon)
    rows = [run_path(FS, plan, seq, horizon, strict) for seq in P]
    return (plan, cond, strict), summarize(FS, plan, rows, horizon)


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--build", action="store_true")
    ap.add_argument("--n", type=int, default=1000)
    ap.add_argument("--jobs", type=int, default=3)
    ap.add_argument("--horizon", type=int, default=126)
    ap.add_argument("--plans", default=",".join(PLANS))
    ap.add_argument("--out", default=OUT)
    a = ap.parse_args(argv)
    if a.build:
        b = build()
        print(f"fresh trades: LIT {len(b['lit'])}, ATLAS {len(b['atlas'])}, data to {b['data_to']}, atlas parity {b['atlas_parity_ok']}")
        return 0
    t0 = time.time()
    plans = a.plans.split(",")
    jobs = [(p, c, a.n, a.horizon, False) for p in plans for c in CONDS]
    jobs += [(p, c, a.n, a.horizon, True) for p in ("A", "A+R") if p in plans for c in CONDS]
    FS = setup()
    res = {"meta": {"prereg": "research/quant/money/PREREG.md", "n": a.n, "horizon": a.horizon, "start": START_DAY,
                    "conditions": COND_NAME, "plans": PLAN_NAME, "fresh_span": FRESH_SPAN,
                    "built": dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%d %H:%M UTC")},
           "bots": bot_stats(FS), "runs": {}}
    with Pool(a.jobs) as pool:
        for (plan, cond, strict), s in pool.imap_unordered(job, jobs):
            key = f"{plan}|{cond}" + ("|strict" if strict else "")
            res["runs"][key] = s
            print(f"{key:18s} jan {s['net_jan']['mean']:>6} q1 {s['net_q1']['mean']:>7} (p5 {s['net_q1']['p5']:>6}) 6m/mo {s['net_mo_6m']:>6} "
                  f"lost {s['lost_6m_any']:>5}%  {time.time() - t0:.0f}s", flush=True)
    with open(a.out, "w", encoding="utf-8") as fh:
        json.dump(res, fh, indent=1, sort_keys=True)
    print(f"-> {os.path.relpath(a.out, ROOT)} in {time.time() - t0:.0f}s")
    return 0




# ================================================================================================ tables (markdown)
def _m(x):
    return "-" if x is None else (f"-${abs(x):,.0f}" if x < 0 else f"${x:,.0f}")


def tables(res):
    """research/quant/money/TABLES.md from results.json."""
    R = res["runs"]
    L = ["# January money plan: all numbers (generated by tools/quant/money_plan.py --report; 1,000 paths each)", "",
         "Net = payouts paid to the owner (after MFFU's split) minus eval fees. Jan = Jan 4-29 2027 (20 sessions), Jan-Mar = 63",
         "sessions; paths start Mon 2026-12-21 from today's balances. 'Lost' = at least one funded account blown within 6 months.", ""]
    for c in CONDS:
        L += [f"## Market like {COND_NAME[c]}", "",
              "| Plan | Jan net | Jan-Mar net | Jan-Mar worst 10% / 5% / worst | P(Jan-Mar < $0) | 6-mo cash/mo | 6-mo net/mo | Fees per pass "
              "| Lost in 6 mo | Evals: pass in 6 mo / median sessions / passed by Jan 29 |",
              "|---|---|---|---|---|---|---|---|---|---|"]
        for p in PLANS:
            s = R.get(f"{p}|{c}")
            if not s:
                continue
            ev = "; ".join(f"{k} {e['pass_6m']:.0f}% / {e['med_sessions'] if e['med_sessions'] is not None else '-'} / {e['pass_by_jan31']:.0f}%"
                           for k, e in s["evals"].items())
            q = s["net_q1"]
            L.append(f"| {PLAN_NAME[p]} | {_m(s['net_jan']['mean'])} | {_m(q['mean'])} | {_m(q['p10'])} / {_m(q['p5'])} / {_m(q['min'])} "
                     f"| {q['p_below0']}% | {_m(s['cash_mo_6m'])} | {_m(s['net_mo_6m'])} | {_m(s['fee_per_pass'])} "
                     f"| {s['lost_6m_any']}% ({s['lost_6m_mean']}) | {ev} |")
        L.append("")
    L += ["## Sensitivity: MFFU's stricter page (one Builder funded account per person)", "",
          "| Plan | Market | Jan net | Jan-Mar net | Jan-Mar worst 5% | 6-mo net/mo |", "|---|---|---|---|---|---|"]
    for p in ("A", "A+R"):
        for c in CONDS:
            s = R.get(f"{p}|{c}|strict")
            if s:
                L.append(f"| {PLAN_NAME[p]} | {COND_NAME[c]} | {_m(s['net_jan']['mean'])} | {_m(s['net_q1']['mean'])} | "
                         f"{_m(s['net_q1']['p5'])} | {_m(s['net_mo_6m'])} |")
    L += ["", "## The bots alone, per 1 MNQ (costs in: $1.90 a micro + engine/costs slippage)", "",
          "| Bot | Market | Trades | Per week | Win % | PF | Net $ | $ / month | Max drawdown $ |", "|---|---|---|---|---|---|---|---|---|"]
    for b in ("LIT", "ATLAS"):
        for c in CONDS:
            s = res["bots"][f"{b}_{c}"]
            L.append(f"| {b} | {COND_NAME[c]} | {s['trades']} | {s['per_week']} | {s['win_pct']} | {s['pf']} | {_m(s['net_1mnq'])} | "
                     f"{_m(s['per_month_1mnq'])} | {_m(s['max_dd_1mnq'])} |")
    return "\n".join(L) + "\n"


if __name__ == "__main__":
    if "--report" in sys.argv:
        with open(OUT, encoding="utf-8") as fh:
            txt = tables(json.load(fh))
        with open(os.path.join(OUTDIR, "TABLES.md"), "w", encoding="utf-8") as fh:
            fh.write(txt)
        print("-> research/quant/money/TABLES.md")
        sys.exit(0)
    sys.exit(main())
