# Market Brain labels as LIT / ATLAS filters: PRE-REGISTRATION (day-wsbrain, 2026-12-07, written before any result)

PAPER ONLY. Today the brief (engine/wsbrain.py) is DISPLAY ONLY: no bot reads it. A label below can become a filter only by
passing this test, then the CLAUDE.md proof + the owner's yes. Nothing else may graduate. Rules, thresholds and code are frozen at
the commit that adds this file (engine/wsbrain.py MOVE / labels(), engine/depthrec.py level_reads() and the thin rule).

## What is NOT tested again (already rejected, docs/TESTED_AND_REJECTED.md)
- The RANGE label (wide / normal / quiet) and every VIX / VIX3M / GEX / COT / news / weekday / range-tercile bucket: rejected as
  LIT / ATLAS filters on 2026-12-02 (intermarket, edge-context, news playbook) and 2026-12-07 (quant hunt). The range label stays a
  display item (it is the one forecast with proof, for SIZE, not for skipping trades).
- Order flow (tape) as a LIT / ATLAS filter: rejected twice (2026-12-02, 2026-12-07).

## The labels pre-registered (only data we never had: other futures intraday, the order book)
Each is known BEFORE the trade (pre-open slot labels: data up to 09:20 ET; book labels: before the entry bar closes).
Hypothesis direction fixed now (LIT and ATLAS make their money on reversals after a sweep + a few 5-8R runners):

| id | label (source) | rule tested | hypothesis |
|---|---|---|---|
| W1 | rates = "bonds bid" or "bonds selling off" (ZN move since the 17:00 settle, +-0.25 %) | skip the session's trades when |ZN move| >= 0.25 % | a rates shock day = one-way day, sweeps keep running |
| W2 | dollar = "dollar up" / "dollar down" (6E +-0.30 %) | skip when |6E move| >= 0.30 % | same, FX shock |
| W3 | risk = "risk-off" (>= 2 of: bonds bid, gold up, dollar up, VIX +5 %, NQ overnight < -0.5 %, VX up 4 %) | skip risk-off days | stress days trend |
| W4 | small caps = "leading" / "lagging" (RTY vs NQ overnight, +-0.8 %) | skip when not "in line" | breadth split = rotation days |
| B1 | book = "thin" (overnight top-5 depth < 0.75 x the 20-day median) | skip thin-book days | thin book = stops run further |
| B2 | the swept level was "pulled" in the 60 s before the touch (engine/depthrec level read; a trade's swept level matches a summarized level within 2 ticks, else "unseen" and not counted) | skip that trade | pulled liquidity = a real breakout, not a stop hunt |

Each rule x {LIT, ATLAS} = 12 tests. Holm over all 12. No other threshold, no other direction, no combination.

## Data and splits
- W1-W4 have HISTORY if the PC exports NinjaTrader's free minute bars (Tools > Historical Data > Download ZN / 6E / CL / GC / RTY /
  YM, 1 Minute, back to 2021; Export tab; `python -m engine.xmkt import-bars <file> --root ZN`). Then: pick NOTHING (rules fixed
  above), measure on 2026 Jan-Jun AND 2026 Jul-Dec AND 2021-25 (the LIT rule: pick half Jan-Jun, check Jul-Dec).
- B1-B2 are FORWARD ONLY (NinjaTrader keeps no depth history): the first recorded trades are all out of sample. Split the forward
  sample in two halves by date.
- Minimum: a test runs only when >= 60 trades of that bot carry the label (W: in each 2026 half; B: in the forward sample), with
  >= 15 trades in the flagged bucket. Below that the result is "too few", not a pass. At LIT's 2-3 trades a week the book labels
  need ~6 months of recording (first look ~June 2027).

## Pass (all of them)
- Better than live on net $ AND PF in BOTH halves (2026 Jan-Jun and Jul-Dec; for B1-B2 both forward halves), costs in
  (live fills / commissions as in the edge-context study), stress +1-2 ticks still better.
- 2021-25 net not worse (W1-W4 only; B1-B2 cannot be checked there and are marked so).
- Trades / week stays 2-4 (LIT) / within 20 % of live (ATLAS); max DD not worse; eval pass speed (50K / 25K 2-week pass %) not worse.
- Flip placebo (skip the same number of random days / trades, 1,000 draws): the rule beats >= 95 %; Holm-adjusted p < 0.05.
Report trades / week, PF, net $, $ / month, max DD, eval pass / fail speed (CLAUDE.md).

## Where the labels are logged
data/wsbrain_log.jsonl on the PC (one line per slot: session date, labels, inputs present) and data/depth_summary/<day>.json
(levels with read pulled / stacked / held / unseen). The raw book (data/depth) is deleted after 60 days by engine/tick_retention;
the summaries are small and kept, so B1 / B2 can only use what the nightly summary extracted (the canonical levels above). Widening
B2 to every LIT swept level needs a nightly extraction at the bots' real trades first (follow-up, before the first look). The test script will join them to the bots' trade lists by session date and
swept level; it does not exist yet and must be written against this file, not the other way round.
