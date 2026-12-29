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
# id -> (firm, plan) in facts_futures.json, where the normal price stands. The MFFU Builder prices are the real ones paid here, so those stay.
FACT = {"lucid-flex-25k-dll": ("Lucid Trading", "LucidFlex 25K with DLL"), "fundednext-flex-50k": ("FundedNext Futures", "Flex 50K"), "fundednext-rapidpro-25k-dll": ("FundedNext Futures", "Rapid Pro 25K + DLL"),
        "mffu-signature-5k": ("MyFundedFutures (MFFU)", "Signature 5K"), "tradeify-gauntlet-10k": ("Tradeify", "Growth Gauntlet 10K"), "tradeday-quickpay-25k": ("TradeDay", "Quick Pay 25K EOD eval"),
        "daytraders-static-25k": ("DayTraders.com", "Static 25K")}
OURS = {"mffu-builder-25k", "mffu-builder-50k"}
CODES = re.compile(r"\b(SOPF|CLUB|SALE60|FN|BULENOX|NEXUS|MATCH|GETACCESS|LTG|NEWYEAR55|UPTXMAS60)\b|\bcode [A-Z0-9]{2,}")      # no discount code ever reaches the page
SHOPS = re.compile(r"saveonpropfirms|damnpropfirms|discount")
TRIM = [(r"^The best small bet of all accounts, not a sure thing: about", "About"), (r"^Second best bet and the most likely", "The most likely"), (r" House rule stands:.*$", ""), (r" Runs on the setup you already have\.", "")]
SHORT = {"lucid-flex-25k-dll": "Lucid Flex 25K", "topstep-starter": "Topstep Starter", "topstep-25k-static": "Topstep 25K", "topstep-1500": "Topstep 1.5K", "topstep-5k": "Topstep 5K", "topstep-500": "Topstep 500",
         "mffu-signature-5k": "MFFU 5K", "daytraders-static-25k": "DayTraders 25K", "fundednext-rapidpro-25k-dll": "FundedNext Rapid", "fundednext-flex-50k": "FundedNext Flex", "tradeday-quickpay-25k": "TradeDay 25K", "tradeify-gauntlet-10k": "Tradeify 10K"}
NAME = {"lucid-flex-25k-dll": "Lucid Flex 25K, daily limit"}


def day(iso: str) -> str:
    d = dt.date.fromisoformat(iso)
    return d.strftime("%b ") + str(d.day)


def links(r: dict) -> list:
    return [{"name": s["t"], "url": s["u"]} for s in r["source"] if re.fullmatch(r"https://[^\s\"'<>]+", s.get("u") or "") and not SHOPS.search(s["u"])][:3]


def base(r: dict) -> dict:
    why = r["why"]
    for a, b in TRIM:
        why = re.sub(a, b, why)
    return {"id": r["id"], "name": NAME.get(r["id"]) or r["name"], "why": why, "links": links(r)}


def normal(r: dict, facts: list) -> float | None:
    """the price without any sale; None = nobody could read it"""
    if r.get("list_usd"):
        return r["list_usd"]
    if r["id"] not in FACT:
        return r["price_usd"]
    f = next((f for f in facts if (f["firm"], f["plan"]) == FACT[r["id"]]), None)
    if f is None:
        raise ValueError("no price facts for " + r["id"])
    return f["list_usd"] if isinstance(f["list_usd"], (int, float)) else None


def coin(r: dict, facts: list) -> dict:
    w = r["three_ways"][MARKET]
    if w["half"]["back_per_dollar"] != r["back_per_dollar"]:
        raise ValueError("%s: headline and table differ" % r["id"])
    n = r["price_usd"] if r["id"] in OURS else normal(r, facts)
    cost = n or r["price_usd"]                                       # the same money comes back; it is divided by the normal price
    g = lambda k: {e: w[e][k] for e in ("full", "half", "none")}  # noqa: E731
    kind = "seen at checkout, normally more" if r["id"] in OURS else "normal price" if n else "normal price not known"
    return {**base(r), "short": SHORT.get(r["id"], r["name"]), "cost": cost, "price": kind, "back": {e: round(v * r["price_usd"] / cost, 2) for e, v in g("back_per_dollar").items()},
            "pass": g("pass_pct"), "paid": g("first_payout_pct"), "days": r["days_med"]}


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
    return {**base(r), "fees": r["fees_note"], "steps": r.get("steps") or [], "v": v, "tone": tone, "ends": r.get("ends")}


