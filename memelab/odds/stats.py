"""The sums: states with their count and a 95% range, and what $25 / $100 / $500 became. Pure functions, no network."""
from __future__ import annotations

import math
import random

from memelab import costs, loader

STATES = ("up", "down", "down90", "dead", "unknown")
MIN_N = 30


def wilson(k, n, z=1.96):
    if not n:
        return (None, None)
    p, d = k / n, 1 + z * z / n
    m, h = (p + z * z / (2 * n)) / d, z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return max(0.0, m - h), min(1.0, m + h)


def median(v):
    v = sorted(v)
    n = len(v)
    return None if not n else v[n // 2] if n % 2 else (v[n // 2 - 1] + v[n // 2]) / 2


def mean(v):
    return sum(v) / len(v) if v else None


def quantile(v, q):
    v = sorted(v)
    return v[min(len(v) - 1, max(0, int(round(q * (len(v) - 1)))))] if v else None


def redraw(groups, f, times=600, seed=7):
    """95% range of f(all values) when whole moments are drawn again: coins born together are not separate evidence."""
    groups = [g for g in groups if g]
    if len(groups) < 5:
        return (None, None)
    r, out = random.Random(seed), []
    for _ in range(times):
        v = [x for g in r.choices(groups, k=len(groups)) for x in g]
        out.append(f(v))
    out.sort()
    return out[int(.025 * times)], out[int(.975 * times) - 1]


def payout(usd, first, last, chain):
    """USD back for `usd` in, from the shared cost model. Never more than the cash that was in the pool plus our own."""
    fee = first.get("fee")
    fee = costs.POOL_FEE if fee is None else fee
    d0, d1 = first.get("depth") or first["liq"], last.get("depth") if last.get("depth") is not None else last["liq"]
    fee1 = last.get("fee")
    if not last["found"] or not last["price"] or not d1:
        d1, p1 = 0, 0
    else:
        p1 = last["price"]
    r = costs.pool_round_trip(usd, d0, first["price"], d1, p1, max(fee, fee if fee1 is None else fee1), chain)
    if r is None:
        return None
    cap = (last["liq"] or 0) / 2 + usd if last["liq"] is not None else r["back"]
    return min(r["back"], cap)


def one(unit, buy, after):
    """One coin bought at `buy` seconds after birth and looked at `after` seconds later. -> dict with state and money, or why it could not be bought."""
    i = next((k for k, a in enumerate(unit["ages"]) if a == buy), None) if buy is not None else 0
    if i is None or i >= len(unit["looks"]):
        return {"buyable": None, "why": "not read"}
    first = unit["looks"][i]
    if first["price"] is None or (first["liq"] is None and first.get("depth") is None):
        return {"buyable": None, "why": first.get("why") or "no price"}
    if loader.is_dead(first) or first["liq"] is None:
        return {"buyable": False if first["liq"] is not None else None, "why": "under $100 in the pool"}
    o = loader.outcome(unit["id"], after, unit["looks"][i:])
    r = {"buyable": True, "state": o["state"], "x": o["x"], "first": first, "moment": unit["moment"]}
    if o["state"] != "unknown":
        r["back"] = {u: payout(u, first, o["last"], unit["chain"]) for u in (25, 100, 500)}
    return r


STEPS = ((0, .01, "nothing"), (.01, .1, "under a tenth"), (.1, .5, "a tenth to half"), (.5, 1, "half to nearly all"), (1, 2, "a gain, under double"), (2, 10, "2 to 10 times"), (10, 1e18, "over 10 times"))


def _sums(known, all_n, usd, back):
    v = [back(r) for r in known]
    s = sorted(v)
    cut = max(1, math.ceil(.05 * len(s)))
    by = {}
    for r, x in zip(known, v):
        by.setdefault(r["moment"], []).append(x)
    lo, hi = redraw(by.values(), mean)
    steps = [{"what": w, "k": sum(a * usd <= x < b * usd for x in v)} for a, b, w in STEPS]
    return {"steps": steps, "mean": mean(v), "mean_lo": lo, "mean_hi": hi, "median": median(v), "mean_without_best": mean(s[:-1]), "mean_without_best_5pct": mean(s[:-cut]), "best": s[-1],
            "got_more_back": sum(x > usd for x in v), "lost_half_or_more": sum(x <= usd / 2 for x in v), "p10": quantile(v, .1), "p25": quantile(v, .25), "p75": quantile(v, .75), "p90": quantile(v, .9),
            "mean_if_unknown_is_zero": sum(v) / all_n, "median_if_unknown_is_zero": median(v + [0.0] * (all_n - len(v)))}


def money(rows, usd=100):
    """rows = coins that could be bought. The top level follows the house rule: a dead coin pays $0. `pool_buys_back` is the kinder reading: the pool still takes the coins back at its
    price, with our own dollars in it. The truth lies between the two."""
    known = [r for r in rows if r["state"] != "unknown" and r["back"][usd] is not None]
    if not known:
        return None
    out = _sums(known, len(rows), usd, lambda r: 0.0 if r["state"] == "dead" else r["back"][usd])
    return dict(out, **{"in": usd, "n": len(known), "pool_buys_back": _sums(known, len(rows), usd, lambda r: r["back"][usd])})


def share(rows, state, unknown_dead=False):
    """Share with this state among the coins we could look at; with unknown_dead, among all of them."""
    base = rows if unknown_dead or state == "unknown" else [r for r in rows if r["state"] != "unknown"]
    hit = [r["state"] == state or (unknown_dead and state == "dead" and r["state"] == "unknown") for r in base]
    k, n = sum(hit), len(base)
    lo, hi = wilson(k, n)
    by = {}
    for r, h in zip(base, hit):
        by.setdefault(r["moment"], []).append(1.0 if h else 0.0)
    a, b = redraw(by.values(), mean, 400)
    if a is not None:
        lo, hi = min(lo, a), max(hi, b)
    return {"k": k, "n": n, "p": k / n if n else None, "lo": lo, "hi": hi}


def cell(units, buy, after, label=None, need=MIN_N):
    got = [one(u, buy, after) for u in units]
    rows = [r for r in got if r["buyable"]]
    known = sum(r["state"] != "unknown" for r in rows)
    out = {"label": label, "buy_age_s": buy, "after_s": after, "seen": len(got), "not_buyable": sum(r["buyable"] is False for r in got), "not_read": sum(r["buyable"] is None for r in got),
           "n": len(rows), "known": known, "moments": len({r["moment"] for r in rows})}
    if known < need:
        return dict(out, too_few=True)
    out["states"] = {s: share(rows, s) for s in STATES}
    out["dead_with_unknown"] = share(rows, "dead", True)
    out["money"] = {str(u): money(rows, u) for u in (25, 100, 500)}
    out["enough"] = known >= need
    return out


def tidy(v):
    if isinstance(v, float):
        return round(v, 4)
    if isinstance(v, dict):
        return {k: tidy(x) for k, x in v.items()}
    return [tidy(x) for x in v] if isinstance(v, (list, tuple)) else v


def blind(units, buy, after):
    """You buy every birth you can, empty pools too, as the launch site lets you. Money only: the same pair as money()."""
    rows = []
    for u in units:
        i = u["ages"].index(buy)
        first = u["looks"][i] if i < len(u["looks"]) else None
        if not first or not first["price"] or not first.get("depth"):
            continue
        t0 = first["t"]
        last = next((s for s in u["looks"] if t0 + after <= s["t"] <= t0 + after * (1 + loader.SLACK)), None)
        if last is None or last["price"] is None:
            rows.append({"state": "unknown", "moment": u["moment"]})
            continue
        rows.append({"state": "dead" if loader.is_dead(last) else "alive", "moment": u["moment"], "back": {x: payout(x, first, last, u["chain"]) for x in (25, 100, 500)}})
    if len(rows) < MIN_N:
        return {"buy_age_s": buy, "after_s": after, "n": len(rows), "too_few": True}
    return {"buy_age_s": buy, "after_s": after, "n": len(rows), "money": {str(x): money(rows, x) for x in (25, 100, 500)}}
