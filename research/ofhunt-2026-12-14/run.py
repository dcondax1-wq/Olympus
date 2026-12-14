"""Order-flow HUNT pack, cloud run (night-ofhunt 2026-12-14). Rules: engine/of_hunt.py, pre-registered in DESIGN.md (commit
ff16cffa7) before any outcome. IN-SAMPLE SMOKE ONLY on the cloud's ~50 order-flow sessions; the verdict is the PC's full year.

    python -X utf8 research/ofhunt-2026-12-14/run.py [days_dir] [nq_5m_csv]      # -> results.json next to this file + tables

Paper research only: reads summaries / bar files, never trades.
"""
from __future__ import annotations

import json
import os
import statistics
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, ROOT)

import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

from engine import of_hunt as H  # noqa: E402

ACCOUNTS = {   # docs/ACCOUNT_RULES.md (owner's real accounts); eval sizing = 40% of the room (owner-approved room_f 0.4)
    "builder50k": dict(start=50000.0, target=3000.0, maxloss=2000.0, max_micros=40, rapid=False),
    "builder25k": dict(start=25000.0, target=1500.0, maxloss=1000.0, max_micros=20, rapid=False),
    "rapid25k": dict(start=25000.0, target=1500.0, maxloss=1000.0, max_micros=20, rapid=True),
}
ROOM_F = 0.4
STUCK = 100.0                       # room under this = the bot stops (stuck) -> counted as a fail


