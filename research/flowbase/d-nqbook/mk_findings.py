"""Writes findings.jsonl. Numbers come from the three stats files; run after run.sh."""
import json
P = "research/flowbase/d-nqbook/RESULT.md"; one = "one day 2026-08-24"
rows = [
("book", "The best NQ price shows only about 2 contracts; the spread is 2-3 ticks 97% of the US day", "C", "kept", 23400, "spread 0.57-0.76 pts by hour, 1.9-2.7 contracts at the best price", "Plan costs with a 2-3 tick spread, not 1 tick", "$1.1-1.5 per micro round trip is spread alone"),
("book", "The book is thinnest in the first minute after 9:30 and thickest in the last minute before 16:00", "C", "kept", 390, "23 vs 100 contracts within 2.5 pts; spread 0.95 vs 0.46 pts", "Market orders at 9:30 cost about twice as much as late in the day", "about $1 more per micro round trip in the first minute"),
("book", "Busy minutes have a thinner book and a wider spread, not a thicker one", "C", "kept", 390, "r -0.56 log volume vs depth, +0.65 vs spread", "Expect worse fills exactly when volume jumps", None),
("book", "Half of all NQ orders live under 0.04 seconds and 94% never trade", "C", "kept", 5248351, "median life 0.0405 s, 6.4% get any fill", "A person or a 1-second bot cannot react to single orders in the book", None),
("book", "Near the best price 13 contracts are cancelled for each one that trades", "C", "kept", 381983, "13.3 cancelled per 1 traded", "Pulled orders are normal noise, not a warning", None),
("book", "When the best price gives way, usually nothing traded there: it was pulled", "C", "kept", 2187806, "82% of levels that broke had no trade; median life 3 ms", "Do not read a price on the DOM as a wall", None),
("book", "Exchange icebergs are a small part of NQ: most show 1 contract and fill about 5", "C", "kept", 769, "2.3% of US-day volume; 1 in 10 fills 24+; largest 361", "Iceberg hunting is a rare event tool, not a base signal", None),
("book", "Best-price imbalance predicts the next tick, but 80% of its one-second value is gone after 100 ms", "C", "kept", 233000, "+0.054 pts at 1 s vs about 1.6 pts cost", "Only usable to choose limit or market, never as a reason to trade", "$0.11 per micro against $3.20 cost"),
("book", "On one day, best-price imbalance entered 1 second later (our speed) did not pay", "D", "rejected", 4509, "-0.07 pts at 5 s, -1.64 after costs", "Do not build it", "-$3.3 per micro trade on that day"),
("book", "On one day, ten-level depth imbalance did not pay its cost within a minute", "D", "rejected", 2383, "+0.94 pts at 60 s, -0.64 after costs", "Do not build a DOM imbalance scalper", "-$1.3 per micro trade on that day"),
("book", "Ten-level depth imbalance looked good at 5 minutes but failed correction and did not repeat overnight", "C", "waiting", 2362, "+3.7 pts (raw p 0.01, corrected 0.24); overnight -0.6 +/-0.8", "Only a lead; needs many more book days", None),
("book", "On one day, orders pulled from one side did not tell where price went in the next 5 minutes", "D", "rejected", 2440, "+0.4 pts at 60 s (p 0.77), -1.4 at 300 s (p 0.66)", "Ignore pulling as a signal", None),
("book", "On one day, a 20+ contract order appearing within 2.5 points gave no direction afterwards", "D", "rejected", 149, "p 0.48 at 60 s, 0.74 at 300 s", "Do not lean on or fade big shown orders", None),
("book", "Prices ending in 00 and 50 hold over 3 times the normal resting size", "C", "kept", 23400, "x3.6 at 00, x3.3 at 50, x2.4 at other 10s", "A target just before a round number fills ahead of the crowd (idea, not tested)", None),
("tape", "Three of four NQ trade orders are a single contract", "C", "kept", 247523, "76% of orders, 49% of volume; 10+ lots: 0.8% of orders, 9% of volume", "Trade count and volume tell nearly the same story", None),
("tape", "100 net contracts go with about 5 points of price move, from 1 second to 5 minutes", "C", "kept", 23400, "4.5 to 5.2 pts per 100 net contracts", "Our size moves nothing; use it to judge if a move is big for its flow", None),
("tape", "Trades explain a fifth of a one-second move; changes in resting orders explain four fifths", "C", "kept", 23400, "r2 0.20 vs 0.79 at 1 s; 0.28 vs 0.11 at 5 min", "Delta alone misses most of why price moves", None),
("tape", "On one day, following the last 1, 10 or 60 seconds of buying did not pay over the next minute", "D", "rejected", 2714, "-0.2, -0.9 and -2.1 pts at 60 s before costs", "No delta-chasing entries", "-$3.6 to -$7.3 per micro trade on that day"),
("tape", "On one day, following 10+ contract orders did not pay", "D", "rejected", 2747, "-1.0 pts at 60 s, +0.8 at 300 s, both negative after costs", "Ignore big-trade alerts as entries", "-$5.2 per micro trade at 60 s on that day"),
("tape", "On one day, order flow imbalance explained the move it was in, not enough of the next one to pay", "D", "rejected", 2445, "+1.3 pts at 60 s, -0.3 after costs (p 0.23)", "Same answer as on 5-minute bars", None),
("tape", "Iceberg refills point the right way for a minute but only break even", "C", "waiting", 3068, "+1.5 pts at 60 s (raw p 0.07), -0.1 after costs", "Not worth building on one day", None),
("levels", "Heavy trading into one price usually ends with that price breaking", "C", "kept", 250, "70% of 20+ and 82% of 50+ contract levels broke", "Do not fade a level because a lot traded there", None),
("levels", "On one day, fading level absorption failed: the level sent price back less than half the time", "D", "rejected", 162, "46% at 20 contracts (n 162), 28% at 50 (n 25), coin = 50%", "Single-price absorption is not an entry", None),
("levels", "Absorption supply is mostly size already shown, not hidden orders", "C", "kept", 250, "82% shown, 16% iceberg refills, 1% new orders", "The romantic hidden seller is the exception", None),
("levels", "Heavy one-minute buying with no price progress is too rare on one day to judge", "C", "waiting", 18, "+5.4 pts fading at 60 s, p 0.61", "Leave to the PC's tick year (S02)", None),
("levels", "Triggered stops can be recognised in order-level data: an old order id that was never in the book", "C", "kept", 8357, "56% fire at a fresh 1-minute extreme vs 8.5% of other orders", "New tool to measure stop runs with any order-level file", None),
("levels", "Stops are 4% of NQ volume but 28% of what trades beyond a 15-minute high or low", "C", "kept", 15538, "4.1% vs 27.9%", "A sweep really is partly forced orders; this is the mechanism LIT needs", None),
("levels", "Half of NQ stops were placed less than 40 seconds before they fired", "C", "kept", 8357, "median age 39 s, 75% under 141 s", "Most stops are fast trailing orders, not old stops at yesterday's low", None),
("levels", "Stops beyond a 15-minute extreme fire mostly within a few points of it", "C", "kept", None, "median 1.25 pts, 75% within 2.5, 90% within 6.75", "Hint for how far a sweep must run to use the stops up; test on years first", None),
("levels", "On one day, a burst of 10+ stop contracts did not predict a bounce or a run", "D", "rejected", 151, "-0.8 pts at 60 s (p 0.45), -1.4 at 300 s (p 0.51)", "Stop bursts alone are no entry", None),
("levels", "Nothing in the book in the last minute warned of a 20-point move", "C", "kept", 28, "typical depth and spread within about 5% of the 5 minutes before", "Do not expect a warning from the DOM", None),
("levels", "On one day, at 8 points into a move no book or flow fact told which ones reached 20", "D", "rejected", 540, "67% reached 20 vs 69% for a coin; best of 8 facts scores 0.557", "No fast-move filter from the book", None),
("levels", "After 20 points in a minute price came back on this day instead of going on", "C", "waiting", 30, "-3.7 pts at 1 min, -11.5 at 5 min (raw p 0.09, 0.22)", "Do not chase; test the fade on years of 1-minute bars", "chasing lost about $26 per micro trade on that day"),
("fills", "Small stop orders filled within 1 tick of the last trade 95% of the time", "C", "kept", 5974, "1-lot mean 0.13 pts, worst 1.0; 20+ lots mean 1.28, worst 8 (floor, trigger price unseen)", "1 tick stop slippage is a fair assumption for small size in calm to normal minutes", "$0.26 per micro on average"),
("fills", "Taking 10 NQ at once costs 0.5 to 1.3 points from the middle depending on the hour", "C", "kept", 82799, "0.53 pts late day, 0.82 at the open, 1.26 overnight", "Trade size matters at night and at 9:30, not at 15:00", None),
("risk", "To see a break-even effect (1.6 pts) 60-second signals need 1-6 days, 5-minute ones 1-30", "C", "kept", 48, "80% power, if other days are like this one", "One more week of book data would settle the fast ideas", "free week needs an email code (owner); do not buy"),
("data", "The free NQ order-level day is complete and correct", "B", "kept", 323103, "99.96% of trades at the rebuilt best price; 276 of 276 own bars same high and low; buy/sell side equal", "Safe to use for d-fills and any later book study", None),
]
with open("findings.jsonl", "w") as f:
    for i, (r, c, g, s, n, e, w, m) in enumerate(rows, 1):
        c += "" if "one day" in c.lower() or "that day" in c or r == "data" else " (one day)"
        assert len(c) < 180, c
        src = "https://huggingface.co/datasets/ticksstart/cme-nq-futures-order-book-mbo-1-day" if r == "data" else P
        f.write(json.dumps(dict(id=f"d-nqbook-{i:02d}", region=r, claim=c, grade=g, status=s, market="NQ", n=n, effect=e + ("" if one in e else f" ({one})"), so_what=w, money=m, source=src, asof="2026-12-25")) + "\n")
print(len(rows), "findings")