def build(src: dict, facts: list, today: str) -> dict:
    open_ = [r for r in src["rows"] if not r.get("ends") or r["ends"] >= today]
    coins = sorted((coin(r, facts) for r in open_ if r.get("three_ways")), key=lambda r: -r["back"]["half"])
    if not coins:
        raise ValueError("no tested account in the file")
    rest = [r for r in open_ if not r.get("three_ways")]
    offers = [side(r) for r in rest if r.get("sure_usd") or r["id"] == "bank-direct"]
    crypto = [side(r) for r in rest if r["kind"] == "crypto prop"]
    done = {r["id"] for r in offers + crypto}
    own = [side(r) for r in rest if r["id"] not in done]
    t, half = coins[0], sum(r["back"]["half"] >= 1 for r in coins)
    lose = 100 - round(t["paid"]["half"])
    one = "No small account is worth buying now. Even the best one %s at half our edge, and about %d in 100 lose the whole fee." % ("only breaks even" if 0.9 <= t["back"]["half"] < 1.15 else "pays a little" if t["back"]["half"] >= 1.15 else "loses", lose)
    worth = [r for r in coins if r["back"]["half"] >= 1]
    means = "No new account until one is lost: that is the house rule. "
    if worth and all(r["id"] in OURS for r in worth):
        means += "At normal prices every one gives back less than it costs. Only the MFFU Builder at the price seen at checkout comes out a little ahead, and that is within the error of the test. "
    else:
        means += "%d of %d give back more than they cost at half our edge, and that is within the error of the test. " % (half, len(coins))
    means += "With no edge left every one of them loses."
    if any(r["back"]["none"] >= 1 for r in coins):
        raise ValueError("an account pays with no edge: read the words again")
    if any(r.get("sure_usd") for r in open_):
        means += " The gift cards further down are surer, but slow: Webull or Coinbase, not both. Webull needs 1,000 dollars locked until March, it stays yours. Coinbase needs one crypto buy."
    checked = [s["checked"] for r in open_ for s in r["source"] if s.get("checked")]
    d = {"id": "smallacct", "asof": min(checked), "made": src.get("made", "")[:10], "one": one, "means": means, "pay": half, "lose": lose, "rows": coins,
            "more": [g for g in ({"t": "Surer money, one time only", "rows": offers}, {"t": "Your own money, Bitcoin and contests", "rows": own},
                                 {"t": "Crypto accounts: a warning", "note": "We have no Bitcoin rule that wins, so these were tried with coin flips only. A firm that sells below what luck alone costs has to refuse payouts or run out of money.", "rows": crypto}) if g["rows"]],
            "source": "Each firm's own rules and price page, opened by hand. Odds: our noise-area trades at 1 micro, days like 2025 and 2026, one account for one year, 5,000 tries, fees counted. Half the edge is a careful guess, not a measurement. Normal prices, except the two MFFU Builder rows: those are at the price seen at checkout"}
    hit = CODES.search(json.dumps(d))
    if hit:
        raise ValueError("a discount code is in the text (%s)" % hit[0])
    return d


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--src", default=SRC)
    ap.add_argument("--out", default=OUT)
    ap.add_argument("--today", default=dt.datetime.now(ZoneInfo("America/New_York")).date().isoformat())
    a = ap.parse_args(argv)
    try:
        facts = json.load(open(os.path.join(os.path.dirname(a.src), "facts_futures.json"), encoding="utf-8"))
        d = build(json.load(open(a.src, encoding="utf-8")), facts if isinstance(facts, list) else next(v for v in facts.values() if isinstance(v, list)), a.today)
    except (OSError, ValueError, KeyError) as e:
        print("smallacct: %s; last good file kept" % str(e)[:140])
        return 0 if os.path.isfile(a.out) else 1
    cc.write(a.out, d)
    return 0


if __name__ == "__main__":
    sys.exit(main())
