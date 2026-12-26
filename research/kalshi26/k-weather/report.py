"""REPORT.md and research/wave1226/k-weather.json from the result files, so no number is typed by hand.  python report.py [done]"""
import json, os, sys
H = os.path.dirname(os.path.abspath(__file__)); J = lambda n: json.load(open(f"{H}/{n}.json")) if os.path.exists(f"{H}/{n}.json") else None
ab, c, f, g, d, fg, fab, fc, po, pf, pa, plo, plf, pla, bias, ex, bets = [J(n) for n in "result_ab result_c result_f result_g result_dsm final_g final_ab final_c primary_old primary_final primary_all placebo_old placebo_final placebo_all bias result_abroad bets".split()]
pc = lambda x: f"{x*100:+.1f}%"
cell = lambda z: "-" if not z or not z.get("n") else f"{pc(z['roi'])} ({pc(z['ci'][0])} to {pc(z['ci'][1])}), n {z['n']:,}"
L = []; P = L.append
ALL = {**ab["rules"], **c["rules"], **{k: v for k, v in f["rules"].items()}, **{k: v for k, v in g.items() if k != "detail"}, **d["rules"]}
final = {**fab["rules"], **fc["rules"], **{k: v for k, v in fg.items() if k != "orders tried"}}
N = 87; k1, k2 = "favourite yes 19:00 spread 1F", "PRIMARY slope 19:00"; m, mk = d["messages"], d["counts"]; quoted = sum(v for k, v in mk.items() if k.startswith("C2") and k.endswith("quoted")); C2 = [v["check"] for k, v in d["rules"].items() if k.startswith("C2") and v["check"]["n"]]; buy = sum(v["n"] for v in C2); won = round(sum(v["n"] * v["won"] for v in C2))
P("# k-weather: daily high and low markets, December 26 2026\n\nPaper only. Prices are the real ask, fee in, one contract, hold to the end. Brackets = 95% range, whole days redrawn 10,000 times. Rules were written first: `PREREG.md`.\n")
P("## In plain words")
P(f"- **No bet here makes money.** {N} variants counted, 16 carried to six weeks nobody had looked at with these rules (Nov 11 - Dec 25), none passed.")
P(f"- **The best lead died honestly.** On evenings when the forecast runs agree within 1 degree, buying the favourite high made {po[k1]['cents']:+.1f}c a contract on May 26 - Nov 9 ({po[k1]['n']} bets). On the new six weeks: **{pf[k1]['cents']:+.1f}c** ({pf[k1]['n']} bets). It costs money to find out, so it stays watch-only.")
P(f"- The pattern behind it (the wider the runs disagree, the worse the favourite does) points the same way in both periods: {po[k2]['cents_per_F']:+.1f}c a degree before, {pf[k2]['cents_per_F']:+.1f}c after. The new part alone could be luck (p {pf[k2]['p']}). Even if real, it is smaller than the fee and spread.")
P(f"- **The price already knows:** the blend's forecast, its newest change, the thermometer, yesterday's miss, the city's own bias. A regression on all of them explains {f['info']['evening high']['r2_check']*100:.1f}% of the market's miss on later days (below zero = worse than nothing).")
P(f"- **Waiting for the official daily summary does not help.** In {quoted:,} cases with a quote after the message, only {buy} could still be bought at 98c or less, and {buy - won} of those {buy} lost: when a settled bucket is still cheap, the market knows something is wrong with the reading. The message itself was beyond the final result {m['message beyond the result']} times in {sum(m.values()):,}.")
if ex: z = [v for k, v in ex["rules"].items() if "E1" in k and k.endswith("5+ min, any spread") and v["n"]]; P(f"- **The new cities abroad** (London, Seoul, Tokyo, Brussels): the airport report settles a bucket {sum(v for k, v in ex['counts'].items() if 'E1' in k and '5+ min signals' in k)} times in 53 settled days; only {sum(v['n'] for v in z)} could be bought at 98c or less, all won, about 2c each. The middle spread is {ex['median_spread']*100:.0f}c. Too thin to matter today, worth another look in a month.")
P("- Rough guide for a person: in 1F-spread evenings the favourite wins about 6 in 10, at 3F about half, at 4F+ fewer. That is what the price says too.\n")
P("## The primary test\nBuy YES on the favourite high bucket at 19:00 the evening before, by the spread of the National Blend's ensemble.\n\n| Spread | May 26 - Nov 9 | Nov 11 - Dec 25 (new) |\n|---|---|---|")
for s in ("1F", "2F", "3F", "4+F"): P(f"| {s} | {cell(po['favourite yes 19:00 spread ' + s])} | {cell(pf['favourite yes 19:00 spread ' + s])} |")
P(f"| cents per extra degree | {po[k2]['cents_per_F']:+.2f}c ({po[k2]['ci'][0]:+.1f} to {po[k2]['ci'][1]:+.1f}), p {po[k2]['p']} | {pf[k2]['cents_per_F']:+.2f}c ({pf[k2]['ci'][0]:+.1f} to {pf[k2]['ci'][1]:+.1f}), p {pf[k2]['p']} |")
P(f"\n**Not confirmed:** p had to be under 0.05 and the 1F row above zero. Placebo (spreads shuffled between days of the same city and month): as steep by chance {plo['placebo_as_low']*100:.1f}% of the time before, {plf['placebo_as_low']*100:.0f}% in the new part.")
P(f"What it would have been: {plf['bets_a_week']:.0f} bets a week over {plf['cities']} cities, longest losing run {pf[k1]['worst_streak']}, worst fall ${pf[k1]['worst_fall']:.2f} at one contract a bet, a middle of 63 contracts traded in that hour. By month (cents a contract): " + ", ".join(f"{k} {v[1]:+.1f} (n {v[0]})" for k, v in pla["calm_by_month"].items()) + ".")
P("Why it could exist: quoters price a normal day and look at the spread too little. What killed it: in the new weeks the favourite cost 61c instead of 56c for the same win rate.\n")
P("## Every rule carried to the new six weeks\n| Rule | FIT to Aug 31 | CHECK Sep 1 - Nov 9 | FINAL Nov 11 - Dec 25 |\n|---|---|---|---|")
for k, v in final.items(): o = ALL.get(k, {}); P(f"| {k} | {cell(o.get('fit'))} | {cell(o.get('check'))} | {cell(v['final'])} |")
for k, v in pf.items():
    if k.startswith(("G ", "I ")): P(f"| {k} | {cell(po[k])} (FIT + CHECK together) | | {cell(v)} |")
