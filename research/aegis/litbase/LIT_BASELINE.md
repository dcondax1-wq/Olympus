---
title: AEGIS litbase - LIT on 5m bars vs 1m entries, every year 2021-2026, late entries, feed gaps, the Oct-Dec slump, ATLAS delay
date: 2026-12-10
status: info (research only, no live change)
verdict: PROMISING BUT UNVALIDATED
plan: research/aegis/litbase/PREREG.md (committed before the first run)
code: tools/aegis_litbase.py (wraps engine/lit.py through tools/lit_final.run; no engine or live_model*.json edit), tools/aegis_atlasdelay.py, tools/aegis_lit_ledger.py, tools/nt_hist_1m.py
data: research/aegis/litbase/results.json, periods.csv, delay.csv, matched_2026.csv, atlas_delay.json, lit_live_ledger.csv, lines.json; site: tools/web_public/aegis/data/litbase.json
data request: research/aegis/litbase/DATA_REQUEST.md (NQ 1m 2021-25 from NinjaTrader, to validate the 1m edge; converter tools/nt_hist_1m.py built)
---

# LIT baseline: is the 2026 edge the market, or the 1-minute data?

## In one minute

| What | Result |
|---|---|
| Live LIT (1m entries), 2026 Jan 1 - Dec 3 | 130 trades, 2.7/wk, PF 3.76, **+$42,120**, +$3,685/mo, max DD -$2,266 |
| Same rules, 5m bars only, 2026 | 82 trades, 1.7/wk, PF 1.66, **+$7,740**, +$677/mo, max DD -$3,276 |
| Same rules, 5m bars only, 2021-25 | 510 trades, 2.4/wk, PF 1.00, **-$157**, -$3/mo, max DD -$20,662 |
| Why 2026 beats history (+$3,688/mo) | **82% data resolution** (1m entries: +$3,008/mo, 90% range +$1,530 to +$4,719) and **18% market** (2026 vs 2021-25 on 5m: +$680/mo, inside the noise) |
| 1m edge after the tuning half (Jul 1 - Dec 3) | +$1,367/mo over 5m (90% range +$78 to +$2,979): still there, but 70% smaller than in Jan-Jun (+$4,444/mo) |
| Entry 2 minutes late (1m, every trade) | -$1,227/mo in 2026; 5 minutes late -$2,001/mo; 1 minute late -$315/mo (not clear) |
| One 5-minute feed gap | the bot skips an entry seen > 90 s late, so a gap over an entry = a missed trade: about **$20-$80 a month** at the assumed 5 gaps a day |
| Recent slump (Oct 17 - Dec 3) | live config 10 trades, -$1,382 (-6.25R), no trade above +0.5R. A run this bad: **about a 4% chance** under the 2026 backtest (1-1.4% by R). Unusual, not proof: Jan-Jun itself had a 10-trade run of -$2,213 and recovered |
| "LIT is probably broken" line | **the next 10 LIT trades also lose more than 4.2R (about -$1,250)**: two 10-trade blocks in a row below the 1-in-20 line, about 1 in 400 for a healthy LIT. Watch line: the last 20 trades below -1.3R (about -$500); today +12.8R, but it trips if the next 10 make less than +4.9R (+$870), which a healthy LIT does ~38% of the time |
| Worst month to expect (LIT) | a drawdown inside the month of about -$1,000 typical, -$2,100 to -$2,200 in a 1-in-20 month; a losing month about 1 in 6-8 |
| ATLAS entry 1 bar (5 min) late | **-$3,331/mo** of +$7,608/mo in 2026 ($500 a trade, one account): EMA -$1,856, S/R -$1,230, MACD -$245 |
| What feed gaps cost the fleet (measured) | **about $1,700 a month** (range $1,129-$4,583) over 38 sessions Oct 19 - Dec 9: 95% of it is the bot being off or frozen (Nov 10-13, Dec 8), not 5-minute blips. The earlier model said $137-$970 |
| LIT live ledger (real fills) | **4 real LIT trades** since Oct 26, all stops: -4.08R, **-$1,094** over the accounts. Most "LIT" rows on the Zlarior accounts are ATLAS trades (EMA, MACD, S/R); 1 signal (Nov 30) is uncertain |
| Verdict | **PROMISING BUT UNVALIDATED.** The 1m entry carries the edge, and it can only be measured on 2026 (11 months, 130 trades, 50 after the tuning). |

