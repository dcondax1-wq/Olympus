"""results.json + k8_forward.json + clock_replication.json -> strategies.json, the page's files and docs/kalshilab/BACKTEST_RESULTS.md, so no number is typed twice."""
import json, os
H = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(os.path.dirname(H))
J = lambda n: json.load(open(os.path.join(H, n), encoding="utf-8"))
R, K, C, CAL, FD = J("results.json"), J("k8_forward.json"), J("clock_replication.json"), J("calib.json"), J("fade_check.json")
W, B = R["weather"], R["broad"]
pc = lambda x, d=1: "n/a" if x is None else f"{100 * x:+.{d}f}%"
sg = lambda v: "no bets" if not v.get("n") else f"{pc(v['roi'])} ({pc(v['ci95'][0])} to {pc(v['ci95'][1])}), n {v['n']:,}"
num = lambda v, **k: {"bets": v["n"], "days": v["days"], "winRate": v["won"], "avgPrice": v["price"], "netPer$1": v["roi"], "ciLow": v["ci95"][0], "ciHigh": v["ci95"][1], **k}
wr, live = W["rules"], K["live3"]
AFT, FWD = live["after discovery Nov 19-Dec 24"], live["forward Dec 7-24 (new, read once)"]
f5, ctl, mk = wr["taker: NWS forecast says 5c+ too cheap, evening"], wr["buy everything (control)"], wr["maker: rest at every best bid (through fills)"]
PL = B["pooled"]; pool = lambda k: PL.get(k, {}).get("all", {"n": 0})
allT, allM, allMt = pool("taker | all | 24 h | all prices"), pool("maker | all | 24 h | all prices"), pool("maker_touch | all | 24 h | all prices")
cheap, fav = pool("taker | all | 24 h | 5-10c"), pool("taker | all | 24 h | 90-95c")
LD, ST = B["ladder"], W["sets"]
cells = sum(F[k]["cells_counted"] for F in (W, B) for k in ("taker_cells", "maker_cells")); carried = sum(F[k]["carried"] for F in (W, B) for k in ("taker_cells", "maker_cells")); surv = sum((F[k]["survive"] for F in (W, B) for k in ("taker_cells", "maker_cells")), [])
nrules = len(wr) - 1; variants = cells + nrules + len(FD["cells"]) + len(C["cells"])
S = []


def add(id, name, level, hypothesis, edge, evidence, data, risk, capital, scale, competition, fails, verdict, numbers=None, **k):
    S.append(dict(id=id, name=name, rank=len(S) + 1, level=level, hypothesis=hypothesis, edge=edge, evidence=evidence, data=data, risk=risk, capital=capital, scale=scale, competition=competition,
                  fails=fails, verdict=verdict, numbers=numbers or {}, complexity=k.get("complexity", "Low"), automation=k.get("automation", "Full"), validation=k.get("validation", "Medium")))


add("metals_clock", "Gold and silver clock", 3, "Gold and silver tend to drift the same way at a few fixed minutes (before the London gold auction, before the futures close), and the 15-minute markets open near 50c without pricing it.",
    "Buy gold down at 05:15 ET, gold and silver up at 16:45 ET, 20 seconds after the open, never over the highest price, hold 15 minutes.",
    f"Every settled window after the idea was found (Nov 19 - Dec 24): {AFT['n']} bets, {100*AFT['won']:.0f}% won at {100*AFT['price']:.0f}c, {sg(AFT)}. The newest 14 trading days alone: {sg(FWD)}. The same clock on platinum, palladium and copper: {sg(C['pool'])}.",
    "Kalshi's public trades. Free.", "Two of the three bets share one window; a bad week is normal.", "Small, back in 15 minutes.", "Tens of dollars a bet: the first minute is thin.", "Copyable by anyone who sees the clock.",
    "One line, set before the first bet (docs/kalshilab/VALIDATION_PLAN.md).", "Best lead we have. Paper only: the newest stretch alone still includes zero, and it fails on the sister metals.", num(AFT, newest14daysPer1=FWD["roi"]))
