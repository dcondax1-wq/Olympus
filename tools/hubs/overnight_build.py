"""Data hub "Overnight" (wave 12-26, lane d-world): what NQ did between yesterday's 4 PM close and 9:30, and what the day did next.
Writes nq/hubs/overnight.json.

  nights   every full session since 2021: the gap (9:30 open against the 4 PM close before), how far the day then went back toward that close and
           how far it went the other way, all in "usual days" (the median 9:30 to 4 PM range of the 20 sessions before), the 5-minute bar in which
           the gap closed and where the day ended. The page finds the nights most like the gap he types and counts them itself.
  rope     the last 250 nights as drawn paths: 45 half hours each, in hundredths of a usual day away from yesterday's close (rounded).
  buckets  by gap size: how often the gap closed by 4 PM next to its fair coin: how often the day went JUST AS FAR the other way. A market with
           no pull back to the close does both equally often.
  edges    the overnight high and low: broken one, both, none, next to the same count with another day's path put on that night.
  size     quiet night, small day? The day's range by how big the night was, checked walk-forward against "always the average day".
  weekend  the gap over the weekend against the other nights.
  fade     the gap as a bet, on paper: toward the close from 9:30 with an equal stop. Before costs, with its range.
  hold     all nights added up against all days added up, by year, with a bootstrap range on the average night. Nothing bought, no costs.

    python -X utf8 tools/hubs/overnight_build.py              # writes the file
    python -X utf8 tools/hubs/overnight_build.py --offline    # the same: this hub never uses the network

NQ futures bars only (data/NQ_5m.csv). The nights on which the file changes to the next futures contract are left out (data/NQ_rolls.json): their
jump is not a market move. Derived numbers only. Tests: python -X utf8 tests/test_w26_d-world.py
"""
from __future__ import annotations

import argparse
import json
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import worldclock_build as W      # noqa: E402  (the same loader, bootstrap and safe save)

OUT = os.path.join(W.ROOT, "tools", "web_public", "nq", "hubs", "overnight.json")
O930, C16 = 186, 264                # slots of 9:30 and 16:00 ET
ROPE = 250
CUTS = [0.1, 0.25, 0.5, 1.0]


def table(days, g, rolls: set) -> dict:
    """one row per usable session; every distance is in percent of yesterday's close, `typ` the usual day range known before that day"""
    o, h, l, c = g["open"], g["high"], g["low"], g["close"]
    pc = np.r_[np.nan, c[:-1, C16 - 1]]
    day_hi, day_lo, day_c, op = np.nanmax(h[:, O930:C16], 1), np.nanmin(l[:, O930:C16], 1), c[:, C16 - 1], o[:, O930]
    dr = 100 * (day_hi - day_lo) / pc
    typ = np.full(len(days), np.nan)
    for i in range(16, len(days)):
        typ[i] = np.nanmedian(dr[max(0, i - 20):i])
    full = np.isfinite(c).sum(1) >= 0.95 * W.N5
    ok = full & np.isfinite(pc) & np.isfinite(typ) & np.isfinite(op) & np.isfinite(day_c) & np.array([str(d.date()) not in rolls for d in days])
    i = np.where(ok)[0]
    pct = lambda a: 100 * a / pc[i]
    gap = pct(op[i] - pc[i])
    up, dn = pct(day_hi[i] - op[i]), pct(op[i] - day_lo[i])
    s = np.where(gap >= 0, 1, -1)
    t = np.full(len(i), -1)
    for k, j in enumerate(i):
        hit = np.where((l[j, O930:C16] <= pc[j]) if s[k] > 0 else (h[j, O930:C16] >= pc[j]))[0]
        if len(hit):
            t[k] = hit[0]
    return {"i": i, "days": days[i], "gap": gap, "typ": typ[i], "s": s, "back": np.where(s > 0, dn, up), "on": np.where(s > 0, up, dn), "t": t,
            "day": pct(day_c[i] - op[i]), "dr": dr[i], "up": up, "dn": dn, "nu": pct(np.nanmax(h[i, :O930], 1) - op[i]),
            "nd": pct(op[i] - np.nanmin(l[i, :O930], 1)), "pc": pc[i]}


def p1(x) -> float:
    return round(100 * float(x), 1)


def wilson(k: int, n: int) -> list:
    z, p = 1.96, k / n
    m, r = (p + z * z / (2 * n)) / (1 + z * z / n), z * np.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / (1 + z * z / n)
    return [p1(m - r), p1(m + r)]


