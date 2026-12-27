"""Performance numbers with their uncertainty. None means 'not enough to say', never zero."""
from __future__ import annotations

import math
import statistics as S
from datetime import datetime


def wilson(k, n, z=1.96):
    if not n:
        return None, None
    p, d = k / n, 1 + z * z / n
    m, h = (p + z * z / (2 * n)) / d, z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return m - h, m + h


def trades(rows) -> dict:
    """rows: closed positions with pnl, cost, fee, ev, slip, event, group. `events` counts separate draws: everything in one group wins or loses together."""
    own = lambda r: r.get("group") or r["event"]  # noqa: E731
    n = len(rows)
    out = {"n": n, "events": len({own(r) for r in rows}), "net": 0.0, "fees": 0.0}
    if not n:
        return out
    x = [r["pnl"] for r in rows]
    win, lose = [v for v in x if v > 0], [v for v in x if v <= 0]
    cost = sum(r["cost"] for r in rows)
    k = len({own(r) for r in rows})
    lo, hi = wilson(len(win) * k / n, k)                # as many draws as there are separate groups
    streak = worst = 0
    for v in x:
        streak = streak + 1 if v <= 0 else 0
        worst = max(worst, streak)
    ev = {}
    for r in rows:                                      # one group is one draw, however many contracts or sister markets were held on it
        ev[own(r)] = ev.get(own(r), 0.0) + r["pnl"]
    e = list(ev.values())
    se = S.stdev(e) / math.sqrt(len(e)) if len(e) > 1 else None
    tail = sorted(x)[:max(1, n // 20)]
    out.update(net=sum(x), gross=sum(r["pnl"] + r["fee"] for r in rows), fees=sum(r["fee"] for r in rows), slip=sum(r.get("slip", 0) for r in rows), winRate=len(win) / n, winLo=lo, winHi=hi,
               avgWin=S.mean(win) if win else None, avgLoss=S.mean(lose) if lose else None, expected=sum(r["ev"] for r in rows), roi=sum(x) / cost if cost else None,
               pf=sum(win) / -sum(lose) if lose and sum(lose) < 0 else None, losingStreak=worst, shortfall=S.mean(tail), perEvent=S.mean(e),
               perEventLo=S.mean(e) - 1.96 * se if se is not None else None, perEventHi=S.mean(e) + 1.96 * se if se is not None else None,
               enough=len(e) >= 30 and min(sum(v > 0 for v in e), sum(v <= 0 for v in e)) >= 5)    # a record with no losses yet has no honest range
    return out


def drawdown(curve, start=None) -> dict:
    """curve: [[iso, equity]]; `start` = the money before the first mark, so an opening loss counts. Depths as fractions, recovery in days."""
    peak, at, mdd, deps, rec, under = start, curve[0][0] if curve else None, 0.0, [], [], None
    for t, v in curve:
        if peak is None or v >= peak:
            if under is not None:
                rec.append((datetime.fromisoformat(t) - datetime.fromisoformat(at)).total_seconds() / 86400)
            peak, at, under = v, t, None
        else:
            under = 1 - v / peak
            deps.append(under)
            mdd = max(mdd, under)
    return {"max": mdd, "avg": S.mean(deps) if deps else 0.0, "recoveryDays": max(rec) if rec else None, "now": under or 0.0}


def forecast(rows) -> dict:
    """rows: outcomes with fair, price, won, mid. Brier score of us against the middle of the market (the ask only for old rows without one: the ask is too
    high on purpose and would hand us skill we do not have). Under zero skill = the market was better."""
    rows = [r for r in rows if r["won"] in (0, 1) and r["price"] is not None]            # a skipped window without a price has nothing to compare
    n = len(rows)
    if not n:
        return {"n": 0}
    b = S.mean((r["fair"] - r["won"]) ** 2 for r in rows)
    m = S.mean(((r["price"] if r.get("mid") is None else r["mid"]) - r["won"]) ** 2 for r in rows)
    c = lambda p: min(1 - 1e-6, max(1e-6, p))  # noqa: E731
    return {"n": n, "brier": b, "brierMarket": m, "skill": 1 - b / m if m else None, "logLoss": -S.mean(math.log(c(r["fair"] if r["won"] else 1 - r["fair"])) for r in rows)}


def bins(rows, k=10) -> list:
    out = []
    for i in range(k):
        g = [r for r in rows if r["won"] in (0, 1) and min(k - 1, int(r["fair"] * k)) == i]
        if g:
            w = sum(r["won"] for r in g)
            lo, hi = wilson(w, len(g))
            out.append({"p": S.mean(r["fair"] for r in g), "n": len(g), "won": w / len(g), "lo": lo, "hi": hi})
    return out