add("ladder", "Sets that must add up", 2, "Each range or step is quoted alone, so a full set can briefly cost less than it must pay.", "Buy every leg of a set for less than its smallest payout, fees in.",
    f"Temperature ranges: {ST['hits']} moments in {ST['event_hours']:,} event-hours, usually {100*(ST['median_edge'] or 0):.1f}c a set. Steps (above X against above Y): {LD['hits']} in {LD['pair_hours']:,} pair-hours. Hourly quotes, so size and speed are not proven.",
    "Kalshi's public order books. Free.", "A leg does not fill; a corrected reading.", "The whole set is paid up front.", "Cents a day at the sizes seen.", "Fast market makers check the same sums.", "The gap is gone before the last leg fills.",
    "Real but tiny. The scanner watches it because it costs nothing to look.", {"hits": ST["hits"], "eventHours": ST["event_hours"], "medianCents": round(100 * (ST["median_edge"] or 0), 2), "maxCents": round(100 * ST["max_edge"], 2)}, validation="Low")
add("late_public_number", "The answer is already half public", 2, "Some markets close after most of their number is out (weekly counts, weekly averages), and small traders are slow to finish the sum.", "Buy the late favourite at 80 to 98c when the rest cannot change it.",
    "Study of Nov 17 in this repo: +4.4% per $1 on the newer half (+2.2% to +6.0%, 110 bets, 1 loss), but -1.3% on the older half. Not repeated tonight.", "Public counters and Kalshi prices. Free, but one collector a series.", "One loss takes back 20 to 30 wins.",
    "Days, not minutes.", "About $3 a month at $10 a bet.", "Low: too small for professionals.", "A revision or a counting rule nobody read.", "Third to research: the reason is good, the proof is thin.", {"bets": 110, "netPer$1": .044, "ciLow": .022, "ciHigh": .06, "olderHalf": -.013}, complexity="Medium")
fr = wr["fade the forecast by 10c+ with a resting order, evening"]; ft = wr["fade the forecast by 10c+, evening"]
add("fade_forecast", "Against the weather forecast, with resting orders", 1, "People bet the public forecast too hard, so the other side is a little too cheap the evening before.", "When the forecast makes one side look 10c+ too cheap, rest an order on the other side.",
    f"New six weeks: {sg(fr['all'])}; older part {pc(fr['pick']['roi'])}, newer part {pc(fr['check']['roi'])}. Buying at the ask instead: {sg(ft['all'])}, and on Jun - Nov data that did not suggest the idea {sg(FD['pool']['evening 10c+'])}.",
    "Forecast guidance and Kalshi prices. Free.", "All cities share one weather system; fills come when the price moves against us.", "One day.", "Good: dozens of orders a day.", "Medium.", "The bad fills cost more than the saved spread.",
    "Not proven: the range includes zero. The best use of weather data we found, worth recording on paper once the engine can rest orders.", num(fr["all"]), complexity="Medium", validation="High")
add("resting_orders", "Resting orders instead of buying", 1, "Most series charge a resting order no fee, so waiting at the bid saves both the spread and the fee.", "Post at the best bid and wait.",
    f"Counting only orders the market traded through: weather {sg(mk['all'])}; all other kinds, 24 h before the end {sg(allM)}. If every touch filled: {sg(allMt)}. The truth is in between: you are filled when you are wrong.",
    "Order book recordings, which we do not have yet.", "Bad fills right before the price moves.", "Money is tied up in waiting orders.", "Limited by the queue.", "Professional market makers.", "Fills come mostly just before a loss.",
    "No edge from resting blindly. Only useful to enter a bet that is already good.", num(mk["all"], fillRate=W["maker_fill_rate"]), complexity="High", validation="High")
add("weather_forecast", "Weather forecast against the price", 0, "The public forecast might know more than the crowd about tomorrow's high.", "Buy what the forecast calls at least 5c too cheap.",
    f"New six weeks, 20 cities: {sg(f5['all'])}. The study before said -11.7%. The price forecasts better (Brier {W['brier']['evening']['check']['market']:.3f} against {W['brier']['evening']['check']['forecast']:.3f}).",
    "National Weather Service guidance and climate reports. Free.", "Cities share one weather system.", "Small, a day.", "Good volume.", "Traders already use newer models.", "The forecast is hours old when we can use it.", "Tested twice, loses twice. Kept only as a measuring stick.", num(f5["all"]))