def buckets(T: dict) -> list:
    a, out, lo = np.abs(T["gap"]) / T["typ"], [], 0.0
    for hi in CUTS + [99.0]:
        q = (a >= lo) & (a < hi)
        n, fill = int(q.sum()), T["t"][q] >= 0
        out.append({"lo": lo, "hi": hi, "n": n, "fill": p1(fill.mean()), "ci": wilson(int(fill.sum()), n),
                    "coin": p1((T["on"][q] >= np.abs(T["gap"][q])).mean()),                   # just as far the other way
                    "first": p1((T["t"][q] == 0).mean()), "h1": p1(((T["t"][q] >= 0) & (T["t"][q] < 12)).mean()),
                    "keep": p1((np.sign(T["day"][q]) == T["s"][q]).mean()), "keep_ci": wilson(int((np.sign(T["day"][q]) == T["s"][q]).sum()), n)})
        lo = hi
    return out


def edges(T: dict) -> dict:
    """overnight high / low broken between 9:30 and 4 PM; `other` = each night met by every other day's path (sizes in usual days)"""
    u, d, x, y = T["up"] / T["typ"], T["dn"] / T["typ"], T["nu"] / T["typ"], T["nd"] / T["typ"]
    hi, lo = u[None] > x[:, None], d[None] > y[:, None]            # night in rows, day path in columns
    out = {}
    for k, m in (("one", hi ^ lo), ("both", hi & lo), ("none", ~hi & ~lo)):
        out[k] = p1(np.diag(m).mean())
        out[k + "_other"] = p1((m.sum() - np.trace(m)) / (m.size - len(m)))
    out["n"] = len(u)
    return out


def size(T: dict) -> dict:
    night, day = (T["nu"] + T["nd"]) / T["typ"], T["dr"] / T["typ"]
    cut = np.quantile(night, [0.25, 0.5, 0.75])
    b = np.digitize(night, cut)
    yr = np.array([d.year for d in T["days"]])
    rk = lambda v: np.argsort(np.argsort(v))
    err0, err1, mid = [], [], []
    for i in range(250, len(night)):                               # each day sized only from the nights before it
        A = np.c_[np.ones(i), np.log(night[:i])]
        k = np.linalg.lstsq(A, np.log(day[:i]), rcond=None)[0]
        err1.append((np.log(day[i]) - k[0] - k[1] * np.log(night[i])) ** 2)
        err0.append((np.log(day[i]) - np.log(day[:i]).mean()) ** 2)
        a, z = np.quantile(day[:i][np.argsort(np.abs(night[:i] - night[i]), kind="stable")[:250]], [0.25, 0.75])      # the page's own count
        mid.append(a <= day[i] <= z)
    return {"cut": [round(float(x), 3) for x in cut], "day": [round(float(np.median(day[b == k])), 2) for k in range(4)], "n": [int((b == k).sum()) for k in range(4)],
            "rank": round(float(np.corrcoef(rk(night), rk(day))[0, 1]), 2),
            "years": [[int(y), round(float(np.corrcoef(rk(night[yr == y]), rk(day[yr == y]))[0, 1]), 2)] for y in np.unique(yr)],
            "check": {"n": len(err0), "explains": p1(1 - np.mean(err1) / np.mean(err0)), "middle": p1(np.mean(mid))}}


def hold(T: dict) -> dict:
    yr = np.array([d.year for d in T["days"]])
    rows = [{"y": int(y), "n": int((yr == y).sum()), "night": round(float(T["gap"][yr == y].sum()), 1), "day": round(float(T["day"][yr == y].sum()), 1)} for y in np.unique(yr)]
    r = lambda v: [round(x, 3) for x in W.ci(v, np.mean)]
    return {"rows": rows, "night": round(float(T["gap"].sum()), 1), "day": round(float(T["day"].sum()), 1), "night_avg": round(float(T["gap"].mean()), 3), "night_ci": r(T["gap"]),
            "day_avg": round(float(T["day"].mean()), 3), "day_ci": r(T["day"]), "night_up": p1((T["gap"] > 0).mean()), "day_up": p1((T["day"] > 0).mean())}


def weekend(T: dict) -> dict:
    """Friday's close to Monday 9:30 against the other nights: size of the gap, how often it closed, and the fair coin of each"""
    out, a = {}, np.abs(T["gap"]) / T["typ"]
    mon = np.array([d.dayofweek == 0 for d in T["days"]])
    for k, q in (("mon", mon), ("rest", ~mon)):
        f = T["t"][q] >= 0
        out[k] = {"n": int(q.sum()), "gap": round(float(np.median(a[q])), 2), "fill": p1(f.mean()), "ci": wilson(int(f.sum()), int(q.sum())), "coin": p1((T["on"][q] >= np.abs(T["gap"][q])).mean())}
    return out