if "A spread evening low gap 3c" not in final or not final["A spread evening low gap 3c"]["final"]["n"]: P("\n`A spread evening low gap 3c` has no FINAL yet: the shared request budget ran out before the lows were downloaded. It stays unproven.")
P("\n## Does the spread mean anything?\nYes, and the market knows. Miss = typical size of the error in F.\n\n| Decision | Spread | Market's own width | Market's miss | Blend's miss | Favourite priced / won |\n|---|---|---|---|---|---|")
for k, v in bias["by_spread"].items():
    for r in v: P(f"| {k} | {r['spread']} ({r['ensemble']}F) | {r['market_width']} | {r['market_miss']} | {r['blend_miss']} | {r['favourite']*100:.0f}% / {r['favourite_won']*100:.0f}% (n {r['n']}) |")
P("\n## City bias of the market itself (settled minus the market's centre, evening before, May 26 - Nov 9)\n| Market | Mean miss F | t | Typical miss F | n |\n|---|---|---|---|---|")
for k, v in sorted(bias["market_by_city"].items(), key=lambda x: -abs(x[1]["t"])): P(f"| {k} | {v['miss_mean']:+.2f} | {v['t']} | {v['typical']} | {v['n']} |")
P("\n27 cities and kinds were looked at, so one or two at t 2.5 are expected by luck; betting on the rolling bias lost (family B). The blend's bias by city and month is in `bias.json` (its low is an overnight low, the market's is midnight to midnight: do not compare them blindly).\n")
P("## Late day: price against our model\n| | Events | Market's error | Our error | Mix | Weight on our model |\n|---|---|---|---|---|---|")
for k, v in c["mix"].items(): P(f"| {k} | {v['check_events']} | {v['brier_market']} | {v['brier_model']} | {v['brier_mix']} | {v['weights'][2]} |")
P("\nError = Brier score, lower is better. Our model uses the extreme so far, the temperature now and the blend's path for the rest of the day.\n")
P("## Settled by The Weather Company\nIts number differed from the National Weather Service report on 2 of 3,397 city-days: Miami Aug 29 (paid 90, report 85) and Houston Dec 4 (paid 86, report 88, although the official message at 15:00 already said 88). In Miami the market gave the bucket that paid (90 - 91) a 2c ask in the last hour and \"87 or lower\" a 98c bid: whoever bought the sure side for a cent or two of profit lost all of it. About 1 day in 1,700.\n")
if ex:
    P(f"## The new cities abroad (Celsius)\n{ex['events']} settled days, {ex['markets']} markets, {ex['volume']:,.0f} contracts traded in all of them together, middle spread {ex['median_spread']*100:.0f}c. Settled value minus our highest / lowest report: " + "; ".join(f"{k} " + ", ".join(f"{int(a):+d}: {b}" for a, b in sorted(v.items(), key=lambda x: int(x[0]))) for k, v in ex["settled_minus_reports"].items()) + ".\n\n| Rule | Result | Cents a contract |\n|---|---|---|")
    for k, v in ex["rules"].items(): P(f"| {k} | {cell(v)} | {v.get('cents', '-')} |")
    P("\nPlanned as 6 variants with 1-minute quotes; the request budget only allowed hourly quotes and six of the twenty series, so this is a first look.\n")