add("favorite_longshot", "Cheap longshots cost too much", 1, "People overpay for a small chance at a big win.", "Sell the longshot, buy the favourite.",
    f"24 h before the end, all kinds: buying at 5 to 10c {sg(cheap)}; at 90 to 95c {sg(fav)}. Published studies find the same tilt, larger in older data.", "Kalshi prices. Free.", "A rare loss takes back many wins.", "Capital sits for a day or more to earn 1 to 5c.", "Large.",
    "Everybody knows it.", "The tilt is smaller than the spread and the fee.", "A reason never to buy longshots, not a way to earn.", num(fav) if fav["n"] else {})
add("carry", "Near-certain contracts, held for weeks", 2, "Money locked for weeks wants a reward.", "Buy at 97 to 99c, 7 to 60 days before the end.", "Study of Nov 18 in this repo: 98 of 98 won, +1.6% per $1. With no loss seen, the true loss rate could still be 3%, and 1.5% is enough to lose.", "Kalshi prices. Free.",
    "One surprise takes back 60 wins.", "Locked for about three weeks.", "Medium.", "Idle cash earns interest anyway.", "The first loss.", "Watch only. Needs about 3,000 bets to prove.", {"bets": 98, "winRate": 1.0, "netPer$1": .016}, validation="Very high")
add("econ_nowcast", "Inflation and jobs releases", 1, "A public nowcast could beat the crowd.", "Compare the nowcast with the ladder a day before.", "Study of Nov 13 in this repo: +5.1% per $1 but anywhere from -18% to +29%, and the nowcast forecasts worse than the price.", "Cleveland Fed, BLS. Free.", "One number decides everything.", "Days.", "Large.",
    "Economists and funds.", "12 releases a year: decades to prove.", "No edge shown.", {"bets": 126, "netPer$1": .051, "ciLow": -.18, "ciHigh": .29}, validation="Very high")
add("sports_consensus", "Sportsbook consensus against Kalshi", 1, "Sharp bookmakers set better odds than a slow Kalshi book.", "Remove the bookmaker's margin, buy what is cheaper on Kalshi.", "NOT TESTED against bookmakers: no free, permitted history of odds. Against Polymarket (Nov 17, this repo) the two almost never disagreed: 8 bets in 3 weeks.", "A paid odds feed. We do not have one.",
    "Injury news reaches others first.", "Hours.", "The largest volume on Kalshi.", "Very high.", "The gap closes in seconds.", "Open question. Needs data we do not pay for.", {}, complexity="High", validation="High")
add("thermometer", "Watching the thermometer during the day", 0, "Once the high is reached, some ranges are dead or certain.", "Buy the known side before the price moves.", "Studies of Nov 13 in this repo: after the reading is public the price is already at 99c; a model of the afternoon rise lost 43% per $1.", "Station readings. Free, but minutes late.", "The official number can differ by a degree.",
    "Hours.", "Small.", "Bots with faster feeds.", "The price moves before the public reading.", "Rejected.", {"netPer$1": -.428}, complexity="Medium")
