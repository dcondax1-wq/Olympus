"""The kill list: lane m-tests' own trades through the red team.

    python -m memelab.strategies.run test          # m-tests writes its trades beside its bars, outside the repo
    python -m memelab.guard.kill                    # writes research/memelab/guard_kills.json

Every trade list is attacked at 0.90% a side (what the smallest US account pays today, and the shared model since 18:00 on Dec 26) AND at the old 0.60%, to see if the fee decides. The luck bar counts all tests both lanes tried.
"""
from __future__ import annotations

import csv
import json
import os

from memelab.guard import house, redteam

CACHE = os.environ.get("MEMELAB_BARS") or os.path.expanduser("~/.cache/memelab_tests")
OUT = os.path.join(house.ROOT, "research", "memelab", "guard_kills.json")
OLD_FEE = 0.006
TRIED = 15 + 6                                       # m-tests' 12 rules and 3 pool rules, and the 6 of popular.py


def bars(name, tf="1d"):
    p = os.path.join(CACHE, "bars", "%s_%s.csv" % (name, tf))
    if not os.path.exists(p):
        return []
    with open(p, encoding="utf-8", newline="") as f:
        return [tuple(float(x) for x in r) for r in list(csv.reader(f))[1:]]


def mine(r, fee=None):
    """Their trade in our words. A stop, a target or the last close happened INSIDE the last day, so the sale is stamped in that day."""
    t = dict(coin=r["coin"], t_in=r["t0"], t_out=r["t1"] - (0 if r["why"] == "rule" else 1), p_in=r["p0"], p_out=0 if r["why"] == "stopped" else r["p1"])
    return dict(t, fee=fee) if fee else t


def main():
    with open(os.path.join(CACHE, "trades.json"), encoding="utf-8") as f:
        d = json.load(f)
    with open(os.path.join(house.ROOT, "memelab", "strategies", "rules.json") if not os.environ.get("MEMELAB_RULES") else os.environ["MEMELAB_RULES"], encoding="utf-8") as f:
        rules = {str(r["id"]): r for r in json.load(f)["rules"]}
    out = dict(kind="tested", tried=TRIED, fee_today=house.COINBASE, fee_old=OLD_FEE, rows=[])
    for k, trs in d.items():
        r = rules[k]
        tf = "1h" if r["key"] == "bitcoin_lead" else "1d"
        a = redteam.attack([mine(t, OLD_FEE) for t in trs], lambda c: bars(c, tf), bars("BTC", tf), tried=TRIED)
        b = redteam.attack([mine(t, house.COINBASE) for t in trs], lambda c: bars(c, tf), bars("BTC", tf), tried=TRIED)
        print(redteam.text(b, "%s %s" % (k, r["name"])) + "\n")
        out["rows"].append(dict(id=int(k), key=r["key"], name=r["name"], plain=r["plain"], old_fee=dict(verdict=a["verdict"], avg=a.get("avg"), killed_by=a["killed_by"], not_run=a["not_run"]), today=b))
    with open(OUT, "w", encoding="utf-8") as f:
        json.dump(out, f, indent=1)


if __name__ == "__main__":
    main()
