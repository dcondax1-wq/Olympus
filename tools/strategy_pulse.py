"""ATLAS pulse (2026-12-26): is ATLAS still working, or has it gone back to making nothing? READ ONLY: a warning, it switches, sizes and buys nothing.

    python -X utf8 tools/strategy_pulse.py            # the plain answer
    python -X utf8 tools/strategy_pulse.py --json     # the same as JSON (no account names, no ids, no $)
    python -X utf8 tools/strategy_pulse.py --since 2027-02-10    # after a stop on that day: do ATLAS's paper trades say it works again?
    python -X utf8 tools/strategy_pulse.py --r 0.8,-1,-1,2.1    # any other list of results in R, oldest first

Numbers (alarm line, false alarms, days to notice, simulated band) come from research/wave26/s-decay/pulse_ref.json, made by
research/wave26/s-decay/run.py; what they are worth in $: research/wave26/s-decay/REPORT.md.
"""
from __future__ import annotations

import argparse
import json
import math
import os
import sys

import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
REF = os.path.join(ROOT, "research", "wave26", "s-decay", "pulse_ref.json")
CAP = (-1.5, 8.0)
WIN = 0.3
NAMES = ("ROLL20", "ROLL40", "STREAK", "DD", "CUSUM_WIN", "CUSUM_TOUCH", "CUSUM_R", "BAYES")          # simple -> complex


# ------------------------------------------------------------------ detectors: a number per trade, alarm when it is ABOVE the line
def fit(good_r, good_t, old_r, old_t) -> dict:
    """what a working ATLAS looks like against a dead one (means, spread, win share, +1R share)"""
    g, o = np.clip(good_r, *CAP), np.clip(old_r, *CAP)
    v = (((g - g.mean()) ** 2).sum() + ((o - o.mean()) ** 2).sum()) / (len(g) + len(o) - 2)
    return {"m1": float(g.mean()), "m0": float(o.mean()), "var": float(v), "w1": float((np.asarray(good_r) > WIN).mean()), "w0": float((np.asarray(old_r) > WIN).mean()),
            "t1": float(np.mean(good_t)), "t0": float(np.mean(old_t)), "hazard": 0.01}


def _bern(x, p1, p0):
    return np.where(x, math.log(p1 / p0), math.log((1 - p1) / (1 - p0)))


def llr(name, R, U, m):
    """log-likelihood for WORKING against DEAD, one number a trade"""
    if name == "CUSUM_WIN":
        return _bern(R > WIN, m["w1"], m["w0"])
    if name == "CUSUM_TOUCH":
        return _bern(U > 0, m["t1"], m["t0"])
    return (m["m1"] - m["m0"]) / m["var"] * (np.clip(R, *CAP) - (m["m1"] + m["m0"]) / 2)


def stat(name, R, U, m, up=False):
    """R, U = paths x trades (nan padded). up=True turns a CUSUM round: evidence that it works AGAIN"""
    R, U = np.atleast_2d(np.asarray(R, float)), np.atleast_2d(np.asarray(U, float))
    ok = ~np.isnan(R)
    X = np.where(ok, R, 0.0)
    out = np.full(R.shape, -np.inf)
    if name.startswith("ROLL"):
        w = int(name[4:])
        c = np.cumsum(np.pad(X, ((0, 0), (1, 0))), axis=1)
        if R.shape[1] >= w:
            out[:, w - 1:] = (1 if up else -1) * (c[:, w:] - c[:, :-w]) / w
    elif name == "DD":
        c = np.cumsum(np.pad(X, ((0, 0), (1, 0))), axis=1)
        out = ((c - np.minimum.accumulate(c, 1)) if up else (np.maximum.accumulate(c, 1) - c))[:, 1:]
    else:
        L = None if name == "STREAK" else np.where(ok, np.nan_to_num(llr(name, R, U, m)), 0.0)
        s = np.zeros(len(R))
        p = np.full(len(R), 0.0)
        for j in range(R.shape[1]):
            if name == "STREAK":
                s = np.where((X[:, j] > 0) if up else (X[:, j] <= 0), s + 1, 0) * ok[:, j]
                out[:, j] = s
            elif name == "BAYES":
                q = (p + (1 - p) * m["hazard"]) if not up else (p + (1 - p) * m["hazard"])
                o = q / (1 - q) * np.exp(L[:, j] if up else -L[:, j])
                p = np.minimum(o / (1 + o), 1 - 1e-12)
                out[:, j] = p
            else:
                s = np.maximum(0.0, s + (L[:, j] if up else -L[:, j]))
                out[:, j] = s
    return np.where(ok, out, -np.inf)


def line(st, share):
    """the lowest line that at most `share` of these paths ever cross"""
    mx = np.sort(st.max(1))
    return float(mx[min(len(mx) - 1, int(math.ceil((1 - share) * len(mx))) - 1)])


# ------------------------------------------------------------------ the stream: ATLAS's rules on the newest bars, one trade at a time, max 2 a day
def load_ref(path=REF) -> dict:
    with open(path, encoding="utf-8") as fh:
        return json.load(fh)


