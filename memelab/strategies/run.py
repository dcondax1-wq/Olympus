"""python -m memelab.strategies.run count      day counts only: coins, first and last day, the split date (no result is computed)
python -m memelab.strategies.run test       the 12 rules on the cached bars -> research/memelab/tests.json
python -m memelab.strategies.run pools      P1 to P3 on m-data's store, added to the same file
Then: python -m memelab.strategies.report   -> research/memelab/tests.md
"""
from __future__ import annotations

import calendar
import json
import os
import subprocess
import sys
import time

import numpy as np

from . import engine as E
from . import fetch, pools, score as S

OUT = os.path.normpath(os.path.join(E.HERE, "..", "..", "research", "memelab", "tests.json"))
FIRST_RUN = {"fee_per_side": 0.006, "round_trip_cost": 1.39, "net": {"momentum": [2.48, "NOT PROVEN"], "breakout": [1.37, "NOT PROVEN"], "crash_dip": [3.24, "NOT PROVEN"], "trend_dip": [0.75, "NOT PROVEN"], "volume_burst": [1.26, "NOT PROVEN"], "weekend": [-1.19, "LOSES"], "bitcoin_lead": [-0.89, "LOSES"], "bitcoin_weather": [5.99, "NOT PROVEN"], "leaders": [4.06, "NOT PROVEN"], "new_listing": [0.35, "NOT PROVEN"], "exit_stop_target": [-0.42, "LOSES"], "exit_trailing": [4.82, "NOT PROVEN"]}, "why": "The exchange fee was raised from 0.6% to 0.9% a side after the first run, because the red team found today's real fee is 0.80% to 0.90%. No rule, setting, split or pass mark changed."}      # what the first run printed, kept so the change can be seen
KRAKEN_WINDOW = 1736035200 + 10 * E.DAY       # 2025-01-05 is where Kraken's 720 days begin: a first bar near it is not a listing


def day(t):
    return time.strftime("%Y-%m-%d", time.gmtime(int(t)))


def load():
    with open(os.path.join(E.HERE, "universe.json"), encoding="utf-8") as f:
        u = json.load(f)["coins"]
    daily, hourly = [], []
    for c in u:
        p = os.path.join(fetch.CACHE, "bars", c["coin"])
        k = E.coin(c["coin"], E.read(p + "_1d.csv"))
        if not len(k["t"]):
            continue
        k["listing"] = c["source"] != "kraken" or k["t"][0] > KRAKEN_WINDOW
        k["source"] = c["source"]
        daily.append(k)
        if c["source"] != "kraken":
            hourly.append(E.coin(c["coin"], E.read(p + "_1h.csv")))
    b = os.path.join(fetch.CACHE, "bars", "BTC")
    return daily, hourly, E.coin("BTC", E.read(b + "_1d.csv")), E.coin("BTC", E.read(b + "_1h.csv"))