add("index_ranges", "S&P and Nasdaq ranges against futures", 0, "Futures and their volatility give a fair price for every range.", "Buy the ranges the model calls cheap.", "Study of Nov 13 in this repo: Nasdaq -5.7% per $1 (-34% to +27%), S&P -3.3% (-21% to +14%).", "Futures bars. Have them.", "Jumps near the close.", "Hours.", "Medium.", "High.", "The model is no better than the price.", "Rejected.", {"netPer$1": -.057, "ciLow": -.336, "ciHigh": .269}, complexity="Medium")
add("short_crypto", "15-minute crypto", 0, "Many markets a day, so a small edge would grow fast.", "Copy the faster venue, or the busy hours.", "Study of Nov 17 in this repo: copying another venue -9% per $1 (-14% to -4%); 854 time slices tried, 4 looked good, all 4 failed on new data.", "Public prices. Free.", "All coins move together.", "Minutes.", "Huge.", "The fastest traders there are.", "The fee is up to 1.75c on a 50c bet, 96 times a day.", "Avoid.", {"netPer$1": -.09, "ciLow": -.14, "ciHigh": -.04}, complexity="High")
LV = {0: "speculative", 1: "theoretically valid", 2: "historically supported", 3: "out-of-sample supported", 4: "forward validated", 5: "live validated"}
for x in S: x["levelName"] = LV[x["level"]]
doc = {"at": R["at"], "source": "research/kalshilab (settled Kalshi markets, public data)", "strategies": S}
OVER = json.load(open(os.path.join(H, "overrides.json"), encoding="utf-8"))       # later re-checks win over this file's own numbers (k-cap 12-26)
for x in S: x.update(OVER.get(x["id"], {})); x["levelName"] = LV[x["level"]]
json.dump(doc, open(os.path.join(H, "strategies.json"), "w", encoding="utf-8"), indent=1)
D = os.path.join(ROOT, "tools", "web_public", "kalshilab", "data"); os.makedirs(D, exist_ok=True)
run = {"ladder", "metals_clock", "weather_forecast", "econ_nowcast"}
json.dump({**doc, "strategies": [{**x, "running": x["id"] in run} for x in S], "problems": []}, open(os.path.join(D, "strategies.json"), "w", encoding="utf-8"), separators=(",", ":"))
json.dump({"at": R["at"], "source": "history", "n": sum(b["n"] for b in CAL["bins"]), **CAL, "history": CAL, "note": "Past Kalshi prices 24 h (weather: 28 h) before the end, against what happened. No forecast of ours has settled yet."}, open(os.path.join(D, "calib.json"), "w"), separators=(",", ":"))

L = [f"""# Kalshi Lab: test results ({R['at']})

Written by `research/kalshilab/gen.py` from the result files beside it. Profit is per $1 paid, after the exact fee and the spread. Brackets = 95% range (whole days redrawn 4,000 times).

## In plain words
- **{W['markets'] + B['markets']:,} settled markets** that no earlier study here had seen (closed Nov 11 - Dec 25 2026): {W['markets']:,} temperature, {B['markets']:,} of {len(B['by_category'])} other kinds.
- **{cells} price / time / kind cells were counted. {carried} beat the luck bar on the older part, {len(surv)} survived the newer part.** {('Survivors: ' + '; '.join(surv) + '.') if surv else 'So no price pattern is worth buying.'}
- Every variant counts: {cells} price cells + {nrules} temperature rules + {len(FD['cells'])} checks on older data + {len(C['cells'])} other-metal cells = **{variants} looks**.
- Buying at random costs {pc(ctl['all']['roi'])} (temperature) and {pc(allT['roi']) if allT['n'] else 'n/a'} (the rest, 24 h before the end): that is the bill any idea must beat.
- The one rule still ahead on days after it was found is the gold and silver clock, and it is small.

## 1. Gold and silver clock (rule frozen before; three bets a weekday)
| Period | Bets | Won | Price | Per $1 | Worst fall at $2.50 a bet |
|---|---|---|---|---|---|"""]
for k, v in live.items(): L.append(f"| {k} | {v['n']} | {100*v['won']:.0f}% | {100*v['price']:.0f}c | {pc(v['roi'])} ({pc(v['ci95'][0])} to {pc(v['ci95'][1])}) | ${v['maxdd']:.2f} |")
L += ["", "Aug 3 - Nov 18 is where the idea was found, so those rows are not proof. Each leg on Dec 7 - 24 (silver 05:15 and 16:00 were already paper-only):", "", "| Leg | Per $1 |", "|---|---|"]
for k, v in K["legs"].items(): L.append(f"| {k} | {sg(v['forward Dec 7-24 (new, read once)'])} |")
L += ["", "**Does the clock work on other metals?** Same two windows, same sides, never looked at before (6 cells, all shown):", "", "| Market | Per $1 |", "|---|---|"]
for k, v in {**C["cells"], "all six together": C["pool"]}.items(): L.append(f"| {k} | {sg(v)} |")
L += ["", "No. If the reason were a general metals habit it should show here. That lowers our trust in the gold and silver result.", "",
      "## 2. Temperature markets", f"{W['events']:,} city-days, {W['series']} series, hourly quotes. Price 28 h before the close (evening before) and 17 h (morning).", "", "| Rule | All | Nov 11 - Dec 4 | Dec 5 - 25 |", "|---|---|---|---|"]