Plain words: on 5-minute candles LIT is a coin flip over 2021-25 and a modest winner in 2026 (about as good as 2022 was).
Almost all of the big 2026 number comes from entering on 1-minute candles: it takes twice as many of the setups and enters
them earlier at a better price. That 1-minute advantage held up after the tuning half, but it shrank by 70%, and there is no
1-minute history before 2026 to check it on. Execution speed matters: 2 minutes late costs a third of the 2026 profit.

## How it was run

- **Same code as the live bot's backtest.** `tools/aegis_litbase.py` calls `tools/lit_final.run` -> `engine/lit.py run_x` with
  `live_model_lit.json` "lit" (cisd ref, disp 0.8, depth 0.5, inducement gate, wait 6, 1m CISD within 22 bars, stop 1 tick past the
  sweep extreme, 8-80 pt stop, VIX band x1 target >= 1.5R banked at 8R, BE at 1R + 1.25 pts, 15-minute check, Monday rule, weekly
  stop, 1 trade a day, flat 15:55). **Check:** through 2026-10-16 it gives the same 631 trades (day, entry time, exit) as the stored
  run `lit_live`.
- **Variants (pre-registered):** `L1` = live as is (1m fills on days with full 1m bars, 5m elsewhere); `L5` = same rules on 5m bars
  only (1m CISD window 22 -> 4 five-minute bars, the engine's own rule, exactly how 2021-25 has always been simulated); `L1n` = L1
  without the 15-minute check. Entry delay = the engine's research option `entry_delay` (fill n executor bars later at that bar's
  open + 1 tick; a stop or target touch in between = no trade).
- **Data:** CME NQ1! 5m TradingView export 2021-10-18 -> 2026-12-03 (sessions from 2021-11-08), NQ1! 1m from 2025-12-29 (242 full
  days; 2026-04-03 falls back to 5m), VIX daily. Futures only.
- **Costs:** $1.90 a micro round trip + 1 tick on market entries and stop / BE / EOD / 15-minute exits. Costs are $3-$31 a trade
  (2-5% of the risk), so they explain none of the gap.
- **Size:** the LIT size rule ($800 risk up to a 20-pt stop, then 800 x 20 / stop, max 40 micros; weekly stop halves after 2 stops).
  Eval columns = a fresh MFFU Builder 50K started on every session with these trades (not the live two_week eval sizing).
- **Uncertainty:** 2,000 bootstrap resamples: sessions for paired $ differences (same days, two variants), trades for PF.
- **vs the numbers in the brief:** H1 PF 4.98 +$33,901 and Jul-Oct PF 2.69/2.91 were at $1.40 a micro; at $1.90 they are PF 4.92
  +$33,666 and PF 2.88 +$9,836. 2021-25 is -$664 (PF 0.99) for the live config at $1.90 on today's data; the brief's -$2,409 /
  DD -$19,436 is an older build. Max DD here counts the intraday low of each day.

## Every period (costs in)

| Period | Trades (5m) | Trades/wk (5m) | PF (5m) | Net (5m) | $/mo (5m) | Max DD (5m) | PF (1m) | Net (1m) | $/mo (1m) |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 2021 (Nov-Dec only) | 22 | 2.82 | 0.15 | -$3,600 | -$1,939 | -$3,972 | no 1m data | - | - |
| 2022 | 116 | 2.25 | 1.89 | +$13,626 | +$1,109 | -$3,247 | no 1m data | - | - |
| 2023 | 124 | 2.40 | 0.61 | -$13,694 | -$1,115 | -$14,993 | no 1m data | - | - |
| 2024 | 135 | 2.61 | 1.01 | +$181 | +$15 | -$8,759 | no 1m data | - | - |
| 2025 | 113 | 2.19 | 1.20 | +$3,330 | +$271 | -$7,548 | no 1m data | - | - |
| 2026 H1 (tuned here) | 54 | 2.11 | 1.87 | +$6,576 | +$1,079 | -$3,276 | 4.92 | +$33,666 | +$5,523 |
| 2026 Jul 1 - Oct 16 (check) | 23 | 1.47 | 1.38 | +$1,474 | +$397 | -$1,367 | 2.88 | +$9,836 | +$2,648 |
| 2026 Oct 17 - Dec 3 (newest) | 5 | 0.74 | 0.00 | -$310 | -$192 | -$345 | 0.02 | -$1,382 | -$854 |
| **2021-25** | 510 | 2.38 | **1.00** | -$157 | -$3 | -$20,662 | no 1m data | - | - |
| **2026 all** | 82 | 1.71 | **1.66** | +$7,740 | +$677 | -$3,276 | **3.76** | +$42,120 | +$3,685 |

