"""PAYOUT FAN CHART builder (team-payfan, 2026-11-28). CLOUD ONLY, PAPER RESEARCH: reads stored trade books, writes
tools/web_public/nq/payfan.json, never touches a live setting.

From each account's REAL balance today it plays the next 60 sessions 600 times (5-session blocks of the 2026 Jan-Oct market =
"2026-like market"), with the account's own strategy books and its live sizing (tools/uprisk + tools/money/builder_levers:
LIT eval/funded presets, ATLAS funded preset, the shared LIT+ATLAS book) under MFFU's rules (profit target / buffer / EOD
trailing MLL / soft DLL / 2 traded days / best day <= 50% / 48 h first wait / request at the plan max = today's habit).
Output: a 10 / 50 / 90 % fan of $ profit per session, the first-payout line, the median first-payout date, the blow-up chance.

    python -X utf8 tools/payfan_build.py [--n 600] [--state tools/web_public/nq/payfan_state.json]
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import sys
import time
import types

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tools", "money"))
try:                                           # tools/blitz25k_lib wants numba for BLITZ; the fan never uses BLITZ trades
    import numba  # noqa: F401
except ImportError:
    _nb = types.ModuleType("numba")
    _nb.njit = lambda *a, **k: (a[0] if a and callable(a[0]) else (lambda f: f))
    sys.modules["numba"] = _nb

import builder_levers as BL  # noqa: E402
import funded25 as F25  # noqa: E402
import payout25 as P25  # noqa: E402

U, SA, np = BL.U, BL.SA, BL.np
OUT = os.path.join(ROOT, "tools", "web_public", "nq", "payfan.json")
LANE = {"Zlarior 50K": "Builder 50K", "Zlarior 25K #2": "25K #2", "ATLAS 25K": "ATLAS 25K"}   # the deck's public lane names
OUT_PATHS = os.path.join(ROOT, "tools", "web_public", "nq", "payfan_paths.json")
H = 60                                         # sessions ahead
BLOCK = 5
CME_CLOSED = {"2026-11-26", "2026-12-25", "2027-01-01", "2027-03-26"}
ASK_MAX = {"builder25k": 1000.0, "builder50k": 2000.0}   # today's habit: request the plan max (research/payout/DESIGN.md erratum)

# Today's real numbers (STATE / research/writeups/payout-ready-2026-11-28.md, PC post of Nov 27 15:45 ET). The PC feed is stale from
# here, so they live in a small editable file (--state) that overrides these defaults.
STATE = {
    "asof": "2026-11-27",
    "accounts": {
        "ATLAS 25K": {"stage": "funded", "plan": "builder25k", "mix": "ATLAS", "profit": 401.0, "cycle_days": [514.0, -113.0],
                      "peak": 514.0, "note": "funded balance $401 (MFFU shows profit), 2 traded days, best day $514"},
        "Zlarior 50K": {"stage": "eval", "plan": "builder50k", "mix": "LIT", "profit": -523.0, "peak": 0.0, "sessions": 27,
                        "note": "eval -$523, needs +$3,000 then funds"},
        "Zlarior 25K #2": {"stage": "eval", "plan": "builder25k", "mix": "LIT+ATLAS", "profit": 19.0, "peak": 19.0, "sessions": 27,
                           "note": "eval +$19, needs +$1,500 then funds (LIT eval, LIT + ATLAS $250 funded)"},
    },
}


# dash-core 2026-12-03 (QA: the fan ran from Nov 27 balances while the accounts had moved): today's state comes from the PC's own
# signed status post (tools/board.py fetch_lite, the same feed the Accounts lane reads: board cards + the "mf" block), falling back
# to the state file / STATE only when that post is missing or the bot is stopped (a stopped bot posts its paper twin's numbers).
# Rapid EOD 25K: its rules are in docs/ACCOUNT_RULES.md but this simulator has no Rapid plan (uprisk.EPLAN = Builder only): left out.
LIVE_MAP = {  # mf row name prefix -> (state key, stage, plan, mix, start balance, MLL)
    "Zlarior 50K": ("Zlarior 50K", "eval", "builder50k", "LIT", 50000.0, 2000.0),
    "Zlarior 25K #2": ("Zlarior 25K #2", "eval", "builder25k", "LIT+ATLAS", 25000.0, 1000.0),
    "ATLAS 25K": ("ATLAS 25K", "funded", "builder25k", "ATLAS", 25000.0, 1000.0),
}


def _sessions_between(a: str, b: str) -> int:
    d, z, n = dt.date.fromisoformat(a), dt.date.fromisoformat(b), 0
    while d <= z:
        n += d.weekday() < 5 and d.isoformat() not in CME_CLOSED
        d += dt.timedelta(days=1)
    return n


def nt_best(start_day="2026-11-17"):   # the day it was funded
    """ATLAS's best real day since it was funded: the live rows of trading/trades.json (corrected to NinjaTrader), or None."""
    try:
        rows = json.load(open(os.path.join(ROOT, "tools", "web_public", "trading", "trades.json"), encoding="utf-8"))["trades"]
    except (OSError, ValueError, KeyError):
        return None
    by = {}
    for r in rows:
        if r.get("src") == "live" and r.get("ak") == "atlas25f" and r["day"] > start_day:
            by[r["day"]] = round(by.get(r["day"], 0.0) + float(r["usd"]), 2)
    return max(by.values()) if by else None