for k, v in wr.items(): L.append(f"| {k} | {sg(v['all'])} | {pc(v['pick'].get('roi'))} | {pc(v['check'].get('roi'))} |")
L += ["", "Who forecasts better (Brier, lower wins):", "", "| Price time | Market | Forecast | Weight worth giving the forecast |", "|---|---|---|---|"]
for k, v in W["brier"].items(): L.append(f"| {k} (newer part, n {v['check']['n']:,}) | {v['check']['market']} | {v['check']['forecast']} | {v['weight_on_forecast']} |")
L += ["", "**Betting against the forecast.** The rows named 'fade' came from looking at this very data, so they needed a check elsewhere. On Jun 1 - Nov 9 2026 (the earlier study's quotes, buying at the ask):", "", "| Gap | Per $1 |", "|---|---|"]
for k, v in FD["pool"].items(): L.append(f"| {k} | {sg(v)} |")
L += ["", "So it roughly pays its own costs and no more. Resting the order looks 1 to 2 points better, but the range still includes zero. All 15 cells: `research/kalshilab/fade_check.json`."]
sv = W["settlement_vs_nws"]
L += ["", f"**Settlement check.** These markets now settle on The Weather Company. Its number equalled the National Weather Service climate report on {sv['equal']:,} of {sv['compared']:,} city-days. Different: " + ("; ".join(f"{a}: {b:g} paid, report said {c}" for a, b, c in sv["different"]) or "none") + ".",
      "", f"**Sets that must add up.** {ST['hits']} moments (on {ST['events']} city-days) in {ST['event_hours']:,} event-hours cost less than they must pay after fees: middle {100*(ST['median_edge'] or 0):.2f}c, best {100*ST['max_edge']:.1f}c a set. Every leg traded that hour in {ST['hits_every_leg_traded']} of them. One set at every moment = ${ST['sum_edge_one_contract']:.2f} in six weeks.",
      "", f"**Steps (above X must cost at least above Y), other kinds.** {LD['hits']} hits in {LD['pair_hours']:,} pair-hours" + (f", {LD['both_traded']} with both legs trading that hour, middle {100*LD['median_edge']:.2f}c." if LD["hits"] else ".")]
L += ["", "## 3. All other kinds: is the price right?", "Markets: " + ", ".join(f"{k} {v:,}" for k, v in sorted(B["by_category"].items(), key=lambda x: -x[1])) + ".", "", "| 24 h before the end, all kinds | Buy at the ask | Rest at the bid (filled only if traded through) |", "|---|---|---|"]
for b in ("1-5c", "5-10c", "10-25c", "25-50c", "50-75c", "75-90c", "90-95c", "95-99.5c", "all prices"): L.append(f"| {b} | {sg(pool(f'taker | all | 24 h | {b}'))} | {sg(pool(f'maker | all | 24 h | {b}'))} |")
L += ["", "| Kind (all prices) | Buy at the ask, 24 h | Rest at the bid, 24 h | Buy at the ask, 6 h |", "|---|---|---|---|"]
for c in sorted(B["by_category"], key=lambda c: -B["by_category"][c]):
    L.append(f"| {c} | {sg(pool(f'taker | {c} | 24 h | all prices'))} | {sg(pool(f'maker | {c} | 24 h | all prices'))} | {sg(pool(f'taker | {c} | 6 h | all prices'))} |")