PF 90% ranges (bootstrap): 5m 2021-25 0.74-1.29; 5m 2026 0.79-3.04 (14% chance PF < 1); 5m 2022 1.06-3.05; 5m 2023 0.29-1.03;
1m 2026 2.30-5.82; 1m 2026 Jul 1 - Dec 3 1.05-4.27 (4% chance PF < 1).

Full per-period detail for all three variants (signals, fill %, entry minutes, stop/target, avg R, MFE/MAE, costs, eval) is in
`periods.csv`. With the 1m entry, 2021-25 is identical to 5m except 3 days of late Dec 2025 that already have 1m bars.

## Side by side on the overlap (2026 is the only span with 1m bars)

| Measure | 1m 2026 | 5m 2026 | 1m Jul-Dec 3 | 5m Jul-Dec 3 | 5m 2021-25 |
|---|---:|---:|---:|---:|---:|
| Signals (limit placed) | 248 | 290 | 106 | 125 | 1,739 |
| Trades | 130 | 82 | 50 | 28 | 510 |
| Signals that became trades | 52% | 28% | 47% | 22% | 29% |
| Trades / week | 2.71 | 1.71 | 2.23 | 1.25 | 2.38 |
| Minutes from the 5m signal to the fill (median) | 11 | 15 | 11 | 15 | 15 |
| Stop, points (median) | 47.4 | 58.0 | 52.1 | 65.2 | 38.2 |
| Target, points (median) | 257 | 227 | 249 | 223 | 170 |
| Target in R (median) | 5.75 | 4.64 | 5.29 | 4.08 | 4.68 |
| Average R | +0.70 | +0.20 | +0.47 | +0.16 | +0.01 |
| Best move MFE / worst move MAE (avg R) | 1.99 / 0.64 | 1.56 / 0.71 | 1.71 / 0.74 | 1.36 / 0.76 | 1.45 / 0.70 |
| Win % | 53.8 | 48.8 | 46.0 | 42.9 | 53.7 |
| Costs $ a trade | 14 | 9 | 10 | 7 | 22 |
| PF | 3.76 | 1.66 | 2.27 | 1.28 | 1.00 |
| Net $ | +$42,120 | +$7,740 | +$8,454 | +$1,164 | -$157 |
| $ / month | +$3,685 | +$677 | +$1,585 | +$218 | -$3 |
| Max drawdown | -$2,266 | -$3,276 | -$1,577 | -$1,367 | -$20,662 |
| 50K eval passed / failed within 2 weeks (LIT size rule) | 23.8% / 0.8% | 1.7% / 0% | 16.1% / 0% | 0% / 0% | 5.8% / 13.5% |

**Same days, matched (2026):**
- 66 days both versions took the same setup (same side, same stop level). The 1m entry filled a median **4.5 pts better**
  (mean 6.4 pts = 0.15R) and **5 minutes sooner**. Same days: 1m +$16,912 (39.3R) vs 5m +$9,692 (23.5R); the 5m version was
  stopped out 34 times vs 25 (1m also had 5 cuts by the 15-minute check).
- 50 days only the 1m entry traded: **+$27,802 (57.9R)**. 27 of them were in Jan-Jun (+$22,159, 42.8R), 17 in Jul-Oct 16
  (+$6,758), 6 in Oct 17-Dec 3 (-$1,115). What the 5m executor did with the same setup (same signal bar, same side):
  - 36 days (+$19,597 on 1m): no 5m candle closed back past the CISD level within 4 bars (20 min); 1m candles did.
  - 7 days (+$10,435 on 1m): the 5m CISD confirmed, but its later fill left less than 1.5R to the VIX-band target, so no trade.
  - 7 days (-$2,230 on 1m): the sweep extreme broke before the 5m confirmation (the 1m entry came first and was stopped out).
- Why setups do not become trades (signals with no fill): 5m 2026 vs 5m 2021-25 look alike (no CISD in time 34% vs 36%, limit
  never tapped 33% vs 33%, extreme broke first 22% vs 26%), so the setups did not change character in 2026. On 1m 2026 the
  "no CISD in time" share drops to 12%.