# ------------------------------------------------------------------------------------------------ smoke stats (all sessions in-sample)
def smoke(days: dict) -> dict:
    dates = sorted(d for d, e in days.items() if not e.get("thin"))
    half = dates[len(dates) // 2] if dates else ""
    out = {"sessions": len(dates), "first": dates[0] if dates else None, "last": dates[-1] if dates else None,
           "half_split": half, "thin": sorted(d for d, e in days.items() if e.get("thin"))}
    ps = {}
    for k in H.CANDS:
        tw = H.TWIN[k]
        tr = [days[d][k] for d in dates if days[d].get(k)]
        twr = [days[d][tw] for d in dates if days[d].get(tw)]
        ag = [days[d][tw] for d in dates if days[d].get(tw) and not days[d].get(k)]
        pool = [r for d in dates for r, _f in (days[d]["pool"].get(k) or [])]
        poolf = [r for d in dates for r, f in (days[d]["pool"].get(k) or []) if f]
        r = {"cand": H.stats(tr, len(dates)), "twin": H.stats(twr, len(dates)), "flow_against": H.stats(ag, len(dates)),
             "halves": {"A": H.stats([t for t in tr if t["date"] < half], len([d for d in dates if d < half])),
                        "B": H.stats([t for t in tr if t["date"] >= half], len([d for d in dates if d >= half]))},
             "twin_halves": {"A": H.stats([t for t in twr if t["date"] < half], len([d for d in dates if d < half])),
                             "B": H.stats([t for t in twr if t["date"] >= half], len([d for d in dates if d >= half]))},
             "pool_n": len(pool), "pool_mean_R": round(sum(pool) / len(pool), 3) if pool else None,
             "pool_flow_n": len(poolf), "pool_flow_mean_R": round(sum(poolf) / len(poolf), 3) if poolf else None,
             "placebo_p": H.placebo([t["R"] for t in tr], pool),
             "trades": [{x: (round(v, 3) if isinstance(v, float) else v) for x, v in t.items()} for t in tr]}
        r["eval"] = {a: eval_speed(tr, dates, **cfg) for a, cfg in ACCOUNTS.items()}
        out[k] = r
        ps[k] = r["placebo_p"]
    out["holm"] = H.holm(ps)
    return out


# ------------------------------------------------------------------------------------------------ eval speed (size follows the stop)
def eval_speed(tr: list, dates: list, start, target, maxloss, max_micros, rapid) -> dict:
    """Rolling starts on every session: run the candidate's trades (one a day at most) at 40% of the room, size = floor(budget /
    (stop pts x $2 + $2.90)) micros (>= 1, <= max), until pass / fail (breach, or room < $100 = stuck) / the data ends."""
    by = {t["date"]: t for t in tr}
    res = []
    for i in range(len(dates)):
        bal, floor, lock = start, start - maxloss, start + 100.0
        days_traded, day_pnl = 0, []
        out = ("open", None)
        for n, d in enumerate(dates[i:], 1):
            t = by.get(d)
            if t is None:
                continue
            room = bal - floor
            per_risk = t["risk_pts"] * H.PV + H.COST
            mic = int(max(1, min(max_micros, (ROOM_F * room) // per_risk)))
            if per_risk > room:                                # even 1 micro's stop-out would breach: no trade
                continue
            pnl = mic * t["usd"]
            bal += pnl
            days_traded += 1
            day_pnl.append(pnl)
            if bal <= floor:
                out = ("fail", n)
                break
            floor = min(lock, max(floor, bal - maxloss))
            if bal - floor < STUCK:                          # 40%-of-room sizing never quite breaches: under $100 of room the
                out = ("fail", n)                            # bot stops trading (ACCOUNT_RULES "stuck") = a dead eval
                break
            prof = bal - start
            if prof >= target:
                if rapid and (days_traded < 4 or max(day_pnl) > 0.30 * prof):
                    continue
                out = ("pass", n)
                break
        res.append(out)
    n = len(res) or 1
    ps = [x[1] for x in res if x[0] == "pass"]
    return {"starts": len(res), "pass_pct": round(100 * len(ps) / n, 1),
            "fail_pct": round(100 * sum(1 for x in res if x[0] == "fail") / n, 1),
            "open_pct": round(100 * sum(1 for x in res if x[0] == "open") / n, 1),
            "median_sessions_to_pass": statistics.median(ps) if ps else None}


# ------------------------------------------------------------------------------------------------ 2021-25 context: price twins on NQ1! bars
def twins_on_bars(csv: str) -> dict:
    """AP / DP / BP / PP (price only) on TradingView NQ1! 5m bars (no order flow exists before the PC's year), per year + 2026 half."""
    x = pd.read_csv(csv)
    B = pd.DataFrame({"t": x.time.astype(np.int64), "o": x.open, "h": x.high, "l": x.low, "c": x.close, "vol": x.volume,
                      "buy": 0.0, "sell": 0.0, "b20": 0.0})
    et = pd.to_datetime(B.t, unit="s", utc=True).dt.tz_convert("America/New_York")
    B["date"], B["hm"], B["wd"] = et.dt.strftime("%Y-%m-%d"), et.dt.hour * 100 + et.dt.minute, et.dt.weekday
    B["delta"] = 0.0
    S = H.sessions(B, {})
    names = ("AP", "DP", "BP", "PP")
    tr = {k: [] for k in names}
    for s in S:
        if float(np.median(s["vol"])) < H.MIN_MED_VOL:
            continue
        for k, c in (("AP", "AB"), ("DP", "DE"), ("BP", "VB"), ("PP", "PD")):
            ev = H.EVENTS[c](s)
            for e in ev:
                t = H.C.trade(s, e["e"], e["d"], e["stop"], H.CAPS[c], k)
                if t:
                    tr[k].append(t)
                    break
    periods = [(str(y), f"{y}-01-01", f"{y}-12-31") for y in range(2021, 2026)] + \
        [("2021-25", "2021-01-01", "2025-12-31"), ("2026H1", "2026-01-01", "2026-06-30"), ("2026H2", "2026-07-01", "2026-12-31")]
    nses = {p: sum(1 for s in S if lo <= s["date"] <= hi) for p, lo, hi in periods}
    return {"sessions": len(S), "first": S[0]["date"] if S else None, "last": S[-1]["date"] if S else None,
            **{k: {p: H.stats([t for t in tr[k] if lo <= t["date"] <= hi], nses[p]) for p, lo, hi in periods} for k in names}}


def main(argv) -> int:
    days_dir = argv[1] if len(argv) > 1 else os.path.join(ROOT, "data", "pc_days")
    csv = argv[2] if len(argv) > 2 else os.path.join(ROOT, "data", "NQ_5m.csv")
    B, fps = H.load(days_dir)
    if B is None:
        print("no order-flow days in", days_dir)
        return 1
    S = H.sessions(B, fps)
    days = {s["date"]: H.day(s) for s in S}
    out = {"label": "IN-SAMPLE SMOKE ONLY (every cloud order-flow day is in-sample forever; the verdict is the PC's full year)",
           "rules": "engine/of_hunt.py (pre-registered research/ofhunt-2026-12-14/DESIGN.md, commit ff16cffa7)",
           "smoke": smoke(days)}
    if os.path.exists(csv):
        out["twins_2021_2026_bars"] = twins_on_bars(csv)
    with open(os.path.join(HERE, "results.json"), "w", encoding="utf-8") as fh:
        json.dump(out, fh, indent=1, default=str)
    sm = out["smoke"]
    print(f"{sm['sessions']} sessions {sm['first']}..{sm['last']} (thin dropped: {sm['thin']}), halves split at {sm['half_split']}")
    print("| rule | trades | /wk | PF | net $ | $/mo | max DD | win | mean R | halves A / B $ | twin n, PF, net, mean R | "
          "flow-against n, net | pool mean R | placebo p | Holm |")
    for k in H.CANDS:
        r = sm[k]
        c, t, a = r["cand"], r["twin"], r["flow_against"]
        print(f"| {k} | {c['n']} | {c.get('tpw', 0)} | {c['pf']} | {c['net']} | {c.get('per_month', 0)} | {c.get('max_dd', 0)} | "
              f"{c.get('win')} | {c['mean_R']} | {r['halves']['A']['net']} / {r['halves']['B']['net']} | "
              f"{t['n']}, {t['pf']}, {t['net']}, {t['mean_R']} | {a['n']}, {a['net']} | {r['pool_mean_R']} | {r['placebo_p']} | "
              f"{sm['holm'].get(k)} |")
    print("eval (rolling starts, size follows the stop at 40% of room): pass / fail / open %, median sessions to pass")
    for k in H.CANDS:
        print(k, {a: (e["pass_pct"], e["fail_pct"], e["open_pct"], e["median_sessions_to_pass"]) for a, e in sm[k]["eval"].items()})
    if "twins_2021_2026_bars" in out:
        tb = out["twins_2021_2026_bars"]
        print(f"price twins on NQ1! bars {tb['first']}..{tb['last']} ({tb['sessions']} sessions): n / PF / net $ per micro / mean R")
        for k in ("AP", "DP", "BP", "PP"):
            print(k, {p: (v["n"], v["pf"], v["net"], v["mean_R"]) for p, v in tb[k].items()})
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
