# AEGIS night summary, 2026-12-10 (all lanes)

Built 2026-12-10 04:56 UTC from each lane's committed output (read-only `git show`), by `python -X utf8 research/aegis/build_summary.py`. Site copy: `tools/web_public/aegis/data/summary.json`.

**No live change tonight. The 3 biggest $ questions: LIT's 2026 profit rests on 1-minute entries never tested before 2026 ($3,008 of $3,685 a month); ATLAS in a 2021-25-like market would cut the fleet from $2,978 to $782 a month; and ATLAS's real entry cost (about +5 ticks, not +11) decides whether its 2021-25 history is a $77k loss or break-even.**

Verdict: NO LIVE CHANGE. Owner: 2 hands steps (1m history on the PC; PC disk + sign-in) and 2 small yes/no. Claude: watch lines on the board, ARGUS, re-measure slippage. Rejected tonight: 9 rules + 11 fleet caps (R03: not enough data).

Tiers: **evidence** = counted on real data; **math** = follows from the numbers; **hypothesis** = a guess to test; **unverified** = rests on an assumption.

## VITAL (ranked by $ or risk to the accounts)

1. **LIT's 2026 profit is mostly untested before 2026: $3,008 of $3,685 a month** (evidence; lane litbase)  
   82% of LIT's 2026 edge comes from 1-minute entries, and 1-minute NQ bars exist in the cloud only for 2026. On 5-minute bars the same rules made +$7,740 in 2026 (vs +$42,120 with 1m entries) and -$157 over 2021-25 (5 years). LIT may be a real improvement or a 2026 fit: only older 1-minute data can tell.  
   **Action:** Owner hands step: on the PC, pull NQ 1-minute history 2021-25 in NinjaTrader (research/aegis/litbase/DATA_REQUEST.md); Claude then runs the fixed check.

2. **ATLAS in a bad market hits the whole fleet: $2,978 -> $782 a month** (evidence; lane fleet)  
   If ATLAS trades like 2021-25 from tomorrow (LIT like Jul-Oct), the 5 accounts make $782 a month instead of $2,978, with about 8 blow-ups per 6 months (the ATLAS 25K lost before its first payout 78% of the time). ATLAS on 1 account then: $1,519 a month. Switching now costs about $1,010 a month if 2026 goes on. Watch line: the last 40 ATLAS trades below -1.58R (about -$474 on the ATLAS 25K); 2026 so far +19.6R, and since Oct 17 ATLAS is +25.9R on 22 trades (PF 3.16). The line was set after looking (post-hoc). The stress uses today's ATLAS cost; at the measured cost (item 3) it is likely milder.  
   **Action:** Claude does it: put the ATLAS early-warning line on the board as a watch line (no bot change). 'ATLAS to 1 account when it fires' comes back as an owner yes/no only after a re-test.

3. **ATLAS's real entry cost decides whether its history is a loss: 2021-25: -$77,290 or +$5,294** (evidence; lane regime)  
   The backtest charges ATLAS 11 extra ticks per entry. Its 9 real signals (15 fills, Nov 6-Dec 2) cost +4.9 ticks on average (median +2.25). At that cost ATLAS 2021-25 is about break-even (+$5,294, PF 1.01) instead of -$77,290; break-even is about +5.7 ticks, and the 95% band (-1.8 to +11.6 ticks) still reaches -$37,458. The health lane's count on 4 of the same signals matches tick for tick. Dec 9 (not in the 9): EMA 15 ticks worse, MACD 70-116 ticks better at the fast cash open. 2026 at the measured cost: +$75,179. Not settled on 9 signals.  
   **Action:** Claude does it: keep the live cost numbers unchanged (no change on 9 signals); re-measure at 20 signals once the PC's fills reach the cloud (item 7).

4. **One signal goes to all 5 accounts: -$1,094 on Dec 9; -$2,482 on a bad day** (evidence; lane autopsy + fleet)  
   Dec 9's real loss was -$1,094 across 5 accounts from 2 ATLAS signals (EMA 03:05 short -$764, MACD 09:30 short -$329). Both were valid strategy losses, not timing bugs: the bot's own code on the PC's bars gives the same trades to the tick. Because the accounts take the same signals, 1 day in 20 the fleet loses about $2,482. All 11 fleet caps tested cut cash more than blow-ups ($381-$2,786 a month less), so today's sizing stays.  
   **Action:** No change (tested tonight). Claude does it: log what a fleet cap would have done on each PC order, watch only, for 2 weeks.

