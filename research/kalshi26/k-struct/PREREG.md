# k-struct: prices that cannot all be true. Plan written before the first run (2026-12-26)

**Question.** Right now, on every open Kalshi event, is there a set of contracts that must pay more than it costs after all fees, how much can be
bought, how long is the money locked, and is the gap still there minutes later? Then the same against Polymarket.

**A gap counts as REAL only if all of these hold**
1. Every leg is bought at its real ask, from the full order book. All books of one set are read within 10 seconds (one batch request where the API allows).
2. Kalshi taker fee = 0.07 x series multiplier x n x p x (1-p), rounded up per order to $0.0001; Polymarket fee from that market's own fee fields.
3. The smallest payout is proven from the settlement RULES text, not from titles: a tie, "none of these", a void or a different source must not break it. If it can, the set is a BET, filed separately.
4. At least 1 whole contract on every leg on Kalshi, 5 on Polymarket (its minimum order).
5. Size = the largest n for which each extra set still earns money after fees, walking the books.

**Judged worth money** only if, in addition: at least $1 total profit at the size on offer, AND at least 8% a year simple on the money locked (4% cash rate x 2), AND still there at the second look (3 minutes or more later).

**Variants (all counted, all reported, also the empty ones)**
| id | set | min payout |
|---|---|---|
| V1 | every-NO, one event Kalshi flags mutually exclusive, best subset | k-1 |
| V2 | every-YES, number ranges that cover every value | 1 |
| V3 | steps inside one event (above a / above b) | 1 |
| V4 | deadlines inside one event | 1 |
| V5 | deadlines and steps across events of one series or sister series ("by March" / "by June", monthly / yearly) | 1 |
| V6 | winner and margin (wins by over X implies wins), winner and round/set, championship implies conference/division/playoffs | 1 |
| V7 | ranges against thresholds on the same number, time and source (sum constraint across two events) | 1 |
| V8 | Kalshi YES + Polymarket NO on the same question, and the reverse | 1 |
| V9 | Kalshi / Polymarket implication (earlier date on one, later on the other) | 1 |
| V10 | Polymarket alone: every-NO and every-YES on its one-winner events (control: are gaps rarer on the bigger venue?) | k-1 / 1 |

**Half-life.** Every gap found is re-read at about +1, +3, +10, +30 minutes. Reported: share still there at each look (n events). Gaps counted per event, never per pair (many pairs of one event are one gap).
**Placebo.** Same code with the logic turned round (YES on the HARDER + NO on the EASIER step: no guaranteed payout) must show many "gaps"; and mid-price instead of ask, to show how many false gaps a careless scan reports.
**No tuning.** Thresholds above are fixed. A rule reading that later proves wrong moves a gap to BET, with the reason.
**Known from before.** K3 (Nov 13): 9 real gaps in 21,700 events, $288, locked to 2028. K4 (Nov 17): Polymarket 15-min crypto settles differently 1.3% of the time. Polymarket is not open to US users: V8-V10 are information, not something to do.

## Added 17:46 ET, before running it
**V7h, past hours.** The live look covers one hour of crypto. So also: the hourly BTC and ETH ladders, ranges and the 15-minute market of the last 48 hours (newest first, as many as the
request budget allows), one-minute closing bid and ask of the ~99 contracts nearest the price. Same finder, same fees. Counted: minutes with a gap, gap size, how many minutes in a row
(the life). Minute closes of different contracts can be up to 60 seconds apart, so this OVERSTATES gaps: it is a ceiling. A gap is only believed when it also stands the next minute.
**V1b** (top-N events), **V5 path** (above X at the end of the hour implies "ever above X"), **V6b** (champion implies conference implies playoffs) and **V10 chains** were added while the
first list was loading, before their own first run on the full list. All are counted.

**V7i (added 18:08 ET, before running):** the same past-minutes check on the S&P 500 and Nasdaq-100 close: ranges (KXINX, KXNASDAQ100) against steps (KXINXU, KXNASDAQ100U), last 60 minutes
before the 4 PM close, the ten trading days Dec 9-23. The stock market is shut during the live look, so past minutes are the only evidence for it. Same caution: minute closes overstate gaps.
