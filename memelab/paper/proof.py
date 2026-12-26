"""python -m memelab.paper.proof <ethereum.jsonl> [more cohorts] : how many trades before anybody may say "it works", from the spread of the PAST results (tested, not paper trades)."""
from __future__ import annotations

import json
import math
import os
import random
import statistics as st
import sys

from memelab import costs

from .desk import settings
from .ledger import HERE

Z = 1.96 + 0.8416                  # 95% sure, and an 80% chance to see the plus when it is really there


def past(files, usd, tax, wait):
    """[(hour it was born in, won or lost)] of every v2 / v3 coin that could be bought `wait` seconds after birth, sold at 65 minutes."""
    out, hours = [], set()
    for f in files:
        with open(f, encoding="utf-8") as h:
            for u in map(json.loads, h):
                if u["pool"]["dex"] not in ("uniswap-v2", "uniswap-v3"):
                    continue
                hours.add(u["moment"])
                L = {k["t"] - u["pool"]["created"]: k for k in u["looks"]}
                a, b = L.get(wait), L.get(3900)
                if not a or not b or a.get("why") or b.get("why") or not a.get("price") or (a.get("liq") or 0) < 100:
                    continue
                fee = max(costs.POOL_FEE if a.get("fee") is None else a["fee"], b.get("fee") or 0)
                live = b.get("price") and (b.get("liq") or 0) >= 100
                r = costs.pool_round_trip(usd, a["liq"], a["price"], b["liq"] if live else 0, b["price"] if live else 0, fee, "ethereum", tax, tax)
                if r:
                    out.append((u["moment"], r["pnl"]))
    return out, hours


def needed(v, hours, seed=1):
    p = [x for _, x in v]
    m, sd = st.mean(p), st.stdev(p)
    by = {}
    for h, x in v:
        by.setdefault(h, []).append(x)
    g, rnd = list(by.values()), random.Random(seed)
    boot = sorted(st.mean([x for q in rnd.choices(g, k=len(g)) for x in q]) for _ in range(4000))
    clump = max(1.0, (st.stdev(boot) / (sd / math.sqrt(len(p)))) ** 2)          # coins born together die together
    k = max(1, round(.05 * len(p)))
    n = math.ceil(Z * Z * (sd / m) ** 2 * clump) if m > 0 else None
    return {"coins": len(p), "hours": hours, "mean": round(m, 2), "median": round(st.median(p), 2), "spread": round(sd, 2), "range95": [round(boot[100], 2), round(boot[3899], 2)], "without_best_5pct": round(st.mean(sorted(p)[:-k]), 2),
            "ahead": sum(x > 0 for x in p), "clump": round(clump, 2), "trades_needed": n, "a_day": round(24 * len(p) / hours, 1)}


def stopped_first(v, n, a, tries=4000, seed=2):
    """How often the account is stopped at -30% before `n` trades, if the future is drawn from this past."""
    rnd, p, hit = random.Random(seed), [x for _, x in v], 0
    for _ in range(tries):
        e = a["start_usd"]
        for _ in range(n):
            e += rnd.choice(p)
            if e <= a["start_usd"] * (1 - a["stop_loss_share"]):
                hit += 1
                break
    return round(hit / tries, 2)


def main(files):
    a = settings()["account"]
    usd, out = a["max_usd_a_coin"], {}
    for wait in (60, 300):
        for tax in (0.0, 0.10):
            v, hs = past(files, usd, tax, wait)
            r, span = needed(v, len(hs)), math.ceil((max(hs) - min(hs)) / 86400)
            if r["trades_needed"]:
                r["stopped_first"] = stopped_first(v, r["trades_needed"], a)
            out["bought at %d s, tax %d%%" % (wait, 100 * tax)] = r
    pick = max((out[k] for k in out if k.endswith("tax 0%")), key=lambda r: r["trades_needed"] or 10 ** 9)
    hard = max((out[k] for k in out if k.endswith("tax 10%")), key=lambda r: r["trades_needed"] or 10 ** 9)
    born = settings()["desks"][0]["born_within_s"]
    n = pick["trades_needed"]
    rule = {"trades": n, "days_for_the_count": n and math.ceil(n / pick["a_day"]), "days": n and max(span, math.ceil(n / pick["a_day"])), "nights_live_desk": n and math.ceil(n / (pick["a_day"] * born / 86400)), "trades_if_tax_10": hard["trades_needed"], "stopped_first": pick.get("stopped_first"),
            "words": "Nobody may say it works before that many closed trades AND that many days on one desk, and then only if the low end of the 95% range (redrawn by day) is above $0, the result without the best 5% is above $0, and the random-coin desk did worse.",
            "cannot": "Most of the past plus is one operator's script buying its own coins and then emptying the pool. A paper trade never touches that pool, so it can never show what the script does with a stranger's money. Even that many good trades would not prove the plus can be earned."}
    d = {"kind": "tested on past coins, not paper trades", "source": "memelab/odds cohorts: " + ", ".join(os.path.basename(f) for f in files), "usd": usd, "how": "trades = (1.96 + 0.84)^2 x (spread / mean)^2 x clump, the harder of the two buy moments. days = the longer of: the days that takes, and the span of the past sample (a shorter test would be thinner than the one we already have)", "rule": rule, "past": out}
    with open(os.path.join(HERE, "proof.json"), "w", encoding="utf-8", newline="\n") as f:
        json.dump(d, f, indent=1)
    print(json.dumps(d, indent=1))


if __name__ == "__main__":
    main(sys.argv[1:])
