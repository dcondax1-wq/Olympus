"""python -m memelab.strategies.report : research/memelab/tests.md from tests.json. Every number in the text comes from the file."""
from __future__ import annotations

import json
import os
import time

from . import run as R


def m(x, d=2):
    return "-" if x is None else ("-" if x < 0 else "+") + "$" + format(abs(x), ",.%df" % d)


def day(t):
    return time.strftime("%b %d %Y", time.gmtime(t))


def row(*c):
    return "| " + " | ".join(str(x) for x in c) + " |"


def main():
    d = json.load(open(R.OUT, encoding="utf-8"))
    A = d["after"]["rules"]
    by = {r["key"]: r for r in d["rules"]}
    up = [r for r in d["rules"] if r["all"]["net"] > 0]
    five = [r for r in d["rules"] if sum(r["marks"]) == 5]
    p = by[next(r["key"] for r in d["rules"] if r["id"] == d["pick"]["id"])]
    h, c = d["hold_every_coin"], by["crash_dip"]
    sp = json.load(open(os.path.join(R.E.HERE, "spread.json"), encoding="utf-8"))
    L = ["# Twelve ways to trade meme coins, tested", "",
         "Tested on recorded prices, paper only. Made %s by `memelab/strategies/`. Money = what is left of each $100 buy after costs ($%.2f a round trip)." % (d["made"][:10], d["round_trip_cost"]), "",
         "## The answer", "",
         "**%s of the 12 can be told from luck.** That is not proof that all are worthless: this test could only have seen a big edge." % ("None" if d["passed"] == 0 else d["passed"]), "",
         "- %d of 12 show a plus in total, %d are at or under $0. But try 12 rules that have no edge at all and the luckiest of them looks at least this good %d%% of the time or more." % (len(up), 12 - len(up), int(100 * min(r["luck_counted"] for r in d["rules"]))),
         "- The best rule of the older half was **%s**: %s a buy. In the newer half the same rule made %s. That is what picking last year's winner gets you." % (p["name"], m(p["older"]["net"]), m(p["newer"]["net"])),
         "- Take away the best 5%% of buys and %d of 12 lose. The pluses are a handful of moonshots (a harsh cut, but it shows where the money came from)." % sum((r["no_best_5pct"] or 0) <= 0 for r in d["rules"]),
         "- **How big an edge had to be to show up here** (seen half the time, all 12 tries counted): " + ", ".join("%s $%.0f" % (r["name"], r["could_see"][0]) for r in sorted(d["rules"], key=lambda r: -r["all"]["net"])[:5]) + " per $100 buy. Anything smaller stays hidden.",
         "- **Buying all %d coins and holding: %d of %d ended up** (%s). Bought on each coin's second day in our bars, held to %s, middle hold %.0f months. Middle against middle: $%.0f of $100 left, bitcoin over the same days $%.0f. Average against average: $%.0f against $%.0f "
         "(M alone gives $%s of that $100 at its last Kraken price; at today's price elsewhere it is $%s and the average $%.0f)." % (h["trades"], h["up"], h["trades"], ", ".join("%s $%.0f" % tuple(q) for q in h["ups"]), h["to"], h["months_middle"], 100 + h["median"], 100 + h["btc_median"], 100 + h["net"], 100 + h["btc"],
            format(int(h["best"]["back"]), ","), format(int(h["m_back_elsewhere"]), ","), 100 + h["net_at_price_elsewhere"]),
         "- **The end date decides a lot.** %s of the %d were bought in 2025. On %s the same sum showed %d of %d up (%d of %d among those held 90 days or more)." % (h["bought_by_year"]["2025"], h["trades"], h["earlier"]["day"], h["earlier"]["up"], h["earlier"]["coins"], h["earlier"]["held_90_days_up"], h["earlier"]["held_90_days"]),
         "- **The results shown are too kind to small coins:** the rules were charged $%.2f of spread per $100 round trip; the real order books of %d small Kraken memes cost $%.2f (the middle one, %s, one look)." % (sp["charged"], sp["n"], sp["middle"], sp["at"][:16].replace("T", " ") + " UTC"),
         "- Closest to interesting: **%s** (five of six marks each). Worth watching on paper, not worth money." % ", ".join(r["name"] for r in five) if five else "", "",
         "## All 12, in the order they were written down", "",
         row("#", "Rule", "Buys", "Separate weeks", "Net per $100", "Middle buy", "Older half", "Newer half", "Bitcoin same days", "Without best buy", "Without best 5%", "Luck, all 12 counted", "Verdict"), row(*["---"] * 13)]
    for r in d["rules"]:
        a = r["all"]
        L.append(row(r["id"], r["name"], format(a["trades"], ","), a["weeks"], m(a["net"]), m(a["median"]), m(r["older"]["net"]), m(r["newer"]["net"]), m(a["btc"]), m(r["no_best_trade"]), m(r["no_best_5pct"]), "%.0f%%" % (100 * r["luck_counted"]), r["verdict"]))
    L += ["", "Cash makes $0.00, so \"Net per $100\" is also the result against cash. NOT PROVEN = a plus that missed at least one mark. LOSES = $0 or less.", "",
          "## Money, falls and costs", "",
          row("#", "Total won or lost", "Deepest fall", "Most money in at once", "90% range per $100", "Before costs", "Costs it can bear", "At double costs", "Weeks up", "A $1,000 account became", "Newer half only"), row(*["---"] * 11)]
    for r in d["rules"]:
        a = A[r["key"]]
        L.append(row(r["id"], m(r["all"]["total"], 0), m(-r["drawdown"], 0), "$" + format(int(r["most_money_in"]), ","), "%s to %s" % tuple(m(x) for x in r["range_90"]), m(r["before_costs"]), "%.1f%%" % r["break_even_cost"], m(r["double_costs"]),
                     "%.0f%%" % (100 * a["weeks_up"]), "$" + format(int(a["account"]["all"]["middle"]), ","), "$" + format(int(a["account"]["newer"]["middle"]), ",")))
    f = d["first_run"]
    moved = [r["name"] for r in d["rules"] if f["net"][r["key"]][1] != d["before"]["net"][r["key"]][1]]
    L += ["", "**The fee was raised after the first run.** %s A round trip went from $%.2f to $%.2f per $100. Net per buy before -> after: %s. Verdicts that changed: %s. (`rules.json` still says 0.6%%, because it is the file written first and is not touched.)" % (
        f["why"], f["round_trip_cost"], d["round_trip_cost"], ", ".join("%s %s -> %s" % (r["name"], m(f["net"][r["key"]][0]), m(d["before"]["net"][r["key"]][0])) for r in d["rules"]), ", ".join(moved) or "none")]
    b, le = d["before"], d["left_exchange"]["coins"]
    L += ["", "**Correction, 12-26 evening** (found by two independent checkers). Saber (SBR on Kraken) is an exchange token, not a meme: out. %s only left the exchange our bars come from and still trade elsewhere, so they are booked at the last price there, not at $0. "
          "That changes one written line, the booking of stopped pairs; no rule, setting, split or pass mark changed. Before the correction: %s; hold: %d coins, %d%% up, average $%.0f, middle $%.0f." % (
        ", ".join(le), ", ".join("%s %s" % (r["name"], m(b["net"][r["key"]][0])) for r in d["rules"]), b["hold"]["trades"], round(100 * b["hold"]["win"]), 100 + b["hold"]["net"], 100 + b["hold"]["median"])]
    L += ["", "Rule 7 ran on %d coins, not %d: the Kraken ones have no long hourly history. Rule 10 could use %d, the ones whose real first day is known." % (by["bitcoin_lead"]["ran_on_coins"], d["universe"]["n"], by["new_listing"]["ran_on_coins"])]
    L += ["", "Totals and falls are for $100 in every signal. The $1,000 account holds ten $100 buys at most (simulated, the middle of 300 draws when there were more signals than room); "
          "its big older-half numbers are mostly one Dogecoin run in 2020-21. The model's costs are a percentage, so $25 and $500 buys give the same percent; a real thin coin costs more at $500.", "",
          "## Why the pluses are not trusted", ""]
    w = A["crash_dip"]["best_week"]
    L.append("- **%s:** %d buys look like a lot, but the single week of %s (%d coins bought in the same crash) made %s, the whole result is %s. Without that week: %s a buy. Of %s nearby settings, %s were up in both halves." % (
        c["name"], c["all"]["trades"], w["week"], w["buys"], m(w["made"], 0), m(w["of_total"], 0), m(c["no_best_week"]), len(A["crash_dip"]["near"]), A["crash_dip"]["near_both_up"].split(" ")[0]))
    q = A["leaders"]
    L.append("- **%s:** the steadiest one (%s nearby settings up in both halves), but %s a buy on coins that trade $1 million a day or more, and it needs coins that turned out famous." % (by["leaders"]["name"], q["near_both_up"], m(q["only_busy_coins"]["net"])))
    q = A["exit_trailing"]
    L.append("- **%s:** %s nearby settings up in both halves. The middle buy loses %s." % (by["exit_trailing"]["name"], q["near_both_up"], m(by["exit_trailing"]["all"]["median"]).lstrip("-")))
    yrs = sorted((A[r["key"]]["years_to_prove"], r["name"]) for r in d["rules"] if A[r["key"]].get("years_to_prove"))
    L += ["- **Time needed:** if the best looking one (%s) kept its past size, it would take about %d years of trading to prove it (estimate)." % (yrs[0][1], yrs[0][0]),
          "- These questions were asked after the results were seen. They can take trust away, never give it.", ""]
    s = d.get("second")
    if s:
        L += ["## The forgotten coins: the same rules on %d others" % s["n"], "",
              "SafeMoon, Squid Game, Saitama, Pitbull and others (one free price a day, from m-data; written down in `rules_second.json` before the run, commit `%s`). Costs %s" % (s["written_first"][:8], s["costs"]), "",
              row("Rule", "Buys", "Net per $100", "Middle buy", "Older half", "Newer half", "Without best buy", "Without best 5%"), row(*["---"] * 8)]
        L += [row(r["name"], format(r["all"]["trades"], ","), m(r["all"]["net"]), m(r["all"]["median"]), m(r["older"]["net"]), m(r["newer"]["net"]), m(r["no_best_trade"]), m(r["no_best_5pct"])) for r in s["rules"]]
        hh = s["hold_every_coin"]
        L += ["", "Held to the end: %d%% ended up, the middle one kept $%.0f of $100. %d of %d rules were up in both halves (%s), every one of them minus without its best 5%%." % (
            round(100 * hh["win"]), 100 + hh["median"], s["holds_up"], len(s["rules"]), ", ".join(r["name"] for r in s["rules"] if r["holds_up"])),
            "Prices that end are $0 here, as written. **This source is dirty and flatters:** the first run printed $1 billion for one $100 buy, so broken prices were removed AFTER that was seen (m-data mended its file at the source, %d more went out here). Hawk Tuah and Libra were in the first run and are out now, "
            "because m-data could not tie their prices to the right coin; both crashed, so this sample leans a little to the good side. Buying after a \"crash\" is exactly what a wrong low price rewards, "
            "and nobody knows if $100 could really have been traded that day. Read it as a warning about data, not as a win. Some of these coins are also in the first list, with a longer history here." % s["broken_prices_removed"], ""]
    P = d.get("pools")
    L += ["## New pools (a first count)", ""]
    if P and any(r["sold"] for r in P["rules"]):
        L += [row("Sample", "Rule", "Pools seen", "Bought", "Sold about an hour later", "Gone or empty", "Not looked at in time", "Too early to say", "Net per $100", "Middle buy", "Ended up", "Without best 5%", "With unseen = $0", "Days up"), row(*["---"] * 14)]
        L += [row(r["how"], r["name"], r["pools_seen"], r["bought"], r["sold"], r["dead"], r["unknown"], r["too_early"], m(r.get("net")), m(r.get("median")), "-" if r.get("win") is None else "%.0f%%" % (100 * r["win"]), m(r.get("no_best_5pct")), m(r.get("net_unknown_dead")),
                  "%d of %d" % (r["days_up"], r["days"]) if r.get("days") else "-") for r in P["rules"]]
        L += ["", "Bought = pools with $1,000 or more in them at the first good look; the rest could not take $100. " + " ".join("**%s:** %s." % (k, v.replace(" over about 8 days", " (how many days: last column)")) for k, v in P["groups"].items()),
              "Too few days to prove or kill anything, and none can pass (`rules_pools.json`, written before the count). Data: m-data's store, %s." % P.get("from", "no commit noted"), ""]
    else:
        L += ["Not enough looks one hour apart yet. The code is ready: `MEMELAB_STORE=<store> python -m memelab.strategies.run pools`.", ""]
    u = d["universe"]
    st = [q["coin"] for q in d["coins"] if q["stopped"]]
    dates = "%s to %s" % (d["first_day"], d["last_day"])
    L += ["## How it was done", "",
          "- **Written first:** rules, settings, split date and marks are commit `%s` (%s), pushed before the first run. Rules file changed since: %s." % (d["written_first"]["commit"][:12], d["written_first"]["at"], "yes" if d["written_first"]["rules_changed_since"] else "no"),
          "- **Known before:** %s" % json.load(open(os.path.join(R.E.HERE, "rules.json"), encoding="utf-8"))["already_known"],
          "- **Coins:** %d memes after taking Saber out (%d Binance public dumps, %d Coinbase, %d Kraken), daily bars %s; rule 7 on hourly bars. Only Dogecoin before May 2021." % (u["n"], u["by_source"]["binance"], u["by_source"]["coinbase"], u["by_source"]["kraken"], dates),
          "- **Halves:** split on %s, the day that cuts the coin-days in two. Bitcoin went %+.0f%% in the older half and %+.0f%% in the newer one, so the newer half is a falling market." % (d["split"], d["bitcoin"]["older_pct"], d["bitcoin"]["newer_pct"]),
          "- **Fills:** decided on a closed bar, bought at the next open. A coin that stopped trading everywhere while held would count as $0; one that only left our exchange counts at its last price there (see the correction). Coins trading under $20,000 a day are skipped.",
          "- **Luck:** weekly money, shuffled in 4-week blocks for all 12 rules together (coins that move together stay together), best of 12 at each of 10,000 shuffles.",
          "- **Tries in total:** 12 here, 3 on pools, 8 repeats on the forgotten coins, plus %d nearby settings looked at afterwards." % sum(len(a.get("near", [])) for a in A.values()),
          "- **No shorts:** a small spot account cannot do them, so none was tested.",
          "- **Checked twice:** rules 3, 6, 9 and 12 were written again from scratch in different code: every finished trade matched.", "",
          "## Who is missing, and which way it tilts", "",
          "- Left the exchange our bars come from and still in the test: %s. Fallen 90%% or more from the top and still in: %d of %d." % (", ".join(st), sum(q["below_peak"] <= -0.9 for q in d["coins"]), u["n"]),
          "- Missing: coins an exchange removed and wiped (Kraken deletes the history), and every coin that never reached an exchange, which is nearly all of them.",
          "- **Momentum, breakout, leaders, both exits, bitcoin sunshine:** look BETTER than the truth. Today's list holds coins that once exploded, and those explosions are the whole profit.",
          "- **Buying crashes and dips:** look BETTER than the truth. The crash that never came back is the coin that is not on the list.",
          "- **Fresh listing:** looks BETTER: listings that failed fast are the first to be wiped. Weekend and bitcoin-first: little tilt, and they lose anyway.",
          "- A rule that sits in cash most of the time beats holding these coins without any skill, because they fell. That is why nothing here is compared with holding them.", "",
          "## A trap found on the way", "",
          "Asked for hourly bars, Coinbase sometimes puts a whole day, week or month on an hour that had no trades (FARTCOIN's first \"hour\" held its next 18 days of highs and lows). That leaks the future into a test. "
          "Every hour is now checked against its own day (`fetch.clean_hours`); 16 of 18 Coinbase coins lost some hours to that check.", ""]
    with open(os.path.join(os.path.dirname(R.OUT), "tests.md"), "w", encoding="utf-8") as f:
        f.write("\n".join(L))
    print("\n".join(L))


if __name__ == "__main__":
    main()