L += ["", f"If every order that was only touched had filled, resting 24 h before the end would be {sg(allMt)}. Real fills lie between that and the strict column.", "", "## 4. Every family, every variant", "| Family | Cells defined | With enough bets | Luck bar (t) | Beat it | Positive in both parts | Survived |", "|---|---|---|---|---|---|---|"]
for n, F in (("Temperature", W), ("Other kinds", B)):
    for k, t in (("taker_cells", "buy at the ask"), ("maker_cells", "rest at the bid")):
        x = F[k]; L.append(f"| {n}, {t} | {x['cells_defined']} | {x['cells_counted']} | {x['bar_t']} | {x['carried']} | {x['both_positive']} | {len(x['survive'])} |")
L += ["", "The five best cells of each family on the older part, and what they did next:", "", "| Cell | Nov 11 - Dec 4 | Dec 5 - 25 |", "|---|---|---|"]
for F in (W, B):
    for k in ("taker_cells", "maker_cells"):
        for c in F[k]["cells"][:5]: L.append(f"| {c['cell'].replace(' | ', ', ')} | {sg(c['pick'])} | {sg(c['check'])} |")
lm = next(c for c in R["weather"]["taker_cells"]["cells"] if c["cell"] == "taker | low morning | buy yes | 95-99.5c")
if lm["pick"]["won"] == lm["check"]["won"] == 1.0:
    luck = (1 - lm["pick"]["c_per"] / 100) ** lm["pick"]["n"] * (1 - lm["check"]["c_per"] / 100) ** lm["check"]["n"]; nn = lm["pick"]["n"] + lm["check"]["n"]
    L += ["", f"**The one cell to keep watching: overnight-low ranges already at 95 to 99.5c in the morning.** {nn} of {nn} won, about 2c each. If the price were exactly fair, a clean run that long still happens {100*luck:.0f}% of the time, and we looked at {cells} cells. One loss costs about 50 wins. Not proof; watch-only."]
L += ["", "Every cell is in `research/kalshilab/results.json`.", "", "## 5. What these numbers cannot tell", "- Quotes are the last ones of each hour, not fills. Real orders in thin books do worse.",
      "- Thin or missing kinds: crypto, politics, mentions and science have too few usable bets to judge; elections and companies gave no usable market; two requests failed for good.", "- Six weeks of one winter. The other kinds are a sample of the busiest series, not all of Kalshi.", "- A 95-99c bucket that never lost has a range that is too narrow: it has not met its first loss.",
      "- Decision times use the scheduled end, known in advance. Markets already closed by then are left out, as they would be live.", "- The gold and silver prices come from public trades 20 seconds after the open; nobody has sent such an order from this system.", ""]
os.makedirs(os.path.join(ROOT, "docs", "kalshilab"), exist_ok=True)
open(os.path.join(ROOT, "docs", "kalshilab", "BACKTEST_RESULTS.md"), "w", encoding="utf-8").write("\n".join(L))
L = ["# Kalshi Lab: strategies, ranked", "", "Written by `research/kalshilab/gen.py`. Rank = where the next hour of work pays most, not how much money it makes. Evidence levels are the brief's (0 to 5).", "",
     "| # | Strategy | Level | Verdict |", "|---|---|---|---|"] + [f"| {x['rank']} | {x['name']} | {x['level']} {x['levelName']} | {x['verdict']} |" for x in S]
L += ["", "## The three we go on with", "1. **Gold and silver clock, first.** The only rule still ahead on days after it was found, back in 15 minutes, and quick to disprove: about 14 bets a week.",
      "2. **Sets that must add up.** Arithmetic, no forecast. Tiny so far, but the scanner can look at every event for free and will catch a bad day in the books.",
      "3. **The answer is already half public.** The one idea with a clear reason (small, slow markets) and a positive newer half. It needs one collector a series.",
      "", "Weather was the obvious first choice and got the most data. It lost, twice, so it is not in the three.", ""]