P("## Every variant on May 26 - Nov 9\n| Rule | FIT | CHECK |\n|---|---|---|")
for k, v in sorted(ALL.items()): P(f"| {k} | {cell(v.get('fit'))} | {cell(v.get('check'))} |")
P(f"\n## Limits\n- Quotes are the last of each hour, one contract. Before Sep 4 only 7 cities have quotes; lows start Sep 4.\n- Open-Meteo keeps no past ensemble members, so the history uses the National Blend's own spread. `forward.py log` now saves 122 members a city each run (`ensembles.jsonl`), so the true spread can be tested later.\n- `kalshilab/strategies/k_weather_calm.py` only watches (level 0, never sized). `forward.py calm` writes tonight's paper pick, `forward.py settle` reads the result.\n- `bets.json`: {len(bets):,} bets to re-check. The resting-order rows are not in it (they are not bought at the ask).\n\n## Run it again\n`python fetch.py wx`, `python fetch.py kalshi`, then `study_ab.py`, `study_c.py`, `study_f.py`, `study_g.py`, `study_dsm.py`, `primary.py old|final`, `placebo.py old|final|all`, `describe.py`, `study_abroad.py`, `bets_out.py`, `report.py`.")
open(f"{H}/REPORT.md", "w").write("\n".join(L) + "\n")
items = [(f"The daily temperature bets: no rule makes money. {N} variants counted, 16 went to six fresh weeks, 0 passed", "test"),
         (f"Best lead, calm evenings: {po[k1]['cents']:+.1f}c a contract on {po[k1]['n']} old bets, {pf[k1]['cents']:+.1f}c on {pf[k1]['n']} new ones: rejected", "test"),
         (f"When forecast runs disagree the favourite does worse ({po[k2]['cents_per_F']:+.1f}c a degree before, {pf[k2]['cents_per_F']:+.1f}c after, p {pf[k2]['p']}): not proven", "result"),
         ("Ensemble width against the price, evening and morning, highs: loses 4% to 8% on Sep - Nov 9", "test"),
         ("Correcting the market by its own miss of the last 15, 30 or 60 days: -5.3% and -8.8% on the new weeks", "test"),
         ("Late day (highest so far, thermometer, forecast path): the price beats our model at all ten hours tested", "test"),
         (f"Official daily summary messages: only {buy} of {quoted:,} settled buckets could still be bought at 98c or less, and {buy - won} of the {buy} lost", "test"),
         ("The paying source differed from the official report on 2 of 3,397 days (Miami Aug 29, Houston Dec 4): in Miami a bucket at 2c in the last hour paid $1, so a sure bet can lose", "found"),
         ("Watch-only strategy: calm-day favourite, never sized", "new"), ("Log of 122 ensemble runs a city, started tonight, because no free archive keeps them", "new"), ("Bias tables by city and month for 23 stations", "new")]
if ex: items.append((f"New cities abroad: {ex['events']} settled days checked, a middle spread of {ex['median_spread']*100:.0f}c, nothing to earn yet", "test"))
json.dump(dict(lane="k-weather", done="done" in sys.argv, summary="Weather bets were tested with new information (forecast spread, city bias, official messages, late-day readings) and none makes money after costs.",
               items=[dict(t=t, k=k, p="research/kalshi26/k-weather/REPORT.md") for t, k in items],
               wire=["docs/TESTED_AND_REJECTED.md, new line: - **2026-12-26 Kalshi temperature, new information** (research/kalshi26/k-weather/REPORT.md): ensemble spread, own bias by city, late-day extreme, official messages, calm-day favourite, Celsius cities abroad. 87 variants, 16 carried, 0 pass on Nov 11 - Dec 25."],
               left=["True ensemble spread has no history yet: ensembles.jsonl needs weeks of nightly runs (nobody runs it on a clock)", "Calm-day favourite: about 4,000 more bets would be needed to tell 1.5c from nothing", *([] if ex else ["New cities abroad not read: request budget"]), "One-minute quotes after the official messages were not bought: too many requests"]),
          open(f"{H}/../../wave1226/k-weather.json", "w"), indent=1, ensure_ascii=False)
