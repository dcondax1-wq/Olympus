"""python -m memelab.strategies.second <store folder> : the same rules on the forgotten coins (rules_second.json, written first). Added to tests.json as "second"."""
from __future__ import annotations

import calendar
import json
import os
import subprocess
import sys
import time

import numpy as np

from .. import costs
from . import engine as E
from . import fetch, run as R, score as S

SIDE = 0.015 / (costs.LISTED_FEE + costs.LISTED_SLIP)      # 1.5% a side, whatever the listed model charges


def repair(rows):
    """Broken prints out: a price more than 5x away from the middle of the 11 around it. Returns (rows, still broken: a 100x step is left)."""
    c = np.array([r[4] for r in rows])
    mid = np.array([np.median(c[max(0, i - 5):i + 6]) for i in range(len(c))])
    ok = (c < 5 * mid) & (c > mid / 5)
    out = [r for r, k in zip(rows, ok) if k]
    c = c[ok]
    return out, bool(len(c) > 1 and np.abs(np.log(c[1:] / c[:-1])).max() >= np.log(100))


def main(store):
    with open(os.path.join(E.HERE, "rules_second.json"), encoding="utf-8") as f:
        plan = json.load(f)
    log = subprocess.run(["git", "log", "--format=%H", "--diff-filter=A", "--", "memelab/strategies/rules_second.json"], capture_output=True, text=True, cwd=os.path.join(E.HERE, "..", "..")).stdout.split()
    if not log:
        raise SystemExit("rules_second.json is not committed yet")
    with open(os.path.join(store, "listed", "index.json"), encoding="utf-8") as f:
        names = [n for n, v in json.load(f).items() if v.get("close_only")]
    daily, gone, thrown = [], [], 0
    for n in names:
        raw = [r for r in E.read(os.path.join(store, "listed", n + "_1d.csv")) if r[0] < fetch.END and r[4] > 0]
        rows, broken = repair(raw)
        thrown += len(raw) - len(rows)
        if broken:
            gone.append(n)
        else:
            daily.append(E.coin(n, rows))
    _, _, btc_d, btc_h = R.load()
    cfg = E.rules()
    split = calendar.timegm(time.strptime(cfg["split"]["date"], "%Y-%m-%d"))
    x = dict(end=fetch.END, filter=dict(cfg["size_filter"], min_usd_day=0), btc=btc_d, btc_h=btc_h)
    clock = S.Clock(btc_h, min(int(k["t"][0]) for k in daily), fetch.END)
    closes = {k["name"]: S.coin_closes(k, clock) for k in daily}
    rows = []
    for r in cfg["rules"]:
        if r["key"] not in plan["rules"]:
            continue
        tr = [dict(t, x=SIDE) for t in E.run(r, daily, [], x)]
        c = S.card(S.prepare(tr, clock), closes, clock, split)[0]
        keep = {k: c.get(k) for k in ("all", "older", "newer", "no_best_trade", "no_best_5pct", "no_best_week", "best", "stopped", "stopped_at_last_price", "coins", "coins_up", "drawdown", "before_costs")}
        keep["holds_up"] = (c["older"]["net"] or -1) > 0 and (c["newer"]["net"] or -1) > 0
        rows.append(dict(id=r["id"], key=r["key"], name=r["name"], **keep))
        print("%-24s n=%-5d wk=%-4d net=%-8s med=%-8s old=%-8s new=%-8s no_best=%-8s last_price=%s" % (r["name"], c["all"]["trades"], c["all"]["weeks"], c["all"]["net"], c["all"]["median"], c["older"]["net"], c["newer"]["net"], c.get("no_best_trade"), c.get("stopped_at_last_price")))
    hold = [dict(E.trade(k, 1, len(k["t"]) - 1, k["c"][-1], "stopped" if k["t"][-1] < fetch.END - 5 * E.DAY else "open"), x=SIDE) for k in daily]
    out = json.load(open(R.OUT, encoding="utf-8"))
    out["second"] = dict(kind="tested", written_first=log[-1], coins=[k["name"] for k in daily], n=len(daily), left_out=gone, broken_prices_removed=thrown, amendment=plan["amendment"], why=plan["why"], costs=plan["costs"], holds_up=sum(r["holds_up"] for r in rows), rules=rows, hold_every_coin=S.part(S.prepare(hold, clock)))
    R.write(out)
    print(len(daily), "coins, left out", gone, "broken prices", thrown, out["second"]["hold_every_coin"])


if __name__ == "__main__":
    main(sys.argv[1])