- 2 days only 5m traded (both breakeven, $0); 14 days took different setups (1m -$2,595 vs 5m -$1,953).
- So the 2026 gap (+$34,380) = +$27,802 more trades + $7,220 better entries/management on the same trades - $642 elsewhere.

## Where the gap comes from

| Part | $ / month | Share | 90% range |
|---|---:|---:|---:|
| 1m vs 5m entries on the same 2026 days (data resolution) | +$3,008 | 82% | +$1,530 to +$4,719 |
| 2026 vs 2021-25, both on 5m (market / sample) | +$680 | 18% | PF 0.79-3.04 vs 0.74-1.29: overlapping, not significant |
| of which the 15-minute check (acts on 1m only) | +$102 | - | -$20 to +$232 |
| 1m effect in the tuned half (Jan-Jun) | +$4,444 | - | +$1,939 to +$7,597 |
| 1m effect after the tuning (Jul 1 - Dec 3) | +$1,367 | - | +$78 to +$2,979 |

- **Resolution, not regime, is most of it.** Same days, same setups, same stops: entering on 1m candles is worth +$3,008/mo in
  2026. The 15-minute check is only ~$100 of that; the rest is the entry itself (more setups confirmed, earlier, cheaper).
- **The regime part is small and not clear.** On 5m, 2026 (PF 1.66) looks like a good ordinary year: 2022 was PF 1.89. The 5m fill
  rate is the same in 2026 (28%) as in 2021-25 (29%), so the setups themselves did not change character.
- **Tuning is a third factor mixed into both.** The live parameters were picked on 2026 H1 with 1m entries. Out of sample the 1m
  edge fell to +$1,367/mo and the newest 7 weeks lost money in both versions.
- **What this cannot tell:** whether 1m entries would have rescued 2021-25. That needs 1m NQ history for 2021-25, which the
  cloud does not have.

## Entry delay

Change vs entering on time, if every entry came this late (minus = money lost; per trade = averaged over the on-time trades):

| Delay | 2026 $/mo | 2026 $/trade | Jan-Jun $/mo | Jul 1 - Dec 3 $/mo | 2021-25 $/mo (5m) |
|---|---:|---:|---:|---:|---:|
| 1m entry, 1 min late | -$315 | -$28 | -$1,033 | +$506 | no 1m data |
| 1m entry, 2 min late | -$1,227 | -$108 | -$1,315 | -$1,127 | no 1m data |
| 1m entry, 3 min late | -$1,131 | -$99 | -$2,589 | +$536 | no 1m data |
| 1m entry, 5 min late | -$2,001 | -$176 | -$3,758 | +$7 | no 1m data |
| 1m entry, 10 min late | -$2,179 | -$192 | -$4,307 | +$253 | no 1m data |
| 5m entry, 1 bar (5 min) late | -$772 | -$108 | -$1,110 | -$386 | +$138 |
| 5m entry, 2 bars late | -$1,178 | -$164 | -$1,691 | -$592 | +$151 |
| 5m entry, 3 bars late | -$646 | -$90 | -$998 | -$245 | +$152 |

90% ranges (2026, 1m): 1 min -$1,309 to +$602 (not clear); 2 min -$2,177 to -$292; 5 min -$3,399 to -$653; 10 min -$3,747 to -$603.
5m one bar late in 2026: -$1,301 to -$333; in 2021-25: -$200 to +$507 (no harm).

- **2026 is timing-sensitive, history is not.** One 5m bar late wipes out the 2026 5m edge (+$677/mo -> -$95/mo) but makes no
  difference in 2021-25. On 1m, 2 minutes late costs a third of the 2026 money (the NEMESIS check: Jul-Dec +$8,454 -> +$2,443,
  reproduced exactly here).
- **Per bar of delay:** about -$400/mo per minute over the first 5 minutes on 1m (-$35 a trade per minute), and -$772/mo for the
  first 5m bar. After the tuning half the 1m numbers jump around (1 min late was +$506/mo, 5 min +$7/mo): with 50 trades the
  delay cost is not measured precisely there.

## What a 5-minute feed gap costs us

- The live bot (engine/live.py, `LIT_MAX_LATE_S = 90`) **does not chase**: a LIT 1m entry first seen more than 90 s after its fill
  bar opened is not routed. So a feed gap that covers the entry moment = **one missed trade**, worth the average trade:
  +$324 (2026) / +$169 (Jul 1 - Dec 3).
- A 5-minute gap hides an entry when the fill bar opens in its first 3.5 minutes. At ~5 gaps a day (the ops figure in the night
  brief, **not measured here**):

