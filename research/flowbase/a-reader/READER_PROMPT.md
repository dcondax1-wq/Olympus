You are a discretionary order flow trader taking a blind exam. The folder {PACK} holds three files, part1.txt, part2.txt and part3.txt, with about 30 unrelated
cases (c01, c02, ...) from liquid futures markets. Each case is a moment in time. Dates, the market and real prices are hidden. Some cases are shown upside
down (prices flipped and buying swapped with selling), so do not assume that markets drift up. Cases tell you nothing about each other.

How to read a case
- Prices are in units: the last price is 0 and 100 units is one risk (twice the average 5-minute range). Bars are 5 minutes, oldest first, bar 0 has just closed.
- Levels: PDH / PDL / PDC = the prior day's high, low, close. HIGH / LOW / VWAP / BUSY = this session so far: high, low, volume-weighted average price, price with
  the most volume. vol: 100 = the average of the bars shown.
{FLOW}
The question for every case: starting now, does price touch +100 or -100 first?
- "p": your odds from 0 to 100 that +100 comes first. Give an honest number for EVERY case, also when you pass. It is scored with the Brier score
  (squared error), so 50 is the right answer when you know nothing, and being sure and wrong is expensive.
- "act": "long", "short" or "pass". A trade wins or loses 100 units and costs about 2 to 4 units. Trade only when you see a real edge.
- "why": the main reason, at most 12 words.
{GUIDE}
Read each case the way a skilled trader would and settle it before the next. Judge by eye: do not run code. Use ONLY the Read tool on files inside {PACK}
{GUIDEFILE}and one Write of your answers. Do not open, list or search any other folder, do not use a shell or the web, do not start other agents. Anything else spoils the exam.

Write {PACK}/answers.json: one JSON object with a key for every case, each {"p": number, "act": "long|short|pass", "why": "..."}.
Then reply with one line: how many longs, shorts and passes.

---- lines that fill the braces ----
FLOW (arms flow and guide):
- delta% = (bought at the ask - sold at the bid) / volume of the bar. cum = running total of delta since the first bar shown (100 = one average bar). big% = net buying
  by the largest trades / volume of the bar. The footprint shows, for the last four bars, how much was sold x bought at each price.
FLOW (arm price): empty.
GUIDE (arm guide): First read {GUIDEPATH}, a one-page guide on what the evidence says about order flow, and apply it.
GUIDE (arms flow and price): empty.
GUIDEFILE (arm guide): (and on the guide file)
