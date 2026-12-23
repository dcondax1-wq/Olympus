"""Writes rulebooks/<family>.md + rulebooks.json from ONE table (so the two never drift). Lane d-native, night 12-23. Research only.

    python -X utf8 research/discretion/d-native/rulebooks/make_rulebooks.py

Tags in every rule: [M] = measured in a published test (who / what data), [P] = the practitioner's published rule (book / course),
[O] = opinion or our reading where the source leaves a number open (the operationalization is written next to it).
Citation confidence: "book" = we know the rule from the book itself; "secondary" = known from summaries / replications, verify
against the original before money. Nothing here is a recommendation; it is what the sources say, written down BEFORE any test.
"""
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))

FAMILIES = [
    {
        "id": "orb", "name": "Opening-range breakout (ORB)",
        "practitioners": [
            {"who": "Carlo Zarattini & Andrew Aziz", "src": "'Can Day Trading Really Be Profitable? Evidence of Sustainable Long-term "
             "Profits from Opening Range Breakout (ORB) Day Trading Strategy vs. Benchmark in the US Stock Market', SSRN 4416622 (2023)",
             "confidence": "secondary (paper table quoted in several replications)",
             "entry": "[P/M] Direction of the FIRST 5-minute candle: green -> long, red -> short, doji (open = close) -> no trade. "
                      "Market entry at the open of the second 5-minute candle.",
             "stop": "[P/M] At the first candle's low (long) / high (short). That distance = 1R.",
             "exit": "[P/M] Target 10R or the close, whichever first. No partials, no trailing.",
             "sizing": "[P/M] Risk 1% of the account per trade, leverage capped at 4x (the cap binds on tight stops: it limits contracts "
                       "when the first candle is small).",
             "switch_off": "[P] None in the base rule (stocks-in-play version filters by relative volume; not applicable to one future).",
             "freq_hold": "[M] ~1 trade a day, held minutes to the full day (10R is rarely hit, so most winners exit at the close).",
             "measured": "[M] QQQ 2016-2023, reported 33% CAGR vs 15% buy-and-hold, zero slippage assumed. Replications: QuantInsti "
                         "(10R almost never reached; loses without one big day), an MQL5 blog replication on five index futures: "
                         "'gross reproduced, net zero' after costs."},
            {"who": "Toby Crabel", "src": "'Day Trading with Short Term Price Patterns and Opening Range Breakout' (Traders Press, 1990)",
             "confidence": "book (the stretch definition); stop placement = common reading",
             "entry": "[P] Buy stop a fixed 'stretch' above the open and sell stop the same distance below; stretch = 10-day average "
                      "of the smaller of (high - open, open - low). First side filled is the trade.",
             "stop": "[O] Crabel discusses several; the common reading is the opposite breakout level (open -/+ stretch).",
             "exit": "[P] Close of the day (MOC). Crabel's 'early entry' principle: the best trades go immediately; late fills are weaker.",
             "sizing": "[O] Not specified as a formula; fixed fractional on the stop distance is the standard reading.",
             "switch_off": "[P] Crabel conditions ORB on prior-day patterns (NR4/NR7, inside days) for bigger expected ranges.",
             "freq_hold": "[P] up to 1 a day, held to the close.",
             "measured": "[M] Crabel's own tables (1980s S&P / bonds). Holmberg, Lonnbark & Lundstrom (Finance Research Letters 2013) "
                         "found ORB profitable on crude oil futures 1983-2011."},
        ],
        "testable": True,
    },
    {
        "id": "ib_break", "name": "Initial-balance break (IB extension), incl. IBX = IB break in the gap's direction",
        "practitioners": [
            {"who": "J. Peter Steidlmayer / James Dalton", "src": "Dalton, Jones & Dalton 'Mind Over Markets' (1990, rev. 2013); "
             "Dalton 'Markets in Profile' (2007)", "confidence": "book (concepts); numbers are [O]",
             "entry": "[P] Range extension beyond the first hour (IB) = the other-timeframe trader is active in that direction; trade "
                      "with it. Strongest when it agrees with the open's direction (open outside prior value / gap).",
             "stop": "[P] A return inside the IB means the extension failed (Dalton: 'the market should not return to the area it "
                     "just left'). [O] Operationalized: exit when a 30-minute period CLOSES back inside the IB; hard stop at the IB midpoint.",
             "exit": "[P] Day type decides: a trend day closes near its extreme (hold to the close); a normal-variation day extends "
                     "about one IB width. No fixed R target.",
             "sizing": "[O] Not specified; fixed fractional on the structural stop.",
             "switch_off": "[P] Balance / inside-value opens (no initiative), news-driven opens.",
             "freq_hold": "[P] 0-1 a day, hours (into the close on trend days).",
             "measured": "[M] Nothing published by the authors; our own d-playbook / s-ibext measured IB_EXT with the gap filter "
                         "(PF 1.37 / 1.61) under the template."},
        ],
        "testable": True,
    },
    {
        "id": "opening_drive", "name": "Opening drive / open momentum",
        "practitioners": [
            {"who": "James Dalton", "src": "'Mind Over Markets' ch. 'Open types': Open-Drive", "confidence": "book (concept); numbers [O]",
             "entry": "[P] The market opens and drives aggressively in one direction and never trades back to the open: go with it "
                      "early. Highest-confidence of the four open types.",
             "stop": "[P] The open is the day's extreme; back through the open = wrong. [O] stop 1 tick beyond the drive's opposite extreme.",
             "exit": "[P] Most open-drives become trend days: hold, do not take quick profits. [O] Trailing reading: the market "
                     "should not return into the prior 30-minute period's range (TPO / single-print logic).",
             "sizing": "[O] fixed fractional on the stop.", "switch_off": "[P] Opens inside prior value / balance.",
             "freq_hold": "[P] rare (a few a month), held to the close.", "measured": "[M] None by Dalton."},
            {"who": "Lei Gao, Yufeng Han, Sophia Li, Guofu Zhou", "src": "'Market intraday momentum', Journal of Financial Economics "
             "129(2) 394-414 (2018)", "confidence": "paper (abstract + summaries)",
             "entry": "[M] Sign of the return from the prior day's close to the end of the first half-hour (10:00 ET) -> take that "
                      "side for the LAST half-hour (15:30-16:00).", "stop": "[M] none (pure time trade).",
             "exit": "[M] at the close.", "sizing": "[M] fixed exposure; predictability is larger on high-volatility and high-volume days.",
             "switch_off": "[M] weaker in low-volatility regimes.", "freq_hold": "[M] 1 a day, 30 minutes.",
             "measured": "[M] SPY 1993-2013, predictive R^2 1.6% (2.6% with the 12th half-hour). Baltussen, Da, Lammers & Martens "
                         "(JFE 2021) find the same across 60+ futures."},
        ],
        "testable": True,
    },
    {
        "id": "trend_pullback", "name": "Trend-day pullback to the 20 EMA",
        "practitioners": [
            {"who": "Al Brooks", "src": "'Trading Price Action Trends' (Wiley 2012); 'Reading Price Charts Bar by Bar' (2009)",
             "confidence": "book (entry/stop mechanics); partial size = his usual 'scalp part, swing part'",
             "entry": "[P] First pullback to the 20-bar EMA in a strong trend: buy-STOP 1 tick above the signal bar's high (short: "
                      "sell-stop below its low). If the next bar does not trigger, the setup is cancelled.",
             "stop": "[P] 1 tick beyond the signal bar (initial); after a scalp is taken, stop to breakeven.",
             "exit": "[P] Scalp part at about the actual risk (1R), swing the rest; on a trend day hold the swing to the close.",
             "sizing": "[P] Brooks: 'trade small enough to hold through the stop'; [O] fixed fractional on the actual stop.",
             "switch_off": "[P] trading ranges / tight channels: no EMA pullback trades when the market is two-sided.",
             "freq_hold": "[P] 1-3 a day on trend days, held hours.", "measured": "[M] None published by Brooks."},
            {"who": "Linda Bradford Raschke (Holy Grail)", "src": "Connors & Raschke 'Street Smarts' (1995)", "confidence": "book",
             "entry": "[P] ADX(14) > 30 and rising; price retraces to the 20 EMA; buy-stop above the high of the bar that touched it.",
             "stop": "[P] at the new swing low (the pullback low).", "exit": "[P] at the recent swing high, then trail.",
             "sizing": "[O] fixed fractional.", "switch_off": "[P] ADX < 30 (no trend).", "freq_hold": "[P] rare on daily bars; any timeframe.",
             "measured": "[M] none published; our s-raschke 60m version: 16 trades in 5 years (FAIL)."},
        ],
        "testable": True,
    },
    {
        "id": "value_reversion", "name": "Mean reversion to value (Market Profile value area, VWAP)",
        "practitioners": [
            {"who": "James Dalton (80% rule)", "src": "'Mind Over Markets'; CBOT Market Profile manuals", "confidence": "book; '80%' is a claim",
             "entry": "[P] Market opens outside the prior day's value area and then trades back inside it for two consecutive 30-minute "
                      "periods -> high odds it traverses value to the other side. [O] 'inside' = 30-min CLOSE inside; entry at the next 5m open.",
             "stop": "[O] beyond the extreme of the two re-entry periods (outside value).", "exit": "[P] the opposite edge of value.",
             "sizing": "[O] fixed fractional.", "switch_off": "[P] trend / initiative days (price accepted outside value).",
             "freq_hold": "[P] a few a month, hours.",
             "measured": "[M] The 80% figure is a practitioner claim; independent counts usually find 50-65% completion (opinion-grade)."},
            {"who": "VWAP standard-deviation band fade", "src": "practitioner convention (platform docs: Sierra Chart / TradingView "
             "'VWAP bands'; institutional VWAP-reversion desks). No single book author.", "confidence": "opinion",
             "entry": "[O] a 5m close beyond VWAP +-2 sigma (volume-weighted) after 10:00 -> fade at the next open.",
             "stop": "[O] the 3-sigma band.", "exit": "[O] VWAP; else the close.", "sizing": "[O] fixed fractional.",
             "switch_off": "[O] trend days (bands walk).", "freq_hold": "[O] ~1 a day, an hour or two.", "measured": "[M] none credible."},
        ],
        "testable": True,
    },
    {
        "id": "gap", "name": "Gap reversal / gap fill",
        "practitioners": [
            {"who": "Larry Williams ('Oops!')", "src": "'Long-Term Secrets to Short-Term Trading' (Wiley 1999)", "confidence": "book",
             "entry": "[P] Today opens BELOW yesterday's low -> buy-stop at yesterday's low (gap reversal); opens above yesterday's "
                      "high -> sell-stop at yesterday's high. Order good for the day.",
             "stop": "[P] Williams uses a money stop or the day's extreme; [O] 1 tick beyond today's extreme before the fill.",
             "exit": "[P] Williams' standard bail-out: the first profitable opening (holds overnight, a few days at most).",
             "sizing": "[P] Williams sizes by account $ per contract vs largest loss; [O] fixed fractional here.",
             "switch_off": "[P] works best when the gap is against the trend of the last days (his filters vary by market).",
             "freq_hold": "[P] a few a month, 1-3 days.", "measured": "[M] Williams' own tables (S&P 1982-98); nothing independent."},
            {"who": "John Carter (gap fill) - secondhand", "src": "'Mastering the Trade' (McGraw-Hill 2005/2012), gap chapter; rules here "
             "from forum / Simpler Trading summaries, NOT verified in the book", "confidence": "secondary",
             "entry": "[P?] Fade the opening gap at the open when the gap is small (> 4 ticks and < 0.75% of price).",
             "stop": "[P?] the size of the gap against you (1:1).", "exit": "[P?] gap filled (prior day's close); else the close.",
             "sizing": "[O] fixed fractional.", "switch_off": "[P?] big gaps (> 0.75%) and news gaps.", "freq_hold": "[P?] most days, minutes-hours.",
             "measured": "[M] Gap-fill rates for small index gaps are well documented as high (~60-70%) but the 1:1 payoff is the question."},
        ],
        "testable": True,
    },
    {
        "id": "sweep_reversal", "name": "Liquidity sweep reversal (LIT / ICT style)",
        "practitioners": [
            {"who": "Michael J. Huddleston (ICT)", "src": "ICT public mentorship videos 2016-2022 (no book); 'turtle soup' named after "
             "Raschke's pattern", "confidence": "opinion (course material, changes over time)",
             "entry": "[P] Sweep of an obvious pool (prior-day / overnight high-low) inside a kill zone (NY AM 08:30-11:00), then a "
                      "'market structure shift': a displacement candle that breaks the last swing and leaves a fair-value gap (FVG); "
                      "enter with a LIMIT order in the FVG.",
             "stop": "[P] beyond the sweep extreme.", "exit": "[P] the opposite draw on liquidity (e.g. the other side of the prior day "
             "/ overnight range); partials at the first opposing level, stop to breakeven.",
             "sizing": "[P] ICT: risk a fixed small % (0.5-1%); [O] fixed fractional here.",
             "switch_off": "[P] no trades outside kill zones, on high-impact news before release, or without a clear draw on liquidity.",
             "freq_hold": "[P] 1-3 a week, minutes to hours.",
             "measured": "[M] none independent; our m-study: the sweep alone is a coin flip (n 1,674); d-playbook SWEEP PF 0.73 in 2021-25."},
        ],
        "testable": True,
    },
    {
        "id": "raschke", "name": "Raschke patterns (80-20, Turtle Soup, Holy Grail)",
        "practitioners": [
            {"who": "Linda Bradford Raschke & Laurence Connors", "src": "'Street Smarts: High Probability Short-Term Trading "
             "Strategies' (M. Gordon Publishing, 1995)", "confidence": "book",
             "entry": "[P] 80-20: yesterday opened in the top 20% of its range and closed in the bottom 20% (mirror for shorts); today "
                      "trades 5-15 ticks below yesterday's low, then buy-stop at yesterday's low. Turtle Soup: new 20-day low, prior "
                      "20-day low >= 4 days earlier, buy-stop back at the old low.",
             "stop": "[P] just below today's low (the false-break extreme).",
             "exit": "[P] 'use a trailing stop to protect profits'; 80-20 is usually a day trade; Turtle Soup held 1-3 days. "
                     "[O] trailing = stop to breakeven at +1R, then out at the close.",
             "sizing": "[O] fixed fractional.", "switch_off": "[P] none formal.", "freq_hold": "[P] a few a month.",
             "measured": "[M] Raschke cites ~80% of 80-20 days closing in the lower/upper part (opinion-grade); our s-raschke: Turtle "
                         "Soup / Holy Grail fail."},
        ],
        "testable": True,
    },
    {
        "id": "overnight", "name": "Overnight (Globex) range plays",
        "practitioners": [
            {"who": "James Dalton (overnight inventory)", "src": "'Markets in Profile' (2007), overnight inventory / 'inventory "
             "correction'", "confidence": "book (concept); numbers [O]",
             "entry": "[P] When the overnight session leaves traders net long (open near the overnight high, above the prior close), "
                      "the first RTH move is often an inventory correction down (mirror for net short). [O] net long = open in the "
                      "top 20% of the overnight range and above the prior close; short at the open.",
             "stop": "[O] beyond the overnight extreme by half the distance to the overnight midpoint.",
             "exit": "[P] correction toward the overnight midpoint / prior close; it happens early. [O] target the overnight midpoint, "
                     "time stop 10:30.", "sizing": "[O] fixed fractional.", "switch_off": "[P] news / gap-and-go days with real initiative.",
             "freq_hold": "[O] a couple a week, under an hour.", "measured": "[M] none published."},
            {"who": "Dalton (failed auction / excess at the overnight extreme)", "src": "'Mind Over Markets' (excess, failed auctions)",
             "confidence": "book (concept)",
             "entry": "[P] Price auctions beyond a reference (overnight high/low), finds no follow-through and returns inside -> "
                      "trade back the other way.", "stop": "[P] beyond the excess extreme.",
             "exit": "[P] the auction should travel to the other side of the range. [O] target = the opposite overnight extreme, else the close.",
             "sizing": "[O] fixed fractional.", "switch_off": "[P] trend days.", "freq_hold": "[O] ~2 a week.",
             "measured": "[M] none; d-playbook FAILED_AUCTION PF 0.90 / 1.01 under the template."},
        ],
        "testable": True,
    },
    {
        "id": "orderflow_absorption", "name": "Order-flow absorption",
        "practitioners": [
            {"who": "footprint / DOM traders (e.g. Peter Davies / Jigsaw Trading; Axia Futures course material)",
             "src": "Jigsaw 'Order flow' course; Axia Futures public videos; no peer-reviewed rules", "confidence": "opinion",
             "entry": "[P] Large passive volume trades at a level (bid absorbs heavy selling) while price stops moving; enter on the "
                      "first uptick / when the aggressor side gives up, usually with a limit at the absorption price.",
             "stop": "[P] a few ticks beyond the absorption level (very tight).", "exit": "[P] quick scalps (1-3R) or the next "
             "liquidity level; manual trade management.", "sizing": "[P] fixed small risk; size by stop.",
             "switch_off": "[P] fast news markets.", "freq_hold": "[P] many a day, seconds to minutes.",
             "measured": "[M] none independent."},
        ],
        "testable": False,
        "why_not": "needs tick / per-minute bid-ask volume for 2021-25. Not in this container; the private data repo "
                   "dcondax1-wq/olympus-data was not reachable from this session (add_repo: no access). Foundry row 8 (s-orderflow) "
                   "waits for the PC's order-flow upload.",
    },
]