| Span | Gaps fall | Chance a gap hides an entry | Trades / month | Missed / month | Avg trade | Cost / month |
|---|---|---:|---:|---:|---:|---:|
| 2026 all | spread over the 23-hour day | 1.3% | 11.4 | 0.14 | +$324 | $47 |
| 2026 all | all inside LIT's 02:00-15:30 window | 2.2% | 11.4 | 0.25 | +$324 | $80 |
| Jul 1 - Dec 3 | spread over the 23-hour day | 1.3% | 9.4 | 0.12 | +$169 | $20 |
| Jul 1 - Dec 3 | all inside LIT's 02:00-15:30 window | 2.2% | 9.4 | 0.20 | +$169 | $34 |

- **So random 5-minute gaps cost about $20-$80 a month on average.** What costs real money is a bot that is *systematically*
  late (every entry 2 minutes late = -$1,227/mo) or a long outage across the entry window. Keep the 1m CISD -> order path fast
  (engine/live.py routes it +2-32 s after the 1m CISD close today) and keep NinjaTrader up from 01:55 ET. Chasing a gap instead of skipping would have
  cost less in 2026 (-$176 a trade at 5 min late vs -$324 for a skip; Jul-Dec about $0 vs -$169), but that is a live execution change: the owner's call, and
  it should first be checked out of sample.

## The recent slump: bad luck or broken? (PREREG addendum, part 1)

**The stretch.** The live config's backtest twin, Oct 17 - Dec 3: 10 trades, **-$1,382, -6.25R**, 3 with a profit, none above
+0.5R (Oct 26 BE, Oct 27 stop, Oct 28 stop, Nov 3 EOD +0.2R, Nov 10 stop, Nov 11 cut at 15 min, Nov 16 stop, Dec 1 stop, Dec 2 BE,
Dec 3 stop). No LIT-only live ledger exists in the repo (lit_journal.jsonl is backtest to Oct 14; trades.json is stale), so the
twin is what is tested. The live fills the cloud can see do **not** match the twin (unverified cause, below).

**How unusual.** 100,000 random 10-trade draws from each reference period's own trades (costs in, LIT size rule):

| Compared with | Chance of a run this bad ($) | By R | 0 trades above +0.5R | Worst 10-trade run seen there | Typical month DD | Bad month DD (1 in 20) | Losing months |
|---|---:|---:|---:|---:|---:|---:|---:|
| 2026 H1 (the tuned half, 80 trades) | 4.1% | 1.0% | 7.7% | -$2,213 (4 of 71 windows as bad) | -$1,079 | -$2,206 | 12% |
| 2026 Jul 1 - Oct 16 (out of sample, 40 trades) | 3.9% | 1.4% | 2.0% | +$100 | -$1,037 | -$2,101 | 16% |
| Jul 1 - Dec 3 incl. the stretch (sensitivity) | 6.8% | 3.3% | 4.9% | -$1,382 | -$1,003 | -$2,033 | 28% |

Month DD = the deepest drop inside a 21-session month, 20,000 months resampled from each period's sessions (no-trade days kept,
each day's intraday low kept).

Plain words: **a 1-in-25 bad patch.** Worse than anything in Jul-Oct, about as bad as the worst patch of Jan-Jun (which
recovered). By R it looks worse (1%) because the stretch's losers were full-size stops while its few winners were breakevens.
One patch at 4% is not proof of a broken strategy: LIT has about 13 separate ten-trade blocks a year, so the chance that at least
one of them lands this low is about 40% in any year.

**The pre-set lines (set in PREREG.md before the run; warnings only, nothing switches the bot).** The 5th percentile of the sum
of the last N trades under each reference. RED = below both references' lines, AMBER = below one:

| Last N trades | RED (probably broken) below | AMBER below | RED in $ (LIT size rule) | RED fired in the Jan 1 - Oct 16 backtest | Now | Status |
|---|---:|---:|---:|---|---|---|
| 10 | -4.19R | -3.45R | -$1,256 | 2 times (4 of 111 windows) | -6.25R (-$1,382) since Oct 26 | **RED** |
| 20 | -1.31R | -0.96R | -$512 | 2 times (3 of 101 windows) | +12.79R (+$5,452) since Sep 28 | OK |
| 30 | +2.84R | +2.84R | +$594 | never (0 of 91) | +16.81R (+$6,142) since Sep 4 | OK |

