"""Fleet money plan Dec 2026 - Mar 2027 (helper research 2026-12-02). PAPER RESEARCH ONLY: reads stored trades, buys nothing.

Which MFFU accounts to buy when (Rapid EOD 25K $97.20, Builder 25K $63, Builder 50K $91.80: the owner's real prices),
with which bot, and when to stop, to maximise cash to the owner net of NEW eval fees from Dec 3 2026 to Mar 31 2027.

Engine: research/fleet/fleet.py -> research/onebook/book.py -> research/plans/rank.py (real fills, costs in, MFFU rules from
research/lit/mffu_rules.json). Every account trades the SAME market path (copies win and lose together).
Calendar: the 83 real CME sessions Dec 3 - Mar 31 (engine/cme_calendar: Dec 25, Jan 1 closed; Dec 24, Jan 18, Feb 15,
Mar 26 early closes = only entries 20 min before the halt). Seasonal overlay (main): the roll weeks (Dec 7-11, Mar 8-12) and the
Dec 15 - Jan 5 stretch are filled with REAL days from those same windows of past years (one whole window of one year, in order),
because 2026 has no December sample and 2021-25 says those windows were weak. Everything else: 5-session block bootstrap from
the span (H1 = 2026 Jan-Jun, H2 = 2026 Jul-Oct, REF = 2021-11..2025-12).

    python -X utf8 research/fleetplan-2026-12-02/plan.py [--n 1000] [--jobs 4]   -> results.json
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import sys
import time
from multiprocessing import Pool
from zoneinfo import ZoneInfo

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "research", "fleet"))
import fleet as F  # noqa: E402
from engine import cme_calendar as C  # noqa: E402

B, R, U, SOA = F.B, F.R, F.U, F.SOA
ET = ZoneInfo("America/New_York")
OUT = os.path.join(HERE, "results.json")
PRICE = {"R25": 97.20, "B25": 63.00, "B50": 91.80}           # owner's real prices only
FUND_CAP = {"R25": 3, "B25": 2, "B50": 1}                     # MFFU sim-funded caps per plan; 5 in all
TOTAL_FUNDED, MAX_EVALS = 5, 10
QUEUE_MAX = 10       # a passed eval with no free funded slot waits at most 10 sessions, then counts as wasted (assumption)
RISK_TEAM = 7000.0   # sensitivity: MFFU's Risk team moves a Rapid live once it has paid this (their own example)
BOOK = {"R25": F.B03, "B25": "B03 LIT + ATLAS first-come", "B50": "B09 LIT eval, LIT + ATLAS once funded"}
CHECK = {"d30": dt.date(2027, 1, 1), "d60": dt.date(2027, 1, 31), "d90": dt.date(2027, 3, 2), "d120": dt.date(2027, 3, 31)}


# ------------------------------------------------------------------------------------------------ calendar + paths
def sessions():
    d, out = dt.date(2026, 12, 3), []
    while d <= dt.date(2027, 3, 31):
        if d.weekday() < 5 and not C.full_closure(d):
            out.append((d, C._early(d)))
        d += dt.timedelta(1)
    return out


CAL = sessions()
LEN = len(CAL)
CK = {k: max(i for i, (d, _) in enumerate(CAL) if d <= v) for k, v in CHECK.items()}


def _win(d):
    if dt.date(2026, 12, 7) <= d <= dt.date(2026, 12, 11) or dt.date(2027, 3, 8) <= d <= dt.date(2027, 3, 12):
        return "roll"
    if d >= dt.date(2026, 12, 15) and d <= dt.date(2027, 1, 5):
        return "hol"
    return None


def _pools(S):
    """Past windows as whole runs: hol = Dec 15 - Jan 5 of each year; roll = Mon-Fri of the week of the CME roll date (8 days
    before the 3rd Friday of Mar / Jun / Sep / Dec, the date the bot's code rolls)."""
    dates = [dt.date.fromisoformat(s) for s in S]
    hol, roll = {}, {}
    for i, d in enumerate(dates):
        y = d.year if d.month == 12 else d.year - 1
        if (d.month == 12 and d.day >= 15) or (d.month == 1 and d.day <= 5):
            hol.setdefault(y, []).append(i)
        if d.month in (3, 6, 9, 12):
            f3 = C._nth_weekday(d.year, d.month, 4, 3) if hasattr(C, "_nth_weekday") else None
            rd = f3 - dt.timedelta(8)
            mon = rd - dt.timedelta(rd.weekday())
            if mon <= d <= mon + dt.timedelta(4):
                roll.setdefault((d.year, d.month), []).append(i)
    hol = [v for v in hol.values() if len(v) >= 8]
    roll = [v for v in roll.values() if len(v) >= 4]
    return hol, roll


def paths(S, span, n, seed, overlay=True):
    a, z = U.span_ix(S, span)
    hol, roll = _pools(S)
    roll_span = [r for r in roll if a <= r[0] < z] or roll        # 2026 has roll weeks in Mar / Jun / Sep: use them in H1 / H2
    rng = np.random.default_rng(seed)
    P = []
    for _ in range(n):
        s = []
        while len(s) < LEN:
            b = int(rng.integers(a, z - U.BLOCK + 1))
            s.extend(range(b, b + U.BLOCK))
        s = s[:LEN]
        if overlay:
            h = hol[int(rng.integers(len(hol)))]
            hk = 0
            rw = None
            for i, (d, _) in enumerate(CAL):
                w = _win(d)
                if w == "hol":
                    s[i] = h[hk % len(h)]
                    hk += 1
                elif w == "roll":
                    if rw is None or (i > 0 and _win(CAL[i - 1][0]) != "roll"):
                        rw, rk = roll_span[int(rng.integers(len(roll_span)))], 0
                    s[i] = rw[rk % len(rw)]
                    rk += 1
        P.append(s)
    return P


def _cut(ts, early):
    """CME early close: the bot only enters up to 20 minutes before the halt (flat by the halt)."""
    if not early:
        return ts
    lim = early - 20
    out = []
    for t in ts:
        e = dt.datetime.fromtimestamp(t["entry_t"], ET)
        m = e.hour * 60 + e.minute
        if e.hour < 18 and m < lim:
            out.append(t)
    return out


# ------------------------------------------------------------------------------------------------ accounts
class Acct:
    __slots__ = ("key", "sp", "e", "f", "wait", "q", "fresh", "born", "paid")

    def __init__(self, key, sp, e=None, f=None, fresh=False, born=0):
        self.key, self.sp, self.e, self.f, self.wait, self.q, self.fresh, self.born, self.paid = key, sp, e, f, 0, 0, fresh, born, 0.0


def spec(key, book):
    return F.spec(key, book, "P4")          # P4 = a Builder is closed after its 4th payout (never the 5th = live move)


def start_fleet():
    """The owner's 4 MFFU accounts on 2026-12-02 (board 12:49 ET; sunk cost, no fee counted)."""
    out = []
    sp = spec("B50", "B09 LIT eval, LIT + ATLAS once funded")       # Zlarior 50K eval: $52,079, room $2,002, $921 to pass
    e = sp["ev"]()
    e.bal, e.peak, e.floor, e.s, e.dtr, e.best = 2079.0, 2079.0, 77.0, 20, 15, 900.0
    out.append(Acct("B50", sp, e=e))
    sp = spec("B25", "B01 LIT only")                                 # Zlarior 25K #2 eval: $618 to pass
    e = sp["ev"]()
    e.bal, e.peak, e.floor, e.s, e.dtr, e.best = 882.0, 882.0, -118.0, 10, 6, 400.0
    out.append(Acct("B25", sp, e=e))
    sp = spec("B25", "B02 ATLAS only")                               # ATLAS 25K funded: +$883, $467 to the first payout
    f = sp["fund"]()
    f.bal, f.peak, f.floor = 883.0, 883.0, -117.0
    out.append(Acct("B25", sp, f=f))
    sp = spec("R25", F.B03)                                          # Rapid EOD 25K eval: $1,131 to pass (best day $304)
    e = sp["ev"]()
    e.bal, e.peak, e.floor, e.s, e.dtr, e.best = 369.0, 471.0, -529.0, 8, 5, 304.0
    out.append(Acct("R25", sp, e=e))
    return out


# ------------------------------------------------------------------------------------------------ plans
JAN6 = min(i for i, (d, _) in enumerate(CAL) if d >= dt.date(2027, 1, 6))
# start: first session index buying is allowed (the dead-in-a-row count starts there too)
# rapid_now: Rapids bought on Dec 3 (or on the start day) | rapid_keep: keep this many Rapids open (evals + funded + queued); on_pass: buy one when a Rapid
# passes (else re-buy on any Rapid death) | b25 / b50: re-buy Builders that die or close | stop3: stop all buying after 3 dead
# accounts in a row (a payout resets the count) | spare: also keep 1 Rapid eval in the pipeline while all Rapid funded slots are full
PLANS = {
    "A hold: buy nothing": dict(rapid_now=0, rapid_keep=0),
    "B 1 Rapid now, +1 each time a Rapid passes": dict(rapid_now=1, rapid_keep=3, on_pass=True),
    "C 2 Rapids now, +1 each time a Rapid passes": dict(rapid_now=2, rapid_keep=3, on_pass=True),
    "D max Rapids: 2 now, re-buy every dead Rapid (keep 3)": dict(rapid_now=2, rapid_keep=3),
    "E max Rapids + 1 spare eval in the pipeline": dict(rapid_now=2, rapid_keep=3, spare=True),
    "F 2 Rapids now, re-buy dead Rapids, STOP after 3 dead in a row": dict(rapid_now=2, rapid_keep=3, stop3=True),
    "G Builder 25Ks only (re-buy dead / closed Builders)": dict(rapid_now=0, rapid_keep=0, b25=True, b50=True),
    "H wait to Jan 6, then max Rapids (keep 3)": dict(rapid_now=2, rapid_keep=3, start=JAN6),
    "I wait to Jan 6, then max Rapids + re-buy Builders": dict(rapid_now=2, rapid_keep=3, b25=True, b50=True, start=JAN6),
    "J wait to Jan 6, max Rapids, STOP after 3 dead in a row": dict(rapid_now=2, rapid_keep=3, stop3=True, start=JAN6),
    "K 2 Rapids now, re-buy every dead Rapid + re-buy Builders": dict(rapid_now=2, rapid_keep=3, b25=True, b50=True),
    "L K + STOP after 3 dead in a row": dict(rapid_now=2, rapid_keep=3, b25=True, b50=True, stop3=True),
}


def run_path(seq, plan, rteam=False):
    P = PLANS[plan]
    accts = start_fleet()
    fees = owner = 0.0
    streak, stopped, live = 0, False, None
    cum = {}
    fee_peak = 0.0
    deaths = []
    buys = 0
    fresh_log = []          # (key, outcome, sessions) for evals bought in this run
    wasted = 0

    def count(key=None, kind=None):
        n = 0
        for a in accts:
            if key and a.key != key:
                continue
            st = "e" if a.e is not None else ("q" if a.q else "f")
            if kind is None or st in kind:
                n += 1
        return n

    def buy(key, k):
        nonlocal fees, buys
        if stopped or live or count(kind="e") >= MAX_EVALS:
            return False
        sp = spec(key, BOOK[key])
        accts.append(Acct(key, sp, e=sp["ev"](), fresh=True, born=k))
        fees += PRICE[key]
        buys += 1
        return True

    pass_flag = 0
    for k, si in enumerate(seq):
        early = CAL[k][1]
        # ---- buy (morning of session k)
        st0 = P.get("start", 0)
        if k == st0:
            streak = 0
        if not live and not stopped and k >= st0:
            if k == st0:
                for _ in range(P.get("rapid_now", 0)):
                    buy("R25", k)
            rk = P.get("rapid_keep", 0)
            if rk:
                nr = count("R25")
                if P.get("on_pass"):
                    while pass_flag > 0 and nr < rk:
                        buy("R25", k)
                        nr += 1
                        pass_flag -= 1
                    pass_flag = 0
                else:
                    while nr < rk and buy("R25", k):
                        nr += 1
                    if P.get("spare") and count("R25", "fq") >= FUND_CAP["R25"] and count("R25", "e") == 0:
                        buy("R25", k)
            if P.get("b25"):
                while count("B25") < 2 and buy("B25", k):
                    pass
            if P.get("b50") and count("B50") < 1:
                buy("B50", k)
        fee_peak = max(fee_peak, fees)
        # ---- trade the day
        keep = []
        for a in accts:
            if live:
                keep.append(a)
                continue
            B.CFG.clear()
            B.CFG.update(a.sp["knobs"])
            if a.e is not None:
                r, _ = a.e.step(_cut(a.sp["BYe"][si], early))
                if r == "pass":
                    a.e, a.q = None, 1
                    if a.fresh:
                        fresh_log.append((a.key, "pass", k - a.born + 1))
                    if a.key == "R25":
                        pass_flag += 1
                elif r in ("fail", "stuck"):
                    streak += 1
                    deaths.append(k)
                    if a.fresh:
                        fresh_log.append((a.key, "fail", k - a.born + 1))
                    continue
                keep.append(a)
                continue
            if a.q:                                     # passed: needs a free funded slot (type cap and 5 in all), then 2 sessions
                fund_n = sum(1 for x in accts if x.e is None and not x.q)
                type_n = sum(1 for x in accts if x.key == a.key and x.e is None and not x.q)
                if fund_n < TOTAL_FUNDED and type_n < FUND_CAP[a.key]:
                    a.q, a.wait, a.f = 0, R.GAP, None
                else:
                    a.q += 1
                    if a.q > QUEUE_MAX:
                        wasted += 1
                        continue
                keep.append(a)
                continue
            if a.f is None:
                a.wait -= 1
                if a.wait <= 0:
                    a.f = a.sp["fund"]()
                keep.append(a)
                continue
            ev, x, c = a.f.step(_cut(a.sp["BYf"][si], early))
            if ev in ("paid", "grad"):
                owner += x
                a.paid += x
                streak = 0
            if a.key == "R25" and c is not None and c >= 10000.0:
                live = live or ("rapid10k", k)
            if rteam and a.key == "R25" and sum(a.f.pays) >= RISK_TEAM:
                live = live or ("risk_team", k)
            if ev == "lost":
                streak += 1
                deaths.append(k)
                continue
            if ev == "grad":
                continue                                # Builder closed after payout 4: slot freed
            keep.append(a)
        accts = keep
        if P.get("stop3") and streak >= 3:
            stopped = True
        for nm, ix in CK.items():
            if k == ix:
                cum[nm] = (owner, fees)
    B.CFG.clear()
    w10 = 0
    for i in range(len(deaths)):
        w10 = max(w10, sum(1 for d in deaths if deaths[i] <= d < deaths[i] + 10))
    alive = sum(1 for a in accts if a.e is not None or a.f is not None or a.q or a.wait)
    return {"cum": cum, "fee_peak": fee_peak, "deaths": len(deaths), "w10": w10, "live": live[0] if live else None,
            "buys": buys, "stopped": stopped, "alive_end": alive, "fresh": fresh_log, "wasted": wasted}


def summarize(rows):
    out = {}
    for nm in CHECK:
        net = np.array([r["cum"][nm][0] - r["cum"][nm][1] for r in rows])
        out[nm] = {"net": round(float(net.mean())), "p10": round(float(np.percentile(net, 10))),
                   "p50": round(float(np.percentile(net, 50))), "p90": round(float(np.percentile(net, 90))),
                   "owner": round(float(np.mean([r["cum"][nm][0] for r in rows]))),
                   "fees": round(float(np.mean([r["cum"][nm][1] for r in rows])), 1)}
    n120 = np.array([r["cum"]["d120"][0] - r["cum"]["d120"][1] for r in rows])
    out["fees_max"] = round(max(r["fee_peak"] for r in rows), 2)
    out["fees_p90"] = round(float(np.percentile([r["fee_peak"] for r in rows], 90)), 2)
    out["p_net_below0"] = round(100.0 * float(np.mean(n120 < 0)), 1)
    out["p_zero_cash"] = round(100.0 * float(np.mean([r["cum"]["d120"][0] <= 0 for r in rows])), 1)
    out["p_3dead_10s"] = round(100.0 * float(np.mean([r["w10"] >= 3 for r in rows])), 1)
    out["p_all_dead"] = round(100.0 * float(np.mean([r["alive_end"] == 0 for r in rows])), 1)
    out["deaths"] = round(float(np.mean([r["deaths"] for r in rows])), 2)
    out["buys"] = round(float(np.mean([r["buys"] for r in rows])), 2)
    out["p_live"] = round(100.0 * float(np.mean([r["live"] is not None for r in rows])), 1)
    out["p_stopped"] = round(100.0 * float(np.mean([r["stopped"] for r in rows])), 1)
    out["wasted"] = round(float(np.mean([r["wasted"] for r in rows])), 3)
    return out


def eval_rates(P):
    """A fresh eval of each type bought Dec 3, alone on each path: pass / fail by 30 / 60 / 120 calendar days."""
    res = {}
    for key0 in ("R25", "B25", "B50", "R25_jan6"):
        key, k0 = key0[:3], (JAN6 if key0.endswith("jan6") else 0)
        sp = spec(key, BOOK[key])
        outs = []
        for seq in P:
            e = sp["ev"]()
            B.CFG.clear()
            B.CFG.update(sp["knobs"])
            o = ("open", None)
            for k, si in enumerate(seq):
                if k < k0:
                    continue
                r, _ = e.step(_cut(sp["BYe"][si], CAL[k][1]))
                if r == "pass" or r in ("fail", "stuck"):
                    o = ("pass" if r == "pass" else "fail", k)
                    break
            outs.append(o)
        B.CFG.clear()
        d = {}
        for nm, ix in CK.items():
            d[nm] = {"pass": round(100.0 * sum(1 for o, k in outs if o == "pass" and k <= ix) / len(outs), 1),
                     "fail": round(100.0 * sum(1 for o, k in outs if o == "fail" and k <= ix) / len(outs), 1)}
        pk = sorted(k - k0 for o, k in outs if o == "pass")
        d["median_sessions_to_pass"] = pk[len(pk) // 2] + 1 if pk else None
        d["pass_by_end"] = round(100.0 * sum(1 for o, k in outs if o == "pass") / len(outs), 1)
        d["fail_by_end"] = round(100.0 * sum(1 for o, k in outs if o == "fail") / len(outs), 1)
        res[key0] = d
    return res


_P = {}


def job(args):
    plan, span, n, overlay, rteam = args
    key = (span, overlay)
    if key not in _P:
        S = SOA.data()["S"]
        _P[key] = paths(S, span, n, seed=1202, overlay=overlay)
    rows = [run_path(seq, plan, rteam) for seq in _P[key]]
    return args, summarize(rows)


def rjob(args):
    span, n = args
    S = SOA.data()["S"]
    return span, eval_rates(paths(S, span, n, seed=1202, overlay=True))


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--n", type=int, default=1000)
    ap.add_argument("--jobs", type=int, default=4)
    a = ap.parse_args(argv)
    t0 = time.time()
    spans = ("H1", "H2", "REF")
    grid = [(p, s, a.n, True, False) for p in PLANS for s in spans]
    grid += [(p, s, a.n, False, False) for p in PLANS for s in spans]          # sensitivity: no seasonal overlay
    grid += [(p, s, a.n, True, True) for p in PLANS for s in spans]           # sensitivity: Risk team live move at $7,000
    out = {"main": {}, "no_overlay": {}, "risk_team_7k": {}}
    with Pool(a.jobs) as pool:
        rates = dict(pool.map(rjob, [(s, a.n) for s in spans]))
        for (p, s, n, ov, rt), res in pool.imap_unordered(job, grid):
            tag = "risk_team_7k" if rt else ("main" if ov else "no_overlay")
            out[tag].setdefault(p, {})[s] = res
            print(f"{tag:12s} {p[:52]:52s} {s:3s} d30 {res['d30']['net']:>7} d60 {res['d60']['net']:>7} d90 {res['d90']['net']:>7} "
                  f"d120 {res['d120']['net']:>7} p10 {res['d120']['p10']:>7} fees {res['d120']['fees']:>6} max {res['fees_max']:>6} "
                  f"neg {res['p_net_below0']:>5}% 3dead {res['p_3dead_10s']:>5}% [{time.time() - t0:.0f}s]", flush=True)
    meta = {"n": a.n, "sessions": LEN, "checkpoints": {k: str(CAL[v][0]) for k, v in CK.items()}, "prices": PRICE,
            "seed": 1202, "queue_max": QUEUE_MAX, "risk_team": RISK_TEAM}
    json.dump({"meta": meta, "eval_rates": rates, **out}, open(OUT, "w"), indent=1, default=float)
    print("eval rates", json.dumps(rates))


if __name__ == "__main__":
    main()
