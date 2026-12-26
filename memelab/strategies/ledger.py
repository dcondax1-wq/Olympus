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
        dict(t="Buying all %d meme coins and holding: %d%% ended up, the middle one kept $%.0f of $100 (bitcoin same days: $%.0f)." % (h["trades"], round(100 * h["win"]), 100 + h["median"], 100 + h["btc"]), k="result", p=md),
        dict(t="Buying crashes looks like the best idea, but one single week (%s, %d coins in the same crash) made %s, all the others together lost money (whole result %s)." % (w["week"], w["buys"], m(w["made"], 0), m(w["of_total"], 0)), k="found", p=md),
        dict(t="Second check on %d forgotten coins (SafeMoon, Squid Game, Saitama...): %d of %d rules up in both halves, and all of them minus without their best 5%%." % (s["n"], s["holds_up"], len(s["rules"])), k="test", p=md),
        dict(t="Coinbase hourly candles sometimes hold a whole month in one hour, which leaks the future into any test: found, filtered, test added.", k="found", p=js + "fetch.py"),
        dict(t="Free daily prices of dead coins hold broken prints (a $100 buy \"became\" $1 billion): found, filtered here, and since mended in m-data's file.", k="found", p=js + "second.py"),
        dict(t="A list of %d memes with dead and delisted ones kept in (%d stopped trading), and who is missing said out loud." % (d["universe"]["n"], d["universe"]["stopped"]), k="new", p=js + "universe.json"),
        dict(t="The rules were saved before the test ran, a test proves no rule can see the future, and four rules were written twice in different code: all trades matched.", k="new", p="memelab/tests/test_strategies.py")]
    f = d["first_run"]
    it.append(dict(t="Exchange fee raised from 0.6%% to 0.9%% a side after the first run (red team's finding): a $100 round trip now costs $%.2f instead of $%.2f. All 12 rules rerun, no rule or mark changed, %d still pass." % (d["round_trip_cost"], f["round_trip_cost"], d["passed"]), k="fix", p=md))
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
    out = dict(lane="m-tests", done=done, summary="12 ways to trade meme coins, tested with costs on %d coins: none can be told from luck. Holding them all kept $%.0f of $100 for the middle coin." % (d["universe"]["n"], 100 + h["median"]), items=it, wire=[], left=left)
    p = os.path.join(os.path.dirname(R.OUT), "..", "wave1226", "m-tests.json")
    os.makedirs(os.path.dirname(p), exist_ok=True)
    json.dump(out, open(p, "w", encoding="utf-8"), indent=1, ensure_ascii=False)
    print(len(it), "items", out["summary"])


if __name__ == "__main__":
    main("done" in sys.argv[1:])