- **For the owner, one line:** if **the next 10 LIT trades lose more than about $1,250 (-4.2R)** on top of this stretch, LIT is
  probably broken: two 10-trade blocks in a row, each below its 1-in-20 line, happen to a healthy LIT about 1 time in 400. Then
  pausing it is the owner's call.
- **Watch line:** the last 20 trades below about -$500 (-1.3R). Today +$5,452, but the bad block stays inside the 20-trade window,
  so it trips if the next 10 trades make less than +4.9R (about +$870). A healthy LIT does that **38-39%** of the time (10 draws
  from H1 or Jul-Oct): if it trips, look closer, it is not proof.
- Each line is a 1-in-20 line for one look; checked after every trade it fires more often (the 10- and 20-trade lines each fired
  twice in the +$43,502 Jan 1 - Oct 16 backtest, the 30-trade line never). The 10-trade line is an **alarm** (RED today), the
  next-10 block is the **probably-broken** line, the 30-trade line (sum below +2.8R) confirms.
- **Deviation from the addendum (stated, not tuned):** the addendum named RED = the Jul-Oct line and AMBER = the H1 line, but the two
  cross (at N = 10 and 20 the H1 line is the lower one). RED is therefore the lower of the two and AMBER the higher. Today's status is
  the same under either naming (the 10-trade sum is below both, the 20- and 30-trade sums above both).