5. **LIT is in a slump; two lines say when to worry: -$1,382 in 10 trades** (evidence; lane litbase + athena)  
   LIT's last 10 backtest trades (Oct 17-Dec 3) lost $1,382 with no real winner: about a 4% chance for a healthy LIT (Jan-Jun had a -$2,213 run and recovered); the last 20 are still +$5,452. 'Probably broken' = the next 10 trades below -4.19R (about -$1,256). Watch line = last 20 below -1.31R (about -$512). The slump starts right after the cloud's bars became the PC's MNQ chart (Oct 16), which matches real NQ within 1 tick on only 6.2% of bars; whether that matters is not checked (hypothesis).  
   **Action:** Claude does it: put both LIT lines on the board (watch only) and replay the slump on the PC's real NQ tick bars.

6. **PC outages cost real trades: about $580 missed (Oct 19-Dec 2)** (evidence; lane litbase + argus + livegap)  
   The PC audit counted 3 missed LIT trades (about $580) from Oct 19 to Dec 2; the Dec 8 freeze happened to dodge a $124 loser. Dec 9: NinjaTrader closed at about 20:10 ET (bots blind 2 hours), then the price froze 20:43-22:35 until a restart. The backtest puts feed gaps at $137-$970 a month (gap count assumed). ARGUS now watches the PC: one state with a cause, and it says when a hand restart of NinjaTrader is safe. It never touches orders.  
   **Action:** Claude does it: land ARGUS and the read-only Windows audit (watch only). Auto-opening a closed NinjaTrader stays OFF until the owner says yes.

7. **The cloud has seen nothing from the PC since Dec 3: blocks items 1, 3 and 5** (evidence; lane health + athena + chronos)  
   The cloud's newest bars and fills are from Dec 3: live health checks (7 live signals on record, 10+ needed), the slippage re-count, the Dec 4-9 gap checks and the PC's tick archive (claimed ~300 days; the cloud has 53 order-flow day files) all wait on the PC sending data again. The PC had 1.5 GB free disk on Dec 1; its tick recorder stops itself under 10 GB free.  
   **Action:** Owner hands step (the lead sends the exact lines): free 15 GB on the PC, then sign the PC in to GitHub once (the lead first picks a private place for trades: this repo is public).

## Small owner decisions (each under $110)

| $ | What | Tier | Who |
|---|---|---|---|
| up to $106 a trade | Eval sizing uses the bot's own book, which can lag NinjaTrader (25K #2 by $658), so it may size 1 micro off. Let the eval 'need' size use fresh NinjaTrader cash when it is higher? | hypothesis | owner yes/no (livegap) |
| +$7 to +$13 a month | ATLAS first payout at $1,600 instead of $1,350 (fleet-wide); first cash 2-3 trading days later, same blow-up risk. Already on the owner's list; today's rule ($1,350) stays until he says yes. | math | owner yes/no (fleet) |
| $0 real (phantom -$155) | The unbought Rapid #3 slot still gets orders: never filled, cancelled, and its book shows a fake -$155.40. Untick the slot on the PC (Remove on /add-account/). | evidence | owner hands step (autopsy; already on his list) |

## Lane by lane ($ first)

### Dec 9 autopsy + MACD filters (lane autopsy, night-aegis-autopsy 83bb1c65b, 2026-12-10 04:34 UTC)