def fade(T: dict, g, least: float = 0.5) -> dict:
    """a paper test: at 9:30 toward yesterday's close, stop as far as the goal, out at 4 PM; a bar that touches both counts 0. In goals (1 = won), no costs"""
    h, l, c, r = g["high"], g["low"], g["close"], []
    for k in np.where(np.abs(T["gap"]) / T["typ"] >= least)[0]:
        j, s, pc = T["i"][k], T["s"][k], T["pc"][k]
        o = g["open"][j, O930]
        d, v = abs(o - pc), None
        for b in range(O930, C16):
            won, lost = (l[j, b] <= pc, h[j, b] >= o + d) if s > 0 else (h[j, b] >= pc, l[j, b] <= o - d)
            if won or lost:
                v = int(won) - int(lost)
                break
        r.append(-s * (c[j, C16 - 1] - o) / d if v is None else v)
    r = np.array(r, float)
    return {"least": least, "n": len(r), "avg": round(float(r.mean()), 3), "ci": [round(x, 3) for x in W.ci(r, np.mean)], "won": int((r == 1).sum()), "lost": int((r == -1).sum())}


def rope(T: dict, g) -> list:
    """the last nights as half-hour points (18:30 .. 16:00 = 44) in hundredths of a usual day away from yesterday's close; the 9:30 open sits in place"""
    out = []
    for k in range(max(0, len(T["i"]) - ROPE), len(T["i"])):
        c = g["close"][T["i"][k]]
        c = np.interp(np.arange(len(c)), np.where(np.isfinite(c))[0], c[np.isfinite(c)])
        v = [c[j * 6 + 5] for j in range(C16 // 6)]
        v[O930 // 6 - 1] = T["pc"][k] * (1 + T["gap"][k] / 100)
        out.append([int(round(1e4 * (x / T["pc"][k] - 1) / T["typ"][k])) for x in v])
    return out


def build(path: str | None = None) -> dict:
    days, g = W.load(path)
    with open(os.path.join(W.DATA, "NQ_rolls.json"), encoding="utf-8") as f:
        rolls = {r["switch_day"] for r in json.load(f)["rolls"]}
    T = table(days, g, rolls)
    n = len(T["i"])
    if n < 250:
        raise ValueError("only %d usable nights" % n)
    B = buckets(T)
    q = lambda v, k=100: [int(round(k * float(x))) for x in v]
    last_dr = T["dr"][-20:]
    price = float(T["pc"][-1] * (1 + (T["gap"][-1] + T["day"][-1]) / 100))
    fill = T["t"] >= 0
    big = B[-1]
    return {
        "id": "overnight", "asof_et": str(T["days"][-1].date()), "from": str(T["days"][0].date()), "to": str(T["days"][-1].date()), "n": n,
        "source": "NQ futures, 5-minute bars (own files)", "typ_pts": round(float(np.median(last_dr)) * price / 100), "typ_n": 20,
        "nights": {"d": [str(d.date()) for d in T["days"][-ROPE:]], "g": q(T["gap"] / T["typ"]), "b": q(T["back"] / T["typ"]), "o": q(T["on"] / T["typ"]), "t": [int(x) for x in T["t"]], "c": q(T["day"] / T["typ"]),
                   "r": q((T["nu"] + T["nd"]) / T["typ"]), "k": q(T["dr"] / T["typ"])},
        "rope": rope(T, g), "fill": p1(fill.mean()), "fill_ci": wilson(int(fill.sum()), n), "coin": p1((T["on"] >= np.abs(T["gap"])).mean()),
        "t_med": int(np.median(T["t"][fill])) * 5, "gap_med": round(float(np.median(np.abs(T["gap"]) / T["typ"])), 3), "buckets": B, "edges": edges(T), "size": size(T), "hold": hold(T), "fade": fade(T, g), "weekend": weekend(T),
        "headline": "After a gap as big as a usual day, NQ came back to yesterday's close %.0f times in 100; it went just as far the other way %.0f." % (big["fill"], big["coin"]),
        "notes": ["The gap is the 9:30 open against the 4 PM close before; futures trade all night, so it is a night's move, not an empty space.", "Contract-change nights, holidays and half days are left out."],
    }


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="Overnight hub file")
    ap.add_argument("--out", default=OUT)
    ap.add_argument("--offline", action="store_true", help="accepted for the nightly run; this hub never uses the network")
    a = ap.parse_args(argv)
    try:
        d = build()
    except Exception as e:                                       # noqa: BLE001 - the last good file stays
        print("overnight: kept the last good file (%s: %s)" % (type(e).__name__, e))
        return 1
    W.save(d, a.out)
    print("overnight:", d["n"], "nights to", d["to"], os.path.getsize(a.out), "bytes")
    return 0


if __name__ == "__main__":
    sys.exit(main())
