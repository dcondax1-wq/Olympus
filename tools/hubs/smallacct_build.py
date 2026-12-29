"""Data hub "Small accounts" (night-1228, lane newhubs): what each small account costs, how often our own rule passes, what comes back per $1.

    python -X utf8 tools/hubs/smallacct_build.py [--src research/night1228/small/small.json] [--out FILE] [--today 2026-12-29]

Input: the small lane's file (prices and rules read by hand, odds from 5,000 tries of one account for one year at 1 micro). This script fetches
nothing and invents nothing. Coins = only accounts tested with our own trades, days like 2025-26, at full / half / no edge. Everything measured in
another way (coin flips, own money, one-time offers) goes in its own list, never next to them as if it were the same. An offer past its last day
is dropped. No file, or a file without rows = the last good output stays.
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import re
import sys
from zoneinfo import ZoneInfo

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import cross_core as cc  # noqa: E402

SRC = os.path.join(cc.ROOT, "research", "night1228", "small", "small.json")
OUT = os.path.join(cc.OUT, "smallacct.json")
MARKET = "2025-26"
SHORT = {"lucid-flex-25k-dll": "Lucid Flex 25K", "topstep-starter": "Topstep Starter", "topstep-25k-static": "Topstep 25K", "topstep-1500": "Topstep $1.5K", "topstep-5k": "Topstep 5K", "topstep-500": "Topstep $500",
         "mffu-signature-5k": "MFFU 5K", "daytraders-static-25k": "DayTraders 25K", "fundednext-rapidpro-25k-dll": "FundedNext Rapid", "fundednext-flex-50k": "FundedNext Flex", "tradeday-quickpay-25k": "TradeDay 25K", "tradeify-gauntlet-10k": "Tradeify 10K"}
NAME = {"lucid-flex-25k-dll": "Lucid Flex 25K, daily limit"}


def day(iso: str) -> str:
    d = dt.date.fromisoformat(iso)
    return d.strftime("%b ") + str(d.day)


def links(r: dict) -> list:
    return [{"name": s["t"], "url": s["u"]} for s in r["source"] if re.fullmatch(r"https://[^\s\"'<>]+", s.get("u") or "")][:3]


def base(r: dict) -> dict:
    return {"id": r["id"], "name": NAME.get(r["id"]) or r["name"], "why": r["why"], "fees": r["fees_note"], "links": links(r)}


def coin(r: dict) -> dict:
    w = r["three_ways"][MARKET]
    if w["half"]["back_per_dollar"] != r["back_per_dollar"]:
        raise ValueError("%s: headline and table differ" % r["id"])
    g = lambda k: {e: w[e][k] for e in ("full", "half", "none")}  # noqa: E731
    return {**base(r), "short": SHORT.get(r["id"], r["name"]), "cost": r["price_usd"], "list": r.get("list_usd"), "atlist": r.get("back_per_dollar_at_list"), "back": g("back_per_dollar"), "pass": g("pass_pct"), "paid": g("first_payout_pct"), "days": r["days_med"], "best": r["verdict"] == "best"}


def money(v: float) -> str:
    return ("+" if v >= 0 else "-") + "$%.2f a month" % abs(v)


def side(r: dict) -> dict:
    """a row that is not one of our tested accounts: the one figure the file really has, and whether that is good"""
    if r.get("sure_usd"):
        n = r["sure_usd"]
        v, tone = ("+$%d" % n if n >= 20 else "$%d or more" % n), "good"
    elif r["kind"] == "crypto prop":
        v, tone = "coin flips only", "dim"
    elif r.get("ruin_pct") and r["ruin_pct"] >= 50:
        v, tone = "%d in 100 wiped out" % round(r["ruin_pct"]), "bad"
    elif r.get("usd_month_on_500") is not None:
        v, tone = money(r["usd_month_on_500"]), "bad" if r["verdict"] == "skip" else "good"
    elif r.get("usd_month") is not None:
        v, tone = money(r["usd_month"]), "bad" if r["usd_month"] < 0 else "good"
    else:
        v, tone = ("skip", "bad") if r["verdict"] == "skip" else ("needs a pay cheque", "dim") if r["id"] == "bank-direct" else ("free to try" if not r["price_usd"] else "look", "dim")
    return {**base(r), "v": v, "tone": tone, "ends": r.get("ends")}


def build(src: dict, today: str) -> dict:
    al = src["rows"]
    open_ = [r for r in al if not r.get("ends") or r["ends"] >= today]
    coins = sorted((coin(r) for r in open_ if r.get("three_ways")), key=lambda r: (not r["best"], -r["back"]["half"]))
    if not coins:
        raise ValueError("no tested account in the file")
    rest = [r for r in open_ if not r.get("three_ways")]
    offers = [side(r) for r in rest if r.get("sure_usd") or r["id"] == "bank-direct"]
    crypto = [side(r) for r in rest if r["kind"] == "crypto prop"]
    done = {r["id"] for r in offers + crypto}
    own = [side(r) for r in rest if r["id"] not in done]
    t, half = coins[0], sum(r["back"]["half"] >= 1 for r in coins)
    paid = round(t["paid"]["half"])
    one = "No small account is a sure thing. The best bet is %s at %s dollars%s: about %d in 100 get paid." % (t["short"], format(t["cost"], "g"), ", a discount price" if t.get("list") else "", paid)
    means = "Do not buy an account now. The house rule stands: no new one until one is lost, and then only the first row."
    if t.get("list"):
        means += " Its normal price is %s dollars, and then it gives back only %s dollars per dollar: check the price at its own checkout." % (format(t["list"], "g"), "%.2f" % t["atlist"])
    sure = next((r for r in open_ if (r.get("sure_usd") or 0) >= 50 and "no trade needed" in r["fees_note"].lower()), None)     # the one that needs no trade
    if sure:
        one += " Surer: a %d dollar gift card from %s, until %s." % (sure["sure_usd"], sure["name"].split()[0], day(sure["ends"]))
        means += " The one-time offers further down come first: they pay without a trade idea, if you never had an account there. Take Webull or Coinbase, not both. Webull needs 1,000 dollars parked until March, Coinbase needs one crypto trade."
    checked = [s["checked"] for r in open_ for s in r["source"] if s.get("checked")]
    return {"id": "smallacct", "asof": min(checked), "made": src.get("made", "")[:10], "one": one, "means": means, "pay": half, "rows": coins,
            "more": [g for g in ({"t": "Surer money, one time only", "rows": offers}, {"t": "Your own money, Bitcoin and contests", "rows": own},
                                 {"t": "Crypto accounts: a warning", "note": "We have no Bitcoin rule that wins, so these were tried with coin flips only. A firm that sells below what luck alone costs has to refuse payouts or run out of money.", "rows": crypto}) if g["rows"]],
            "source": "Each firm's own rules and price page, opened by hand. Odds: our noise-area trades at 1 micro, days like 2025 and 2026, one account for one year, 5,000 tries, fees counted. Half the edge is a careful guess, not a measurement"}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--src", default=SRC)
    ap.add_argument("--out", default=OUT)
    ap.add_argument("--today", default=dt.datetime.now(ZoneInfo("America/New_York")).date().isoformat())
    a = ap.parse_args(argv)
    try:
        d = build(json.load(open(a.src, encoding="utf-8")), a.today)
    except (OSError, ValueError, KeyError) as e:
        print("smallacct: %s; last good file kept" % str(e)[:140])
        return 0 if os.path.isfile(a.out) else 1
    cc.write(a.out, d)
    return 0


if __name__ == "__main__":
    sys.exit(main())
