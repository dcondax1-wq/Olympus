"""The same sizes on the clock's real days AFTER it was found (Nov 19 on): real public trade prices 20 s after the open, real results, exact fees.
python research/kalshi26/k-size/replay.py  -> replay.json. Recorded prices, invented bets: nobody placed these. One short stretch: it proves nothing about the size,
it only shows what each size would have felt like. The house rule and quarter Kelly know the 65% record in advance (hindsight); 1 contract and the proposed rule do not. The committed tapes end Dec 18, so there are fewer bets than the 69 of the forward check."""
import datetime as dt
import json
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import world as W  # noqa: E402

sys.path.insert(0, W.ROOT)
from kalshilab import config, risk  # noqa: E402
from kalshilab.models import clock  # noqa: E402

LIVE = {"gold_0530_down": W.BOOK[0], "gold_1700_up": W.BOOK[1], "silver_1700_up": W.BOOK[2]}
RULES = [("one", "1 contract, always"), ("guard", "Proposed rule"), ("pct2", "2% of what is left"), ("quarter", "Quarter Kelly that believes the 65% record"), ("house", "House rule as built today")]


def bets(first=dt.date(2026, 11, 19), last=dt.date(2026, 12, 24)):
    from engine import kalshi_adapt as KA
    from tools.kalshi_k8_feed import bets as rows
    tape = {}
    for d in ("kalshi_k8_cond", "kalshi_k8_day"):
        tape.update(KA.read_tape(os.path.join(W.ROOT, "research", d, "data", "tape.jsonl")))
    return rows(tape, first, last, list(LIVE))


def by_price(rs):
    """Is a cheap bet a better bet? Win rate minus price paid, in three price groups."""
    out = []
    for a, b, name in ((0, .505, "50c or less"), (.505, .55, "51c to 55c"), (.55, .71, "over 55c")):
        x = [r for r in rs if a < r["price"] <= b]
        out.append({"price": name, "n": len(x), "won": round(float(np.mean([r["won"] for r in x])), 3), "paid": round(float(np.mean([r["price"] for r in x])), 3)})
    return out


def play(rs, start):
    pol, (fair, lo, _), out = config.load()["policy"], clock.prob(), {}
    for rule, _ in RULES:
        eq = pk = float(start)
        won = n = fall = placed = 0.0
        road = [eq]
        for o in sorted({r["o"] for r in rs}):                       # bets of one moment are sized together, before either result
            now, slot = eq, [r for r in rs if r["o"] == o]
            for r in slot:
                p, c = r["price"], r["price"] + float(W.fee(1, r["price"]))
                if rule == "one":
                    k = 1
                elif rule == "guard":
                    real, mean = (float(v) for v in W.posterior(won, n))
                    k = max(1, now // 100) * (2 if real >= .95 else 1) if min(mean, p + mean - W.PRICE) > c and now > .8 * pk + 1e-9 else 0
                elif rule == "house":
                    k = now * risk.policy_fraction(fair, lo, c, 1 - now / pk, pol) // c
                else:
                    k = now * (.02 if rule == "pct2" else .25 * risk.kelly(W.WON / W.N, c)) // c
                k = int(min(k, LIVE[r["leg"]]))
                placed += k > 0
                eq += (k if r["won"] else 0) - (k * p + float(W.fee(k, p)) if k else 0)
            for r in slot:
                w = W.W2 if len(slot) == 2 else 1.0
                won, n = won + w * r["won"], n + w
            pk = max(pk, eq)
            fall = max(fall, 1 - eq / pk)
            road.append(round(eq, 2))
        out[rule] = {"end": round(eq, 2), "fall": round(100 * fall, 1), "bets": int(placed), "road": road}
    return out


def main():
    rs = bets()
    x = [r["price"] for r in rs]
    res = {"kind": "recorded prices, invented bets", "from": str(rs[0]["day"]), "to": str(rs[-1]["day"]), "bets": len(rs), "won": sum(r["won"] for r in rs), "price": round(float(np.mean(x)), 4),
           "rules": RULES, "by_price": {"found here, Aug 3 - Nov 18": by_price(bets(dt.date(2026, 8, 3), dt.date(2026, 11, 18))), "after": by_price(rs)}, "play": {str(s): play(rs, s) for s in (100, 1000)}}
    with open(os.path.join(W.HERE, "replay.json"), "w") as fh:
        json.dump(res, fh, separators=(",", ":"))
    return res


if __name__ == "__main__":
    r = main()
    print({k: v for k, v in r.items() if k not in ("play", "rules")})
    for s_, v_ in r["play"].items():
        for a_, b_ in v_.items():
            print(s_, a_, b_["end"], b_["fall"], b_["bets"])