def md(f):
    L = [f"# {f['name']}", "", "Lane d-native (night 12-23). Tags: [M] measured in a published test, [P] the practitioner's own "
         "published rule, [O] opinion / our reading where the source leaves a number open. Written BEFORE any test.", ""]
    if not f["testable"]:
        L += [f"**Not tested here:** {f['why_not']}", ""]
    for p in f["practitioners"]:
        L += [f"## {p['who']}", "", f"Source: {p['src']} (citation confidence: {p['confidence']}).", "",
              "| what | rule |", "|---|---|"]
        for k, lab in (("entry", "entry type"), ("stop", "stop placement"), ("exit", "exits"), ("sizing", "position sizing"),
                       ("switch_off", "when they switch it off"), ("freq_hold", "trades / week, hold time"),
                       ("measured", "measured vs opinion")):
            L.append(f"| {lab} | {p[k].replace('|', '/')} |")
        L.append("")
    return "\n".join(L)


def main():
    for f in FAMILIES:
        open(os.path.join(HERE, f"{f['id']}.md"), "w", encoding="utf-8").write(md(f))
    json.dump({"lane": "d-native", "written": "2026-12-23", "tags": {"M": "measured", "P": "practitioner rule", "O": "opinion / reading"},
               "families": FAMILIES}, open(os.path.join(HERE, "rulebooks.json"), "w"), indent=1)
    print(len(FAMILIES), "families written")


if __name__ == "__main__":
    main()