| $ | What we found | Tier |
|---|---|---|
| -$1,094 | Dec 9 real loss on 5 accounts (EMA 03:05 short -$764, MACD 09:30 short -$329): both VALID strategy losses, not timing bugs; NinjaTrader agrees within $0.40 | evidence |
| $719 | One EMA signal put $719 at the stop across 5 accounts: nothing caps the fleet per signal (the fleet lane tested caps: keep today's) | math |
| -$5,658 / -$3,129 | MACD filters, Jan-Jun 2026: skip sweeps over 2.5 ATR / require LIT's inducement; 'no 09:30 bar' never fires in 2026: all REJECT | evidence |
| -$155 (phantom) | The unbought Rapid #3 slot still gets orders (never filled) | evidence |

### LIT baseline (1m vs 5m, slump lines) (lane litbase, night-aegis-litbase c9b47b2aa, 2026-12-10 04:34 UTC)

| $ | What we found | Tier |
|---|---|---|
| +$42,120 vs +$7,740 | LIT 2026 with 1m entries vs the same rules on 5m bars; 2021-25 on 5m: -$157 in 5 years. Verdict: PROMISING BUT UNVALIDATED | evidence |
| -$1,382 | Slump Oct 17-Dec 3: 10 trades, no real winner (4.1% chance); probably broken if the next 10 lose more than 4.19R (about $1,256) | evidence |
| -$3,331 a month | ATLAS entering 1 bar (5 min) late loses $3,331 of $7,608 a month (2026, $500 a trade); LIT 2 min late: -$1,227 a month | evidence |
| $137-$970 a month | What feed gaps cost the fleet (backtest money, gap count assumed); real: 3 missed LIT trades Oct 19-Dec 2, about $580 | unverified |

### Filter tests, scorecard, ATLAS real slippage (lane regime, night-aegis-regime 67ab8156e, 2026-12-10 04:48 UTC)

| $ | What we found | Tier |
|---|---|---|
| -$77,290 -> +$5,294 | ATLAS 2021-25 at today's cost vs the measured +4.9 ticks (9 signals); break-even at +5.7 ticks; 2026 at the measured cost +$75,179 | evidence |
| -$120,464 | Slippage is most of ATLAS's 2021-25 loss at today's cost (before costs +$66,928; commission -$24,417); 64% of the loss is on calm days (VIX under 15) | evidence |
| -$3,239 | ATLAS small-stop rule (skip or half size under 15-30 pt stops): the best variant still loses on Jan-Jun 2026. REJECT | evidence |
| -$1,627 / -$434 | LIT R01 (target too far) on Jan-Jun / Jul-Dec 2026, though it fixes 2021-25; R02, news-day rules, ATLAS 09:30 skip: all REJECT; R03 not enough data | evidence |

### Fleet sizing, stress, payouts (lane fleet, night-aegis-fleet 2a962d81f, 2026-12-10 04:32 UTC)

| $ | What we found | Tier |
|---|---|---|
| $2,978 a month | Your 5 accounts' cash after MFFU's split minus new eval fees, Jul-Oct-like market ($5,310 Jan-Jun-like, -$109 2021-25-like) | evidence |
| -$2,482 | Worst fleet day, 1 in 20 (the accounts move together); an account blows up within 60 days 37.6% of the time (Jul-Oct-like) | evidence |
| -$381 to -$2,786 a month | What each of the 11 fleet caps costs: 0 of 11 pass, keep today's sizing | evidence |
| $782 a month | If ATLAS trades like 2021-25 from tomorrow; ATLAS on 1 account when the early-warning line fires: $1,053 a month (post-hoc line) | math |

### Live vs backtest gaps (lane livegap, night-livegap 112bbc018, 2026-12-10 04:46 UTC)

| $ | What we found | Tier |
|---|---|---|
| +$1,014 | The Dec 2 'extra' trade was ATLAS's MACD signal on the 50K combo (3 micros), not a bug; the '+$338' was the 25K #2's row | evidence |
| $0 | No double-size bug: Dec 3's 2 micros on the 50K is exactly the sizing rule on its real balance | math |
| -$244 / +$124 | Of 9 'missed' rows only 2 were real: Nov 27 stuck record (missed $243.75, fixed), Dec 8 freeze (dodged a $124 loser) | evidence |
| up to $106 a trade | Eval sizing reads the bot's own book, which can lag NinjaTrader (25K #2 by $658) | hypothesis |

### Strategy health (PROMETHEUS / ORACLE) (lane health, night-prometheus 156eac6b2, 2026-12-10 04:40 UTC)

| $ | What we found | Tier |
|---|---|---|
| $8,283 | LIT backtest, last 40 signals (Aug 11-Dec 3): +0.57R a trade, PF 2.15; warnings: small best-move (MFE) and 1.5 signals a week (under 2) | math |
| -$241 / -$155 | Dec 9's two '50K LIT' losses were ATLAS (EMA, MACD): the board tags every 50K trade as LIT (a fix is on night-argus) | evidence |
| +9.2 ticks | ATLAS live entries vs the backtest twin's price on 4 signals (+9, +11, +15, +2); LIT +0, +3, +0 | evidence |
| 7 signals | Live signals on record: too few for live checks (10+ needed); cloud bars end Dec 3. Verdict: WARNINGS ONLY, no change | evidence |

### Data coverage + market state (ATHENA) (lane athena, night-athena 6b10fe531, 2026-12-10 04:28 UTC)

| $ | What we found | Tier |
|---|---|---|
| - | Since Oct 16 the cloud's 'NQ' bars are the PC's MNQ chart: within 1 tick of real NQ on 6.2% of bars (close a median 2 ticks off), volume about 5x | evidence |
| +$5,877 / -$4,052 | LIT 2021-25 made money only when VIX was 25+ and lost below; 2026 earned below 25: not a filter | hypothesis |
| -$8,597 / -$1,197 | ATLAS does worst when VIX was under 15 (2021-25 / 2026): same both periods, but already tested and rejected | hypothesis |
| - | Order flow in the cloud: 53 day files = 42 full sessions, not ~300 days; no NQ bars before 2021-10-18; 1,326 of 1,327 5m sessions complete | evidence |

### PC data archive (CHRONOS) (lane chronos, night-chronos a4ec67ad6, 2026-12-10 04:48 UTC)

| $ | What we found | Tier |
|---|---|---|
| $0 (read-only) | Built a checked archive of the PC's own bars, ticks and order book (bronze -> silver -> manifest); it never touches orders | evidence |
| 1.5 GB free | The PC had 1.5 GB free on Dec 1: the archive keeps bars only until 15 GB is free; ES trades are deleted after 3 days | evidence |
| 4.4 GB a year | Storage estimate for everything (plan 8.9 GB); bars alone about 25 MB a year (labelled estimate) | math |

### PC health watch (ARGUS) (lane argus, night-argus a6615ba17, 2026-12-10 04:46 UTC)

| $ | What we found | Tier |
|---|---|---|
| about 4 hours blind (Dec 9) | NinjaTrader closed at ~20:10 ET (2 hours), then the price froze 20:43-22:35 until a restart; ARGUS names the cause and when a hand restart is safe | evidence |
| $0 orders | Watch only: never starts or stops a bot, never sends an order; opening a closed NinjaTrader is OFF until the owner switches it on | evidence |
| - | The board now counts Zlarior's trades from LIT's own count, not the 50K's ATLAS combo rows | evidence |

### Ship fix (lane shipfix, night-shipfix d43be7821, 2026-12-10 04:46 UTC)

| $ | What we found | Tier |
|---|---|---|
| $0 | ship.py stopped every ship (46 hidden-bot files looped); now rebuild -> hide -> check once, so nightly jobs keep their commits (13/13 tests) | evidence |
| $0 | --no-push for cloud jobs | evidence |

## Rejected tonight (every REJECT verdict; live bots unchanged)

| Lane | Idea | Verdict | $ / why |
|---|---|---|---|
| regime | LIT R01: skip when the target is over 1.5x the usual move left in the day | REJECT | Jan-Jun -$1,627, Jul-Dec -$434 (fixes 2021-25 +$5,405) |
| regime | LIT R02: skip against a clean 2-hour move | REJECT | fired 2 times in 641 trades, both full-target winners |
| regime | LIT R03: order-flow sweep exhaustion | NOT ENOUGH DATA (leaning no) | 9 checkable trades, pattern 0 of 9; re-test on the PC's full order-flow year |
| regime | News-day rules (CPI / NFP / FOMC): no entries that day, or +/-30 min around the release | REJECT | ATLAS Jan-Jun -$4,714; LIT Jan-Jun -$6,788 |
| regime | ATLAS: no entries 09:30-09:35 ET | REJECT | cuts one +$851 winner in 2026; cannot be measured in 2026 |
| regime | ATLAS small-stop rule: skip or half size under 15 / 20 / 25 / 30 pt stops | REJECT | best Jan-Jun variant -$3,239; Holm 1.0 |
| autopsy | MACD F1: no entry on the 09:30 cash-open bar | ALREADY REJECTED | never fires in 2026 |
| autopsy | MACD F2: skip sweeps deeper than 2.5 ATR | REJECT | Jan-Jun -$5,658 (cuts the +$3,648 and +$3,543 shorts) |
| autopsy | MACD F3: require LIT's inducement on MACD's level | REJECT | Jan-Jun -$3,129; would not have skipped Dec 9 |
| fleet | 11 fleet caps (ATLAS $300 / $500 a signal, every signal $300 / $500, ATLAS on 1-3 accounts, staggering, half size under $500 / $800 room) | REJECT (0 of 11) | each -$381 to -$2,786 a month Jul-Oct-like |

## Sources (read-only, git show of each lane branch)

| Lane | Branch | Output commit | Output time | Status | Branch head |
|---|---|---|---|---|---|
| autopsy | night-aegis-autopsy | 83bb1c65b | 2026-12-10 04:34 UTC | done | 3bdafdbb3 |
| litbase | night-aegis-litbase | c9b47b2aa | 2026-12-10 04:34 UTC | done | c9b47b2aa |
| regime | night-aegis-regime | 67ab8156e | 2026-12-10 04:48 UTC | done | 67ab8156e |
| fleet | night-aegis-fleet | 2a962d81f | 2026-12-10 04:32 UTC | done | 9408839bb |
| livegap | night-livegap | 112bbc018 | 2026-12-10 04:46 UTC | partial | 112bbc018 |
| health | night-prometheus | 156eac6b2 | 2026-12-10 04:40 UTC | partial | e2197addc |
| athena | night-athena | 6b10fe531 | 2026-12-10 04:28 UTC | done | 6b10fe531 |
| chronos | night-chronos | a4ec67ad6 | 2026-12-10 04:48 UTC | - | a4ec67ad6 |
| argus | night-argus | a6615ba17 | 2026-12-10 04:46 UTC | - | a6615ba17 |
| shipfix | night-shipfix | d43be7821 | 2026-12-10 04:46 UTC | - | d43be7821 |

Nothing in this summary is a new test: every number is copied from the lane named next to it. Live files (live_model*.json, engine/costs.py, sizing, risk limits) were not touched by any AEGIS lane.