def net_r(r, risk_pts, fee=1.9, slip=2.0):
    """R after fees (the stored R) -> R per (stop $ + fee) with $2 a contract of extra slippage, the unit the alarm was tested in"""
    return (r * risk_pts * 2 - slip) / (risk_pts * 2 + fee)


def one_at_a_time(rows, per_day=2):
    """rows = dicts with day, entry_t, exit_t: no second trade while one is open, 2 a day (the bot's own rule)"""
    out, busy, n = [], -1, {}
    for x in sorted(rows, key=lambda x: x["entry_t"]):
        if x["entry_t"] >= busy and n.get(x["day"], 0) < per_day:
            out.append(x)
            busy = x["exit_t"]
            n[x["day"]] = n.get(x["day"], 0) + 1
    return out


def newer(after: str) -> tuple[list, str]:
    """ATLAS's rules (engine/second.run, unchanged) on every finished day of data/NQ_5m.csv after `after` -> trades, last day"""
    import datetime as dt
    if ROOT not in sys.path:
        sys.path.insert(0, ROOT)
    from tools import refresh_backtests as RB
    with open(os.path.join(ROOT, "data", "NQ_5m.csv"), encoding="utf-8") as fh:
        ts = [int(x.split(",", 1)[0]) for x in fh.readlines()[-30000:] if x[:1].isdigit()]
    day = lambda t: dt.datetime.fromtimestamp(t + 6 * 3600, RB.ET).date()      # noqa: E731
    last = dt.datetime.fromtimestamp(ts[-1], RB.ET)
    days = sorted({d.isoformat() for d in map(day, ts) if d.weekday() < 5 and d.isoformat() > after})
    if days and days[-1] == last.date().isoformat() and last.hour * 60 + last.minute < 955:     # today is not finished yet
        days.pop()
    if not days:
        return [], after
    got, errs = RB._replay_atlas(days)
    if errs:
        raise RuntimeError(f"ATLAS replay failed on {errs[0]}")
    rows = [{"day": t["day"], "entry_t": int(t["entry_t"]), "exit_t": int(t["exit_t"]), "r": round(net_r(float(t["r"]), float(t["risk_pts"])), 3)}
            for m in got.values() for t in m]
    return one_at_a_time(rows), days[-1]


def read(rs, ref) -> dict:
    """the alarm on a list of results (R, oldest first)"""
    m, a = ref["model"], ref["alarm"]
    rs = np.asarray(rs, float)
    s = stat(a["detector"], rs, np.zeros(len(rs)), m)[0] if len(rs) else np.zeros(1)
    now, red, amber = float(s[-1]), a["red"], a["amber"]
    rang = np.nonzero(s > red)[0]
    step = math.log((1 - m["w0"]) / (1 - m["w1"]))
    light = "RED" if now > red else "AMBER" if now > amber else "GREEN"
    last = rs[-20:]
    z = ref["slow"]                                      # the second line: set for an ATLAS only half as good as 2026
    sl = float(stat(z["detector"], rs, np.zeros(len(rs)), z["model"])[0][-1]) if len(rs) else 0.0
    return {"slow": {"score": round(sl, 2), "line": round(z["red"], 2), "gone": sl > z["red"]}, "light": light, "score": round(now, 2), "red_line": round(red, 2), "amber_line": round(amber, 2), "trades": int(len(rs)),
            "losers_to_red": 0 if now > red else int(math.floor((red - now) / step)) + 1, "first_red_trade": int(rang[0]) + 1 if len(rang) else None,
            "last40_sum_r": round(float(rs[-40:].sum()), 1), "buy_gate_on_atlas": None if len(rs) < 40 else "STOP" if rs[-40:].sum() < 0 else "OK",
            "last20": {"n": int(len(last)), "winners": int((last > WIN).sum()), "avg_r": round(float(last.mean()), 2) if len(last) else None,
                       "normal_winners": round(20 * m["w1"], 1), "dead_winners": round(20 * m["w0"], 1)}}


def again(rs, ref) -> dict:
    """the mirror test on the trades AFTER a stop: evidence that ATLAS works again"""
    z = ref["restart"]
    rs = np.asarray(rs, float)
    s = stat(ref["alarm"]["detector"], rs, np.zeros(len(rs)), ref["model"], up=True)[0] if len(rs) else np.zeros(1)
    return {"trades": int(len(rs)), "score": round(float(s[-1]), 2), "line": round(z["red"], 2), "works_again": bool((s > z["red"]).any())}


