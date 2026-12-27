"""Six rules people pass around, one fixed setting each, put through the red team on the exchange-listed memes.

WRITTEN DOWN BEFORE THE RUN (2026-12-26, 17:25 New York). Nothing is tuned: one setting, one run, all six reported. tried = 6 for the luck bar.
Coins: every coin in memelab/store/listed that has real daily bars (open, high, low, volume); the one-price-a-day coins are left out because nobody can check a fill there.
That is a list of coins that got famous, so every result here is flattered. Buy at the NEXT daily open after the signal day closes, sell at the open `hold` days later
(or, when the coin's bars stop first, at zero). A coin is not bought again while it is held. 0.90% fee a side (Coinbase, smallest US account) plus 0.10% slip. $100 a trade.
Pass = the red team says "survived". Anything else is not a reason to trade.

    python -m memelab.guard.popular        # writes research/memelab/guard_popular.json
"""
from __future__ import annotations

import json
import os

from memelab import loader
from memelab.guard import house, redteam

DAY = 86400
FEE = house.COINBASE
RULES = {
    "pump": ("Jump on a coin that rose 30% or more in one day, hold 3 days", 3, lambda b, i: b[i][4] >= 1.3 * b[i - 1][4]),
    "dip": ("Buy the dip: down 30% or more in one day, hold 3 days", 3, lambda b, i: b[i][4] <= 0.7 * b[i - 1][4]),
    "breakout": ("Highest close in 20 days, hold 7 days", 7, lambda b, i: i >= 20 and b[i][4] > max(x[4] for x in b[i - 20:i])),
    "volume": ("Volume 5 times its 20-day average on an up day, hold 3 days", 3, lambda b, i: i >= 20 and b[i][4] > b[i][1] and b[i][5] > 5 * sum(x[5] for x in b[i - 20:i]) / 20),
    "weekend": ("Buy Saturday's open, sell Monday's open", 2, lambda b, i: (b[i][0] // DAY + 4) % 7 == 5),
    "fresh": ("Buy a coin on its second day on the exchange, hold 30 days", 30, lambda b, i: i == 0),
}


def trades(coin, b, rule, end):
    """end = the newest day in the store: a coin whose bars stop well before it died in our hands."""
    _, hold, hit = RULES[rule]
    out, i = [], 0 if rule == "fresh" else 1
    while i < len(b) - 1:
        if b[i + 1][0] - b[i][0] != DAY or not hit(b, i):
            i += 1
            continue
        t0 = b[i + 1][0]
        j = next((k for k in range(i + 2, len(b)) if b[k][0] >= t0 + hold * DAY), None)
        if j is None:
            if b[-1][0] < end - 8 * DAY:
                out.append(dict(coin=coin, t_in=t0, t_out=t0 + hold * DAY, p_in=b[i + 1][1], p_out=0, fee=FEE))
            break                                          # else still open today: not a finished trade
        out.append(dict(coin=coin, t_in=t0, t_out=b[j][0], p_in=b[i + 1][1], p_out=b[j][1], fee=FEE))
        i = max(j - 1, i + 1)
    return out


def main():
    idx = {s: v for s, v in loader.listed().items() if v.get("kind") == "meme" and not v.get("close_only")}
    bars = {s: loader.bars(s) for s in idx}
    btc = loader.bars("BTC")
    end = btc[-1][0]
    out = dict(kind="tested", made="2026-12-26", fee=FEE, coins=len(idx), first=min(b[0][0] for b in bars.values()), last=end,
               note="Coins that got famous: the real result is worse. One fixed setting each, written down before the run.", rules=[])
    for k, (say, hold, _) in RULES.items():
        ts = [t for s, b in bars.items() for t in trades(s, b, k, end)]
        r = redteam.attack(ts, bars, btc, tried=len(RULES))
        print(redteam.text(r, k) + "\n")
        out["rules"].append(dict(id=k, say=say, hold_days=hold, **r))
    p = os.path.join(house.ROOT, "research", "memelab", "guard_popular.json")
    with open(p, "w", encoding="utf-8") as f:
        json.dump(out, f, indent=1)


if __name__ == "__main__":
    main()