def first_session(asof: str) -> str:
    """The fan starts on the first session the bots trade: the day after the balance, or the end of the owner's pause (12-26: it said 'pass Jan 4' inside the pause)."""
    day = (dt.date.fromisoformat(asof) + dt.timedelta(days=1)).isoformat()
    try:
        until = json.load(open(os.path.join(ROOT, "tools", "web_public", "renaissance", "trading_state.json"), encoding="utf-8"))["pause"]["until"]
    except (OSError, ValueError, KeyError, TypeError):
        return day
    return max(day, str(until or day))


def live_state(lite=None):
    """{asof, accounts, source} from the PC's live post, or None (no post / bot stopped / nothing usable)."""
    try:
        import board as BD                     # tools/board.py (same folder)
        if lite is None:
            lite = BD.fetch_lite()
        if not isinstance(lite, dict) or BD.bot_stopped(lite):
            return None
    except Exception as e:  # noqa: BLE001  (offline cloud, no feed): the caller falls back
        print("live state: not read:", e.__class__.__name__)
        return None
    t = lite.get("t")
    if not isinstance(t, (int, float)):
        return None
    et = dt.datetime.fromtimestamp(t, dt.timezone(dt.timedelta(hours=-5)))   # ET (EST in Dec-Feb; the date is all we need)
    asof = et.date().isoformat()
    cards = {"Zlarior 50K": (lite.get("board") or {}).get("lit") or {}, "ATLAS 25K": (lite.get("board") or {}).get("atlas") or {}}
    accounts = {}
    for r in ((lite.get("mf") or {}).get("a") or []):
        nm = str(r.get("nm") or "")
        hit = next((k for k in LIVE_MAP if nm.startswith(k)), None)
        if not hit or "blitz" in nm.lower():
            continue
        key, stage, plan, mix, start, mll = LIVE_MAP[hit]
        eq = [float(x) for x in (r.get("eq") or []) if isinstance(x, (int, float))]
        card = cards.get(hit) or {}
        bal = card.get("balance")
        profit = round(float(bal) - start, 2) if isinstance(bal, (int, float)) else (eq[-1] if eq else None)
        if profit is None:
            continue
        floor = card.get("floor")
        peak = max([profit] + eq + ([float(floor) - start + mll] if isinstance(floor, (int, float)) else []))
        a = {"stage": stage, "plan": plan, "mix": mix, "profit": profit, "peak": round(peak, 2)}
        if stage == "funded":
            f = r.get("f") or {}
            cp, bd = f.get("cp"), f.get("bd")
            if not (isinstance(cp, (int, float)) and isinstance(bd, (int, float))):
                continue
            if abs(float(bd) - 676.2) < 1 and not f.get("pn"):         # 12-26: Dec 2 as the bot booked it; NinjaTrader paid -$1 that day
                bd, cp = nt_best() or bd, profit
            a["cycle_days"] = [float(bd), round(float(cp) - float(bd), 2)]
            a["note"] = (f"funded balance ${profit:,.0f} (MFFU shows profit) (PC post {asof})")
            # the tracker's best day (bd) is the bot's book, which held a $676 day the account never made (2026-12-02): never printed
        else:
            a["sessions"] = _sessions_between(str(r.get("sd") or asof), asof) if r.get("sd") else 0
            tgt = U.EPLAN[plan]["tgt"]
            a["note"] = f"eval {'+' if profit >= 0 else '-'}${abs(profit):,.0f}, needs +${tgt:,.0f} then funds (PC post {asof})"
        accounts[key] = a
    if not accounts:
        return None
    return {"asof": asof, "source": "PC status post (tools/board.py fetch_lite: board cards + mf block)", "accounts": accounts,
            "left_out": ["Rapid EOD 25K: no Rapid plan in the simulator (uprisk.EPLAN)"]}


