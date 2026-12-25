# a-reader: can Claude read order flow? Rules fixed 2026-12-25, before any case was built or read

Research only. Trading is off; no bot, engine, sizing or data file is touched. Checked first: `docs/TESTED_AND_REJECTED.md` and `research/quant/x-blind/`
(240 blind price charts, no edge shown). No blind order flow reading test exists, so this is new.

## Sample: 600 cases
- **300 NQ:** the real NQ sessions 2026-07-23..11-26 (+ 12-11) with aggressor-side footprints. `of_bars5m.parquet` and branch `of-days` hold only 53 day files, so the
  110-day store of branch `night-1215-ofdata` is used. A session counts with all 78 regular bars and a full prior day. Moments: 10:00 to 14:30 New York, on the half
  hour, 3 a session (a random 4th to reach 300), at least 60 minutes apart. Several cases share a day, so all errors are clustered by date.
  Added before the build: 2026-09-11 and 09-14 are left out (the recorder changed contract inside 09-11, prices and levels jump about 299 points).
- **300 crypto:** 300 different random dates 2020-01-10..2026-12-10, BTC or ETH perpetual (data.binance.vision aggTrades), one random moment 04:00 to 20:00 UTC each.
  METHOD LAB: no crypto number is ever an NQ result.
- One risk = 2 x the mean true range of the last 12 five-minute bars. Entry = the next bar's open. Question: +1 or -1 risk first? Both in one bar: 1-minute path; still
  both: the moment is not used. Neither by 16:00 New York / 24:00 UTC: the side of the last price, money marked to market.
- Shown: 24 bars (open, high, low, close, relative volume, delta %, running delta, net big trades %), a footprint of the last 4 bars, 7 levels. Units: last price 0,
  100 = one risk. Hidden: date, time of day, market, real prices and volume. Half of the cases per market are upside down (price flipped, buy and sell swapped).
- 20 packs of 30 (15 NQ + 15 crypto, no date twice), same packs in every arm.
- Seed sha256 `ab0fb4247b84958948b04528361d082b4d43feca9b2fa814629d1e437df00b52`. Answer key sha256 `193ac7489654059035f63d7e5918497d22dfc7f91fd13cc0b40e527fdeb62ac4`
  (built from 86 sessions; 34 of 600 cases touch neither side; moments inside an exchange outage are left out; training rows 1,798).

## Three arms, 20 fresh Claude helpers each, one pack each (READER_PROMPT.md word for word)
1. **flow** (main): everything above. 2. **guide**: the same plus `GUIDE.md` (written before any case). 3. **price**: the same cases without delta, big trades and footprint.
One attempt, no feedback; a pack is rerun only if the reader crashed without answers. The key and raw crypto files are locked away (encrypted) while readers work;
every reader's tool calls are audited, and a reader that opened anything outside its pack (and the guide) is thrown out and reported. All answers are
committed before grading. If time runs out, arms are finished in the order flow, guide, price, and what is missing is said.

## Scoring (`grade.py`, fixed now)
- Brier score of "p". Yardsticks: always 50 (half the cases are flipped, so the base rate is 50 by design; the real rate is reported) and the **simple formula**: logistic
  regression, no intercept, on 7 numbers (delta % of 1, 6, 24 bars; price change over 6 and 24 bars; big trades over 6 bars; distance from VWAP), learned on 200
  OTHER crypto days, never on NQ and never on the exam.
- Also: AUC (does the ranking carry anything), calibration table and slope (below 1 = overconfident), Brier after leave-one-pack-out rescaling, % on the right side.
- 20% most confident = largest distance from 50 inside each market; ties share the last places. The trade goes the way of the odds.
- $: NQ only, 1 MNQ, $2 a point, $1.90 + 1 tick each fill = $2.90. Crypto in R, with 0.05% taker fee a side.
- p values one-sided, cluster by date.

## Six tests (all counted, raw p reported)
H1 flow reader's Brier beats 50/50 (all 600). H2 beats the formula (all 600). H3 the guide makes the Brier better (paired, all 600). H4 seeing flow beats price only (paired, all
600). H5 NQ $ a trade above 0 on the flow reader's 20% most confident. H6 the same for the guide reader.
Everything else is description and rescues nothing.

## "Claude can read order flow" = ALL of these, for the flow reader
1. H1 p < 0.05 and better than 50/50 in both markets; 2. H2 p < 0.05; 3. H5 mean $ above 0 with p < 0.05; 4. normal and upside-down cases both better than 50/50;
5. H4 mean above 0 (the flow columns add something).
Anything else = "not shown". The guide "helps" = H3 p < 0.05 AND the AUC does not fall; a better Brier with the same AUC only means "less overconfident", and is said so.
What this can see: 600 cases find a hit rate of about 55% four times in five; the 60 NQ cases of H5 only a very large edge (about 66% right).
A pass would only earn a forward paper test, never a live change.

## Added after 3 of the 60 readers had answered, before anything was graded (key still locked)
The readers answer 30 cases in about 15 seconds: a glance. So that a "no" is not only a no to glancing, a 4th arm **slow**: the flow cases, no guide, but for every case the
reader first writes the best case for up, the best case for down and which is stronger, then the number (`prompts.py`). 20 fresh readers, run last.
H7 (7th test): slow beats flow on the Brier score (paired, all 600). The verdict rule above stays on the flow reader; if only the slow reader meets it, the result is "only when arguing
both sides, needs a repeat".
