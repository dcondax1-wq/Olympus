"""python -m memelab.strategies.ledger [done] : research/wave1226/m-tests.json, numbers read from tests.json."""
from __future__ import annotations

import json
import os
import sys

from . import run as R
from .report import m


def main(done):
    d = json.load(open(R.OUT, encoding="utf-8"))
    A, s = d["after"]["rules"], d["second"]
    md, js = "research/memelab/tests.md", "memelab/strategies/"
    it = [dict(t="Tested, rule %d of 12, %s: %s Result %s per $100 buy over %s buys in %d weeks (older half %s, newer half %s, bitcoin same days %s). %s." % (
        r["id"], r["name"], r["plain"], m(r["all"]["net"]), format(r["all"]["trades"], ","), r["all"]["weeks"], m(r["older"]["net"]), m(r["newer"]["net"]), m(r["all"]["btc"]), r["verdict"]), k="test", p=md) for r in d["rules"]]
    h, w = d["hold_every_coin"], A["crash_dip"]["best_week"]
    it += [
        dict(t="Buying all %d meme coins on their second day and holding to %s (middle hold %.0f months): %d ended up. Middle coin $%.0f of $100 left, bitcoin $%.0f; average $%.0f against $%.0f. The end date matters: on %s it was %d of %d up." % (h["trades"], h["to"], h["months_middle"], h["up"], 100 + h["median"], 100 + h["btc_median"], 100 + h["net"], 100 + h["btc"], h["earlier"]["day"], h["earlier"]["up"], h["earlier"]["coins"]), k="result", p=md),
        dict(t="Buying crashes looks like the best idea, but one single week (%s, %d coins in the same crash) made %s, all the others together lost money (whole result %s)." % (w["week"], w["buys"], m(w["made"], 0), m(w["of_total"], 0)), k="found", p=md),
        dict(t="Second check on %d forgotten coins (SafeMoon, Squid Game, Saitama...): %d of %d rules up in both halves, and all of them minus without their best 5%%." % (s["n"], s["holds_up"], len(s["rules"])), k="test", p=md),
        dict(t="Coinbase hourly candles sometimes hold a whole month in one hour, which leaks the future into any test: found, filtered, test added.", k="found", p=js + "fetch.py"),
        dict(t="Free daily prices of dead coins hold broken prints (a $100 buy \"became\" $1 billion): found, filtered here, and since mended in m-data's file.", k="found", p=js + "second.py"),
        dict(t="A list of %d memes with delisted ones kept in (%d left their exchange), and who is missing said out loud." % (d["universe"]["n"], d["universe"]["stopped"]), k="new", p=js + "universe.json"),
        dict(t="The rules were saved before the test ran, a test proves no rule can see the future, and four rules were written twice in different code: all trades matched.", k="new", p="memelab/tests/test_strategies.py")]
    f = d["first_run"]
    it.append(dict(t="Exchange fee raised from 0.6%% to 0.9%% a side after the first run (red team's finding): a $100 round trip now costs $%.2f instead of $%.2f. All 12 rules rerun, no rule or mark changed, %d still pass." % (d["round_trip_cost"], f["round_trip_cost"], d["passed"]), k="fix", p=md))
    sp = json.load(open(os.path.join(R.E.HERE, "spread.json"), encoding="utf-8"))
    big = sorted(d["rules"], key=lambda r: -r["all"]["net"])[:5]
    it += [dict(t="Two mistakes of our own fixed: Saber was in the meme list, and coins that only left one exchange (MemeCore and 5 others) were counted as $0. All 12 rules rerun: no verdict changed, no rule, setting or mark changed.", k="fix", p=md),
           dict(t="How big an edge must be before this test can see it: $%.0f to $%.0f per $100 buy for the five best looking rules. Smaller ones stay hidden, so 'not told from luck' is not 'worthless'." % (min(r["could_see"][0] for r in big), max(r["could_see"][0] for r in big)), k="result", p=md),
           dict(t="Real spread on %d small Kraken memes tonight: $%.2f per $100 round trip for the middle one, the rules were charged $%.2f. The results are too kind." % (sp["n"], sp["middle"], sp["charged"]), k="found", p=js + "spread.json")]
    P = d.get("pools")
    left = ["Nothing is proven: the best looking rule would need about %d years of the same results (estimate)." % min(a["years_to_prove"] for a in A.values() if a.get("years_to_prove")),
            "For m-data: check Coinbase hourly bars for whole weeks or months in one hour (memelab/strategies/fetch.py clean_hours), and DefiLlama daily prices for broken prints (second.py repair). The daily file is already mended.",
            "For m-paper: if paper rules are wanted, 'Buy the crash' and 'Weekly leaders' with the exact settings in rules.json are the two worth recording forward. Paper only.",
            "Costs are the shared estimates, not quotes; a thin Kraken coin costs more than %.1f%% a round trip." % d["round_trip_cost"]]
    if P and any(r["sold"] for r in P["rules"]):
        for r in P["rules"]:
            if r["sold"]:
                it.append(dict(t="First count on pools (%s), %s: %s per $100 after an hour, middle buy %s, %d sold, %d gone. Too few days to prove anything." % (r["how"], r["name"], m(r["net"]), m(r["median"]), r["sold"], r["dead"]), k="test", p=md))
        left.append("New pools: a few days is not proof. Run again after some weeks of looks.")
    else:
        left.append("New pools: not enough looks one hour apart yet; the code is ready (memelab/strategies/pools.py).")
    out = dict(lane="m-tests", done=done, summary="12 ways to trade meme coins, tested with costs on %d coins: none of the 12 can be told from luck. Buying them all and holding to %s left $%.0f of $100 for the middle coin, bitcoin $%.0f." % (d["universe"]["n"], h["to"], 100 + h["median"], 100 + h["btc_median"]), items=it, wire=[], left=left)
    p = os.path.join(os.path.dirname(R.OUT), "..", "wave1226", "m-tests.json")
    os.makedirs(os.path.dirname(p), exist_ok=True)
    json.dump(out, open(p, "w", encoding="utf-8"), indent=1, ensure_ascii=False)
    print(len(it), "items", out["summary"])


if __name__ == "__main__":
    main("done" in sys.argv[1:])