def calendar(start: str, n: int):
    d, out = dt.date.fromisoformat(start), []
    while len(out) < n:
        if d.weekday() < 5 and d.isoformat() not in CME_CLOSED:
            out.append(d.isoformat())
        d += dt.timedelta(days=1)
    return out


def paths(S, n, seed=BL.A4.SEED_LIFE):
    a, z = U.span_ix(S, "H1")[0], U.span_ix(S, "H2")[1]       # 2026-01-01 .. 2026-10-16
    rng = np.random.default_rng(seed)
    P = []
    for _ in range(n):
        s = []
        while len(s) < H:
            b = int(rng.integers(a, z - BLOCK + 1))
            s.extend(range(b, b + BLOCK))
        P.append(s[:H])
    return P


def funded_obj(plan, z, a=None):
    f = P25.PolicyFunded(plan, U.UP25 if plan == "builder25k" else U.UP50, z, {"ask": ASK_MAX[plan]})
    if a:                                                   # inject today's real state
        f.bal, f.peak = float(a["profit"]), float(a["peak"])
        f.floor = min(max(-float(f.A["mll"]), f.peak - float(f.A["mll"])), float(f.A["lock"]))
        f.cyc = [float(x) for x in a["cycle_days"]]
        f.first_trade, f.elig_from = "2026-11-24", "2000-01-01"
    return f


def pct(M, q):
    return [round(float(x)) for x in np.percentile(M, q, axis=0)]


SAMPLE = 64


def sample(M, state):
    """dash-core 2026-12-03: 64 of the simulated paths themselves (evenly spaced over the run, $ rounded to 5), each with its end
    state: P = passed / paid, B = blown, A = still alive at the horizon. Drawn by the deck's Core as the fan of light."""
    n = len(M)
    idx = sorted({int(round(i)) for i in np.linspace(0, n - 1, min(SAMPLE, n))})
    return [{"r": state[i], "y": [int(5 * round(float(v) / 5)) for v in M[i]]} for i in idx]