def fills(rows, path=None) -> dict | None:
    """the other way to stop working: real fills worse than the rules. Real ATLAS fills (the site's trades.json) against the same signal in `rows`;
    copies on several accounts are one signal; only counts and averages come out. 6 pairs are enough to see a leak of 0.25R a trade."""
    try:
        with open(path or os.path.join(ROOT, "tools", "web_public", "trading", "trades.json"), encoding="utf-8") as fh:
            T = json.load(fh)["trades"]
    except (OSError, ValueError, KeyError):
        return None
    lv = {}
    for t in T:
        if t.get("bot") == "ATLAS" and t.get("src") == "live" and t.get("r") is not None:
            lv.setdefault((t["day"], int(t["t"])), []).append(float(t["r"]))
    gap, days = [], [d for d, _ in lv]
    for (d, e), rs in lv.items():
        near = [x for x in rows if x["day"] == d and abs(x["entry_t"] - e) <= 900]
        if near:
            gap.append(sum(rs) / len(rs) - near[0]["r"])
    if not gap:
        return None
    mid = float(np.median(gap))
    return {"signals_live": len(lv), "matched": len(gap), "signals_in_the_rules": sum(1 for x in rows if min(days) <= x["day"] <= max(days)),
            "middle_gap_r": round(mid, 2), "avg_gap_r": round(sum(gap) / len(gap), 2), "leak": len(gap) >= 6 and mid <= -0.25}


SAY = {"GREEN": "ATLAS still trades like its good year (2026).",
       "AMBER": "ATLAS is winning less often than in its good year. Watch it, nothing to do yet.",
       "RED": "ATLAS now looks like 2021-25, when it made about nothing."}


def fold(res, ref) -> list[str]:
    a, l20 = ref["alarm"], res["last20"]
    out = [f"{res['light']}: {SAY[res['light']]}",
           f"  Alarm {res['score']} of {res['red_line']} (rings above it), {res['trades']} trades" + (f", {res['from']} to {res['to']}." if res.get("to") else "."),
           f"  Last {l20['n']}: {l20['winners']} winners, average {l20['avg_r']}R. Normal for a good 20 is about {l20['normal_winners']:.0f}, for a dead one about {l20['dead_winners']:.0f}."]
    if res["light"] != "RED":
        out.append(f"  It would ring after {res['losers_to_red']} more trades in a row without a real winner (over {WIN}R).")
    out.append(f"  If ATLAS dies it rings after about {a['median_days']} trading days (within 63 days: {a['in63']:.0f} in 100). False alarms in a good half-year: {a['false_h1']:.0f} to {a['false_h2']:.0f} in 100.")
    out.append("  When it rings: " + a["do"])
    z, y = ref["slow"], res["slow"]
    out.append(f"  Slow line (worse than even half of 2026): {y['score']} of {y['line']}, " + ("RINGING: the edge is most likely gone." if y["gone"] else "quiet.")
               + f" It needs about {z['median_days']} trading days to notice, false in {z['false_126']:.0f} of 100 half-years.")
    b = res.get("since_stop")
    if b:
        out.append(f"  Since the stop on {b['day']}: {b['trades']} trades, {b['score']} of {b['line']} = " + ("WORKS AGAIN, buying can start." if b["works_again"] else "not proven yet, keep not buying.")
                   + f" A good ATLAS needs about {ref['restart']['median_days']} trading days; a dead one gets there in {ref['restart']['wrong126']:.0f} of 100 half-years.")
    if res["buy_gate_on_atlas"]:
        out.append(f"  Buying evals: ATLAS's last 40 trades add up to {res['last40_sum_r']:+}R = {res['buy_gate_on_atlas']} (stop under 0R).")
    f = res.get("fills")
    if f:
        out.append(f"  Real fills: {f['matched']} signals matched, middle difference to the rules {f['middle_gap_r']:+}R a trade (average {f['avg_gap_r']:+}R): "
                   + ("LEAK, look at the fills." if f["leak"] else "no leak." if f["matched"] >= 6 else "too few to say.")
                   + f" The bot took {f['signals_live']} of the {f['signals_in_the_rules']} signals in those weeks.")
    return out


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--r", help="comma separated results in R, oldest first, instead of ATLAS's own")
    ap.add_argument("--since", help="YYYY-MM-DD, the day buying was stopped: has ATLAS proved itself again since?")
    ap.add_argument("--stored", action="store_true", help="only the stored trades, no replay of the newest bars (instant)")
    a = ap.parse_args(argv)
    ref = load_ref()
    if a.r is not None:
        res = read([float(x) for x in a.r.split(",") if x.strip()], ref)
    else:
        h = ref["history"]
        rows, to = [dict(zip(("day", "entry_t", "exit_t", "r"), x)) for x in h["rows"]], h["to"]
        if not a.stored:
            new, to = newer(h["to"])
            rows += new
        res = read([x["r"] for x in rows], ref)
        res.update({"from": h["from"], "to": to, "fills": fills(rows), "source": "ATLAS's rules on the exchange's 5-minute NQ bars (a test, not broker fills)"})
        if a.since:
            res["since_stop"] = {"day": a.since, **again([x["r"] for x in rows if x["day"] > a.since], ref)}
    if a.json:
        print(json.dumps({"v": 1, **res, "say": SAY[res["light"]], "do": ref["alarm"]["do"]}, ensure_ascii=False, indent=1))
    else:
        print("\n".join(fold(res, ref)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