def split_date(daily):
    """The day that cuts the coin-days in two."""
    t = np.sort(np.concatenate([k["t"] for k in daily]))
    return day(t[len(t) // 2])


def written_first():
    """The commit that wrote the rules down, and proof that they have not moved since."""
    f = "memelab/strategies/rules.json"
    g = lambda *a: subprocess.run(["git", *a], capture_output=True, text=True, cwd=os.path.join(E.HERE, "..", "..")).stdout.strip()
    h = g("log", "--format=%H %cI", "--diff-filter=A", "--", f).split("\n")[-1]
    if not h:
        raise SystemExit("rules.json is not committed yet: commit it before running anything")
    first, when = h.split(" ")
    return dict(commit=first, at=when, rules_changed_since=bool(g("diff", first, "--", f)), commits_touching_rules=len(g("log", "--format=%H", "--", f).split("\n")))


def table(daily, end):
    out = []
    for k in daily:
        n = k["t"][-1] < end - 3 * E.DAY
        out.append(dict(coin=k["name"], source=k["source"], first=day(k["t"][0]), last=day(k["t"][-1]), days=len(k["t"]), stopped=bool(n), listing_known=bool(k["listing"]),
                        below_peak=round(float(k["c"][-1] / k["h"].max() - 1), 3)))
    return out


def test():
    proof = written_first()
    cfg = E.rules()
    daily, hourly, btc_d, btc_h = load()
    end = fetch.END
    x = dict(end=end, filter=cfg["size_filter"], btc=btc_d, btc_h=btc_h)
    split = calendar.timegm(time.strptime(cfg["split"]["date"], "%Y-%m-%d"))
    clock = S.Clock(btc_h, min(int(k["t"][0]) for k in daily), end)
    closes = {k["name"]: S.coin_closes(k, clock) for k in daily}
    cards, mine, over, every = {}, [], [], {}
    for r in cfg["rules"]:
        tr = S.prepare(E.run(r, daily, hourly, x), clock)
        c, a, b = S.card(tr, closes, clock, split)
        c["range_90"] = S.net_range(tr, clock) if tr else None
        c["by_year"] = {y: S.part([q for q in tr if day(q["t0"])[:4] == y]) for y in sorted({day(q["t0"])[:4] for q in tr})}
        cards[r["id"]], every[r["id"]] = c, tr
        mine.append(a)
        over.append(b)
    a1, a12 = S.luck(mine)
    b1, b12 = S.luck(over)
    rows = []
    for i, r in enumerate(cfg["rules"]):
        c = cards[r["id"]]
        c.update(luck_alone=S.r2(a1[i], 4), luck_counted=S.r2(a12[i], 4), luck_btc_alone=S.r2(b1[i], 4), luck_btc_counted=S.r2(b12[i], 4))
        c["marks"] = S.marks(c)
        c["verdict"] = S.verdict(c)
        rows.append(dict(id=r["id"], key=r["key"], name=r["name"], plain=r["plain"], **c))
    p = S.pick(cards)
    hold = [E.trade(k, 1, len(k["t"]) - 1, k["c"][-1], "stopped" if k["t"][-1] < end - 3 * E.DAY else "open") for k in daily if len(k["t"]) > 1]
    for h in hold:
        h["t1"] += E.DAY
    base = S.part(S.prepare(hold, clock))
    b0 = clock.at(split)
    out = dict(kind="tested", made=time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), written_first=proof, split=cfg["split"]["date"], first_day=day(clock.d0), last_day=day(end - 1), usd=100,
               round_trip_cost=round(-E.money(1, 1), 2), tries=cfg["tries"], first_run=FIRST_RUN, pass_marks=cfg["pass_marks"], rules=rows,
               passed=sum(r["verdict"] == "PASS" for r in rows), made_money=sum((r["all"]["net"] or 0) > 0 for r in rows), beat_bitcoin=sum((r["all"]["net"] or -1e9) > (r["all"]["btc"] or 0) for r in rows),
               pick=dict(id=p, older=cards[p]["older"], newer=cards[p]["newer"]) if p else None,
               hold_every_coin=dict(base, what="every coin bought at the open of its second bar and held to the end; stopped pairs count as $0"),
               bitcoin=dict(older_pct=round(100 * (b0 / clock.at(clock.d0) - 1), 1), newer_pct=round(100 * (clock.at(end) / b0 - 1), 1)),
               coins=table(daily, end), universe=dict(n=len(daily), stopped=sum(q["stopped"] for q in table(daily, end)), by_source={s: sum(k["source"] == s for k in daily) for s in ("binance", "coinbase", "kraken")}))
    if os.path.exists(OUT):
        old = json.load(open(OUT, encoding="utf-8"))
        out.update({k: old[k] for k in ("pools", "after", "second") if old.get(k)})
    write(out)
    os.makedirs(fetch.CACHE, exist_ok=True)
    json.dump(every, open(os.path.join(fetch.CACHE, "trades.json"), "w"))
    for r in rows:
        print("%2d %-24s %-10s n=%-5d wk=%-4d net=%-7s med=%-7s old=%-7s new=%-7s btc=%-6s luck=%s/%s" % (
            r["id"], r["name"], r["verdict"], r["all"]["trades"], r["all"]["weeks"], r["all"]["net"], r["all"]["median"], r["older"]["net"], r["newer"]["net"], r["all"]["btc"], r["luck_alone"], r["luck_counted"]))


def write(out):
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT, "w", encoding="utf-8") as f:
        json.dump(out, f, indent=1, ensure_ascii=False)


def test_pools(source=""):
    out = json.load(open(OUT, encoding="utf-8"))
    names = {r["id"]: r for r in E.rules()["pools"]["rules"]}
    with open(os.path.join(E.HERE, "rules_pools.json"), encoding="utf-8") as f:
        groups = json.load(f)["groups"]
    by = pools.loader.snaps_by_pool()
    rows = [dict(names[i], **pools.score(i, how, by)) for how in groups for i in ("P1", "P2", "P3")]
    out["pools"] = {"kind": "first count", "at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), "from": source, "groups": groups, "note": "too few days: this cannot prove or kill a rule", "rules": rows}
    write(out)
    for r in rows:
        print({k: v for k, v in r.items() if k not in ("plain", "first", "last")})


def count():
    daily, hourly, b, bh = load()
    print("coins", len(daily), "coin-days", sum(len(k["t"]) for k in daily), "split", split_date(daily))
    print("bitcoin hours", len(bh["t"]), day(bh["t"][0]), day(bh["t"][-1]))
    for k in daily:
        gaps = int((np.diff(k["t"]) > E.DAY).sum())
        print(k["name"], k["source"], day(k["t"][0]), day(k["t"][-1]), len(k["t"]), "gaps", gaps, "" if k["listing"] else "(start of window)")


if __name__ == "__main__":
    {"count": count, "test": test, "pools": test_pools}[sys.argv[1]](*sys.argv[2:])