def run_funded(name, a, BY, PP, dates):
    z = {"ATLAS": {"ATLAS": ("fq", None)}, "LIT": {"LIT": ("fq", None)},
         "LIT+ATLAS": {"LIT": ("fq", None), "ATLAS": ("stack", 250.0, 0.3)}}[a["mix"]]
    P = U.fplan(a["plan"])[0]
    line1 = float(P["buffer"]) + float(P["pay_min"])         # MFFU's smallest payout is possible here
    lineM = float(P["buffer"]) + float(P["pay_max"])         # today's habit: ask the full max
    M, first, dead, hit1, endst = [], [], 0, [], []
    for seq in PP:
        f = funded_obj(a["plan"], z, a)
        row, fk, h1, lost = [], None, None, False
        for k, si in enumerate(seq):
            ev, x = f.step(BY[si])
            if ev == "lost":
                lost = True
            if ev in ("paid", "grad") and fk is None:
                fk = k
            if h1 is None and f.bal + f.paid >= line1:
                h1 = k
            fl = f.floor if not f.pays else max(f.floor, f.A["lock"])
            row.append((fl if lost else f.bal) + f.paid)
            if lost:
                row += [row[-1]] * (len(seq) - k - 1)
                break
        M.append(row)
        dead += lost
        first.append(fk)
        hit1.append(h1)
        endst.append("B" if lost else "P" if fk is not None else "A")
    M = np.array(M)
    fk = [k for k in first if k is not None]
    h1 = [k for k in hit1 if k is not None]
    n = len(PP)
    return {"fan": {"p10": pct(M, 10), "p50": pct(M, 50), "p90": pct(M, 90)}, "paths": sample(M, endst),
            "lines": {"first_min": line1, "first_max": lineM, "floor": None},
            "p_first_by_end": round(100.0 * len(fk) / n, 1), "first_median_session": float(np.median(fk)) + 1 if fk else None,
            "first_p25_session": float(np.percentile(fk, 25)) + 1 if fk else None, "first_p75_session": float(np.percentile(fk, 75)) + 1 if fk else None,
            "p_line_min_by_end": round(100.0 * len(h1) / n, 1), "line_min_median_session": float(np.median(h1)) + 1 if h1 else None,
            "blowup_pct": round(100.0 * dead / n, 1), "paid_note": "fan = balance + payouts already taken (gross, before the 80% split)"}