for x in S:
    L += [f"## {x['rank']}. {x['name']} (`{x['id']}`), level {x['level']}", f"- **Idea:** {x['hypothesis']}", f"- **What to do:** {x['edge']}", f"- **Evidence:** {x['evidence']}", f"- **Data:** {x['data']}",
          f"- **Risk:** {x['risk']} **Capital:** {x['capital']} **Scale:** {x['scale']}", f"- **Competition:** {x['competition']} **Difficulty:** {x['complexity'].lower()} to build, {x['validation'].lower()} to prove. **Automation:** {x['automation'].lower()}.",
          f"- **Fails when:** {x['fails']}", f"- **Verdict:** {x['verdict']}", ""]
open(os.path.join(ROOT, "docs", "kalshilab", "STRATEGIES.md"), "w", encoding="utf-8").write("\n".join(L))
A = [("Where is the most promising potential edge?", f"The gold and silver clock: three 15-minute bets a weekday. Nothing else we tested is ahead."),
     ("What evidence supports it?", f"{AFT['n']} settled windows after it was found: {100*AFT['won']:.0f}% won at {100*AFT['price']:.0f}c, {pc(AFT['roi'], 0)} per $1 after fees (range {pc(AFT['ci95'][0], 0)} to {pc(AFT['ci95'][1], 0)})."),
     ("What evidence is missing?", f"Our own recorded fills, and a reason. The newest 14 trading days alone still include zero ({pc(FWD['ci95'][0], 0)} to {pc(FWD['ci95'][1], 0)}), and the same clock did nothing on platinum, palladium and copper ({pc(C['pool']['roi'])})."),
     ("What is the largest threat to profitability?", f"Costs. Buying at the ask without an edge loses {abs(100*ctl['all']['roi']):.1f}% in temperature markets, and prices already know the public forecasts. For the clock: others copying it."),
     ("What can we automate immediately?", "Scanning, pricing with exact fees, paper bets, settling and the record. The clock needs a run at 05:12 and 16:42 ET. Live orders stay off."),
     ("What should we avoid completely?", "Cheap longshots, betting the public weather forecast, 15-minute crypto, and buying 90 to 99c favourites because they usually win."),
     ("What is the most efficient next step?", "Record every clock window on paper. If it truly wins 65%, about 155 bets (11 weeks) prove it."),
     ("What would make this system scalable?", "Several proven edges that do not depend on each other. Today there is none proven; the clock alone takes only tens of dollars a bet."),
     ("Does adding more capital currently provide a meaningful advantage?", "No. The limit is proof and thin books, not money."),
     ("What would you do differently if you were independently responsible?", f"Record order books from day one, test ideas only on markets that settle later, and drop weather now. {variants} variants were counted tonight, {len(surv)} of the {cells} price patterns survived.")]
L = [f"# Kalshi Lab: executive summary ({R['at'][:10]})", "", f"**Bottom line: no proven edge yet, one good lead.** Tested on {W['markets'] + B['markets']:,} settled markets nobody here had looked at, fees in, paper only.", ""]
for n, (q, a) in enumerate(A, 1): L.append(f"{n}. **{q}** {a}")
L += ["", "## Tonight's surprises", f"- The forecast strategy did not just fail, it lost {abs(100*f5['all']['roi']):.0f}% per $1: when the public forecast and the price disagree, the price is usually right.",
      f"- Temperature markets now settle on The Weather Company. It matched the National Weather Service report on {sv['equal']:,} of {sv['compared']:,} city-days; the miss was Houston, Dec 4 (86 paid, 88 reported).",
      "- Small bets got cheaper: a direct member's fee is rounded to a hundredth of a cent, no longer up to a whole cent.",
      "- A first run showed 94 \"free money\" moments in NFL spreads. They were our mistake (one leg's quote was hours older). With both legs read in the same hour: none.", "",
      "Details: BACKTEST_RESULTS.md, STRATEGIES.md, RESEARCH.md, VALIDATION_PLAN.md.", ""]
open(os.path.join(ROOT, "docs", "kalshilab", "EXECUTIVE_SUMMARY.md"), "w", encoding="utf-8").write("\n".join(L))
print(len(S), "strategies;", cells, "cells", carried, "carried", surv)