- **Correction (round 3): the "live is not the twin" fills were mostly ATLAS.** The Dec 1 03:00 fill is ATLAS London EMA and the
  Dec 2 02:30 target (+$1,014 on the 50K, +$338 on the 25K #2) is ATLAS MACD: both match those members' own twins to the minute and
  the side, and the ATLAS combo also runs on the Zlarior accounts, where the trades export tags every PC fill "lit"
  (engine/live_board.py trade_log). Nov 30 02:10 (stop, -$246 / -$82) is **uncertain**: the missed audit's LIT lane and the ATLAS MACD
  twin both have a short then. Every certain live LIT trade equals its twin (see the ledger below).

## ATLAS: what a late entry costs per member (PREREG addendum, part 2)

Each member's own research code (`tools/atlas_members.py trades(name, {"delay": k})`, market entry at the 5m open k bars late),
$500 risk a trade, $1.90 a micro, one account. `tools/aegis_atlasdelay.py` -> `atlas_delay.json`. (EMA's research span was
extended from Oct 16 to Dec 3 at runtime, no file edit.)

| Member | On time 2026 ($/mo, PF) | 1 bar late 2026 | 2 bars late 2026 | 1 bar late Jul 1 - Dec 3 | 1 bar late 2021-25 | On time 2021-25 ($/mo, PF) |
|---|---:|---:|---:|---:|---:|---:|
| London EMA pullback | +$3,287, PF 2.95 | **-$1,856** | -$2,402 | -$2,086 | -$673 | +$233, PF 1.08 |
| MACD divergence at a sweep | +$2,832, PF 3.10 | -$245 | -$1,754 | +$649 | -$100 | +$429, PF 1.17 |
| NY sweep-and-reclaim (S/R) | +$1,489, PF 2.58 | **-$1,230** | -$1,364 | -$785 | -$298 | +$214, PF 1.11 |
| **ATLAS total** | **+$7,608** | **-$3,331 (-44%)** | -$5,520 (-73%) | -$2,222 | -$1,071 | +$876 |

- **EMA and S/R live on the first 5 minutes:** one bar late takes half (EMA) to most (S/R) of their 2026 money, and turns both
  break-even-or-worse on 2021-25. MACD barely cares about one bar (its Jul-Dec number even rises: noise on 20 trades) but loses
  60% at two bars.
- The bot already refuses an ATLAS entry seen more than 45 s after the bar opened (`engine/account_b.py MAX_AGE_S`), so in practice
  a late bar = a **skipped** trade, not a late one. These numbers say that rule is right: chasing one bar late is worth far less
  than the on-time trade (and for S/R about nothing).

## What feed gaps cost the fleet per month: the model before measuring

Because the bot does not chase (LIT 90 s, ATLAS 45 s), a gap over an entry = **a missed trade**, worth that strategy's
expectancy. Fleet $ per R: LIT ~$330 (the live 50K + 25K #2 micros on the Nov 30 / Dec 2 fills) to $800 (the LIT size rule); ATLAS
~$760 per signal across the accounts that run it (night brief). Low case: 5 five-minute gaps a day spread over the 23-hour day,
Jul 1 - Dec 3 expectancy, LIT $330 / R. High case: the same gaps all inside 02:00-15:30 ET plus one 2-hour outage a week there,
full-2026 expectancy, LIT $800 / R.

| Strategy | Trades / month | Chance a gap hides an entry | Missed / month | $ per R | Cost / month |
|---|---:|---:|---:|---:|---:|
| LIT (Zlarior + 25K #2) | 9.4-11.4 | 1.3-5.1% | 0.12-0.58 | $330-$800 | $18-$324 |
| ATLAS London EMA pullback | 6.9-8.5 | 1.5-5.6% | 0.11-0.47 | $760 | $69-$279 |
| ATLAS MACD divergence at a sweep | 4.3-4.5 | 1.5-5.6% | 0.07-0.25 | $760 | $35-$241 |
| ATLAS NY sweep-and-reclaim (S/R) | 4.1-4.5 | 1.5-5.6% | 0.06-0.25 | $760 | $15-$126 |
| **Fleet total** | | | | | **$137-$970** |

- **Model range: about $140-$970 a month** in backtest money. The measured section below replaces it. (Correction: the PC audit's
  3 missed LIT trades Oct 19 - Dec 2 were **losers** in the backtest, -$580 together; missing them saved money, it did not cost it.)
- What the range leaves out (so it is a floor for a bad week, not a ceiling): a frozen bot with an open position (stop and target sit
  at the broker, so the loss is bounded), and eval days lost to a missed winner (pass speed). ARGUS pays for itself if it saves
  **one missed LIT or ATLAS trade every one to two months.**
- **Unverified:** the 5 gaps a day (ops figure), the $760 ATLAS fleet $/signal (night brief), and that the fleet runs exactly these
  accounts; the 45 s / 90 s no-chase rules are read from the code, not from PC logs.

## LIT live ledger and the health lines file (round 3)

`python -X utf8 tools/aegis_lit_ledger.py` -> `research/aegis/litbase/lit_live_ledger.csv` (one row per account fill, plus the twin's
LIT trades that have no live fill) and `lines.json` (read by tools/strategy_health.py). Sources: the trades export
(tools/web_public/trading/trades.json), the PC status post (research/fastentry-2026-12-02/recent_fills.json) and the missed audit
(research/missed-audit-2026-12-01/rows.json). Each live fill is matched (same side, within 10 minutes) to the LIT twin and to each
ATLAS member's own twin (`tools/atlas_members.py`, on time).

| Class | Rows | What |
|---|---:|---|
| LIT (certain) | 5 | 4 signals: Oct 28 03:43, Nov 16 06:16, Dec 1 09:04 (Rapid 25K only), Dec 3 04:29; each equals its twin, all stops: **-4.08R, -$1,094** |
| ATLAS EMA / MACD / S/R | 6 / 5 / 3 | ATLAS combo fills, 5 of them on the Zlarior accounts; 2 tagged "LIT" by the trades export (Dec 2 02:30 MACD) |
| UNCERTAIN | 2 | Nov 30 02:10 short on the 50K and 25K #2 (-$328): LIT per the missed audit, ATLAS MACD per its twin |
| LIT twin only | 6 | twin trades with no live fill (Oct 26, Oct 27, Nov 3 not armed, Nov 10-11 bot off, Dec 2 05:34) |

`lines.json` (v1, stable): `status` (OK / AMBER / RED / PENDING), `action`, `probably_broken`, `say`, and `lines[]` with `id`
(alarm_10, watch_20, confirm_30, broken_next10), `n`, `red_below_r`, `amber_below_r`, `red_below_usd`, `action`, and a `twin` and a
`live` block (`trades`, `of`, `sum_r`, `net_usd`, `since`, `status`). Today: **RED, look closer (not a stop)**: the 10-trade alarm is
RED on the twin (-6.25R), the 20- and 30-trade lines OK, the probably-broken line waits for the 10 trades after Dec 3. The live
blocks are PENDING (4 real LIT trades, fewer than any line needs); live and twin agree on every trade both have.

## What feed gaps cost the fleet: measured (round 3)

Evidence, all in the repo: the missed audit (research/missed-audit-2026-12-01/RESULT.md, Nov 1 - Dec 1), the PC execution audit
(research/fastentry-2026-12-02, Oct 19 - Dec 2: CISD close -> order **median 4 s**, 3-5 s), docs/ERROR_SWEEP_2026-11-26.md,
research/findings/LEDGER.md (Dec 8-9 rounds) and STATE.md (the Dec 8 freeze). Together **38 sessions, Oct 19 - Dec 9**, window
02:00-15:30 ET. The PC-era bar archive (34 sessions) has no holes except Thanksgiving and the early close: NinjaTrader back-fills
history after a stall, so the archive cannot show live gaps.

| Event | Sessions | Window minutes lost |
|---|---|---:|
| Bot off (Nov 9 15:55 - Nov 15 20:39 ET) | Nov 10-13 | 3,240 |
| Server frozen 07:36 - 16:40 ET | Dec 8 | 474 |
| Not armed / disarmed (length unknown) | Nov 3, Nov 27 | ? |
| FEED STALE blips (7 min to flag + 3-15 min to clear) | Nov 26; Dec 8 x2; Dec 9 x4 | 10-22 each |

| Part | How | Cost / month |
|---|---|---:|
| Outages | 12-17% of window time lost x fleet expectancy $9,122-$17,888 a month | $1,101-$3,100 (middle $1,630) |
| Blips | 1 in the first 36 sessions, then 3 a day on Dec 8-9 | $3-$1,458 (middle $49) |
| Late orders | median 4 s after the CISD close: slippage only | ~$25 |
| **Total** | | **$1,129-$4,583, middle ~$1,700** |

- **Outages, not blips, are the money.** A watchdog that restarts a stopped or frozen bot within minutes is worth about
  $1,100-$3,100 a month at backtest expectancy; one that only flags blips is worth tens of dollars, unless the Dec 8-9 blip rate (3 a
  day) continues, then up to ~$1,500.
- **Realized, not modeled:** in Nov 1 - Dec 1 the bot missed 11 twin trades; they netted **-$789** in the backtest, so missing them saved $789 (it left $659 of
  winners and dodged $1,447 of losers). A month this short is luck either way; the cost above is the expectancy.
- **Unverified:** the blip lengths (the reports give start times, the clear time is up to 15 min); the Nov 3 / Nov 27 lengths; that the
  fleet expectancy holds (it is 2026 backtest money).

## Verdict (rule fixed in PREREG.md before the run)

- 5m 2021-25 PF 1.00 (needed >= 1.3 for "validated at 5m") -> not validated.
- 5m out-of-sample 2026: Jul 1 - Oct 16 PF 1.38, Oct 17 - Dec 3 PF 0.00 (5 trades) -> not both below 1.0, so not "at risk".
- **PROMISING BUT UNVALIDATED.** The edge is real-looking on 2026 1m data (out-of-sample PF 2.27, 4% chance of PF < 1) but it rests
  on 11 months, one regime and one tuning; 5m history says the setup alone has no edge.
- Nothing changes in the bot. Research only.

## Facts, math, guesses

- **Evidence:** the tables above (reproducible: `python -X utf8 tools/aegis_litbase.py`, ~10 s after the candidate cache exists).
- **Math:** gap = resolution + market, by construction (L1 2026 - L5 2026 + L5 2026 - L5 2021-25).
- **Hypothesis:** the 1m entry is a genuine improvement (it reacts to the sweep sooner with a tighter stop) - or it is fitted to
  2026. Only 1m history for 2021-25 can separate these.
- **Unverified:** the 90-second no-chase rule is read from engine/live.py, not from PC logs; whether Nov 30 02:10 was LIT or ATLAS MACD;
  how far back NinjaTrader serves NQ 1m (DATA_REQUEST.md section 4).
- **Math:** the slump chances are iid draws from each reference period (trade order ignored); the month DDs resample sessions.

## Next

1. Get NQ 1-minute history for 2021-25 (History Guardian BarsRequest, or the owner's one export step in `DATA_REQUEST.md`), then
   `python -X utf8 tools/nt_hist_1m.py all`: convert, 5 checks, both runs, the fixed verdict.
2. tools/strategy_health.py reads `lines.json` (schema above); rerun `tools/aegis_lit_ledger.py` after each LIT trade. Tag PC fills
   by strategy in the trades export (live_board trade_log) so the ledger needs no guessing.
3. ARGUS: restart a stopped or frozen bot fast (outages are ~95% of the measured gap cost); log each FEED STALE start and clear time so
   the blip cost stops being a range.
4. Record a 5m-only shadow of every live LIT signal (part of the R04 health monitor) so 1m vs 5m can be compared live.