def run_eval(name, a, BYe, BYf, z_f, PP, dates):
    E = U.EPLAN[a["plan"]]
    ecfg = U.ecfg_of(None, a["plan"])
    fcfg = U.F25 if a["plan"] == "builder25k" else U.F50
    M, first, passk, dead, funded_dead, endst = [], [], [], 0, 0, []
    for seq in PP:
        e = U.Eval(ecfg, a["plan"])
        e.bal, e.peak, e.s = float(a["profit"]), max(0.0, float(a["profit"]), float(a.get("peak", 0))), int(a.get("sessions", 0))
        e.floor = min(max(-E["mll"], e.peak - E["mll"]), E["lock"])
        row, st, wait, f, pk, fk, lost_e, lost_f = [], None, 0, None, None, None, False, False
        for k, si in enumerate(seq):
            if f is None and wait == 0 and st is None:
                st = e.step(BYe[si])
                if st == "pass":
                    pk, wait = k, U.GAP
                elif st in ("fail", "stuck", "reset"):
                    lost_e = True
                row.append(E["tgt"] if st == "pass" else (e.floor if lost_e else e.bal))
            elif st == "pass":
                row.append(E["tgt"])
                if f is None:
                    wait -= 1
                    if wait == 0:
                        f = funded_obj(a["plan"], z_f)
                else:
                    ev, x = f.step(BYf[si])
                    if ev in ("paid", "grad") and fk is None:
                        fk = k
                    if ev == "lost":
                        lost_f = True
                        f = None
                        st = "x"
            else:
                row.append(row[-1])
        M.append(row[:H])
        dead += lost_e or lost_f
        funded_dead += lost_f
        passk.append(pk)
        first.append(fk)
        endst.append("B" if (lost_e or lost_f) else "P" if pk is not None else "A")
    M = np.array(M)
    n = len(PP)
    pk = [k for k in passk if k is not None]
    fk = [k for k in first if k is not None]
    P = U.fplan(a["plan"])[0]
    return {"fan": {"p10": pct(M, 10), "p50": pct(M, 50), "p90": pct(M, 90)}, "paths": sample(M, endst),
            "lines": {"pass": E["tgt"], "floor": -E["mll"]},
            "p_pass_by_end": round(100.0 * len(pk) / n, 1), "pass_median_session": float(np.median(pk)) + 1 if pk else None,
            "p_first_by_end": round(100.0 * len(fk) / n, 1), "first_median_session": float(np.median(fk)) + 1 if fk else None,
            "first_p25_session": float(np.percentile(fk, 25)) + 1 if fk else None, "first_p75_session": float(np.percentile(fk, 75)) + 1 if fk else None,
            "blowup_pct": round(100.0 * dead / n, 1), "first_need": float(P["buffer"]) + float(P["pay_min"]),
            "paid_note": "fan = eval profit; it stays on the pass line once passed"}


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--n", type=int, default=600)
    ap.add_argument("--state", default=os.path.join(ROOT, "tools", "web_public", "nq", "payfan_state.json"))
    ap.add_argument("--no-save", action="store_true")
    ap.add_argument("--offline", action="store_true", help="do not read the PC post (state file / STATE defaults)")
    a = ap.parse_args(argv)
    import logging
    logging.getLogger("engine.sizing").setLevel(logging.ERROR)
    st = None if a.offline else live_state()
    if st:                                                   # today's real balances: keep them for the next offline run
        if not a.no_save:
            json.dump(st, open(a.state, "w", encoding="utf-8"), indent=1)
            print("wrote", os.path.relpath(a.state, ROOT), "from the PC post of", st["asof"])
    elif os.path.exists(a.state):
        st = json.load(open(a.state, encoding="utf-8"))
    else:
        st = STATE
    t0 = time.time()
    S = SA.data()["S"]
    PP = paths(S, a.n)
    BYa, BYl = BL.by_mix(("ATLAS",)), BL.by_mix(("LIT",))
    BYs, _ = F25.by_shared()
    first = first_session(st["asof"])
    dates = calendar(first, H)
    out = {"v": 1, "built": dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%d %H:%M UTC"), "asof": st["asof"], "n": a.n,
           "horizon": H, "dates": dates, "market": "2026-like market (blocks of the 2026 Jan-Oct sessions; an estimate, not a promise)",
           "rules": "MFFU Builder: target / buffer / EOD trailing MLL / soft DLL / 2 traded days / best day <= 50% / 48 h / request the plan max",
           "state_source": st.get("source", "STATE defaults / state file"), "left_out": st.get("left_out", []), "accounts": {}}
    for nm, ac in st["accounts"].items():
        if ac["stage"] == "funded":
            BY = {"ATLAS": BYa, "LIT": BYl, "LIT+ATLAS": BYs}[ac["mix"]]
            r = run_funded(nm, ac, BY, PP, dates)
        else:
            zf = {"LIT": {"LIT": ("fq", None)}, "LIT+ATLAS": {"LIT": ("fq", None), "ATLAS": ("stack", 250.0, 0.3)}}[ac["mix"]]
            r = run_eval(nm, ac, BYl, BYs if ac["mix"] == "LIT+ATLAS" else BYl, zf, PP, dates)
        r.update({"stage": ac["stage"], "plan": ac["plan"], "start_profit": ac["profit"], "note": ac.get("note", "")})
        for k in ("first_median_session", "first_p25_session", "first_p75_session", "pass_median_session", "line_min_median_session"):
            if r.get(k):
                r[k + "_date"] = dates[min(int(r[k]) - 1, H - 1)]
        if ac["stage"] == "funded" and not r.get("blowup_pct"):
            r["blowup_pct"] = None        # 0 of n paths is a gap in this small model, not "cannot be lost" (the money plan loses about 1 in 5)
        out["accounts"][nm] = r
        print(nm, {k: v for k, v in r.items() if k not in ("fan", "note", "lines")}, f"({time.time() - t0:.0f}s)", flush=True)
    if not a.no_save:
        # the sample paths go to their own file (the deck's Core loads it lazily); payfan.json stays small for the live payfan card
        pdoc = {"v": 1, "built": out["built"], "asof": out["asof"], "accounts": {LANE.get(k, k): r.pop("paths", []) for k, r in out["accounts"].items()}}   # lane names (deck rule)
        json.dump(out, open(OUT, "w", encoding="utf-8"), separators=(",", ":"))
        json.dump(pdoc, open(OUT_PATHS, "w", encoding="utf-8"), separators=(",", ":"))
        print("wrote", os.path.relpath(OUT, ROOT), "+", os.path.relpath(OUT_PATHS, ROOT))
    return 0


if __name__ == "__main__":
    sys.exit(main())
