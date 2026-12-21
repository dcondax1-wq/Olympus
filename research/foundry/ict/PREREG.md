# PREREG: ICT / smart-money liquidity models, 5m now + 1m now (2026) + 1m 2021-25 when it lands

Lane day-1221-f-ict, Strategy Foundry wave (research/foundry/WAVE_BRIEF.md). Written 2026-12-21 BEFORE any run of this lane.
Paper research only. No rule or parameter below changes after a result is seen. The commit of this file alone is the proof.

## Already tested (checked `tools/mnemosyne.py search` + docs/TESTED_AND_REJECTED.md) and why this is a RE-TEST ON NEW DATA
- 2026-11-20 ICT ATM + SMT + Judas (5m): 0 pass. 2026-11-23 popular ICT (Silver Bullet, Judas, Asia sweep, London breakout,
  PDH/PDL sweep, NY open FVG, PO3, ICT 2022, Turtle Soup, Unicorn; 5m, 2R): 0 of 10. 2026-11-25 ICT lab 1 + 2 (SB 03/10/14,
  Judas, PO3, SMT, killzones, OTE, Turtle Soup, Unicorn...; 5m): 0 standalones. 2026-12-21 textbook LIT (fieldguide, 5 variants): 0.
- Every one of those ran on **5-minute bars only**. These models are taught on 1-minute (ICT: "1m FVG", "1m MSS"; LIT's own
  edge is mostly its 1m entry, fieldguide item 7). The 1-minute history 2021-25 (data/nt_hist -> data/ltf/NQNT_1m.csv) is the
  material change, so each model is **re-tested on new data**: the 1m version is the one that matters. The 5m version is run
  again on the full 2021-26 window under THIS gauntlet (fresh window Oct 17-Dec 17, ES, neighbours, DSR), as the baseline.
- Not re-run: Unicorn, IFVG, breaker, OTE, IPDA, macros, Quarterly Theory (lab 1/2 tested them; no 1m-specific claim).

## Data
- 5m: TradingView NQ1! `data/NQ_5m.csv` 2021-10-18..2026-12-17 (harness H.PERIODS) and ES1! `data/ES_5m.csv` (2025-04-14 on).
- 1m now: `data/NQ_1m.csv` (2025-12-28..2026-12-18, same back-adjustment as NQ_5m, checked: identical prices at equal stamps).
- 1m later: `data/ltf/NQNT_1m.csv` (tools/nt_hist_1m.py build, 2021-12..2025-12) + data/NQ_1m.csv joined. ES 1m does not
  exist and is not in the export: the SMT 1m version is registered but NOT runnable until an ES 1m file exists.
- Clock = ET. Trading day = 18:00 -> 17:00. Every bar-based rule runs on the version's own bar size (5m or 1m); every time
  window and every "within N minutes" is in CLOCK minutes, so the 5m and 1m versions are the same rule.

## Common definitions (all strategies)
- **Swing (fractal n)**: bar k high > highs of the n bars before and n bars after (swing high; mirror low). Known only at the
  close of bar k+n (no look-ahead). Main n = 2 (smallest common fractal) unless the strategy says otherwise.
- **FVG**: bullish when low[k] > high[k-2] (zone high[k-2]..low[k]); bearish when high[k] < low[k-2]. Proximal edge = low[k]
  (bull) / high[k] (bear). Known at the close of bar k.
- **Sweep of a level L (buy-side)**: a bar's high > L by >= 1 tick. Mirror for sell-side.
- **MSS** (market structure shift, short after a buy-side sweep): a bar CLOSES below the most recent confirmed swing low that
  formed before the sweep extreme bar. Mirror for longs.
- **Entry**: "market" = the open of the first bar after the signal bar's close. "FVG limit" = limit at the FVG proximal edge,
  placed at the close of the FVG bar, valid 60 minutes (unless stated), first touch fills.
- **Stop**: 1 tick beyond the setup extreme (the sweep extreme, or as stated). **Target: 2R** for every model (ICT/SMC teach a
  discretionary "draw on liquidity" with a 1:2 minimum; no source gives a mechanical target; the brief's rule 5: one target).
  No breakeven, no partials, no trail. Flat at 15:55 ET. One trade per strategy per trading day (the first valid signal).
- **Size**: $250 risk per trade, micros = 250 / (stop distance pts x $2) (fractional micros for $ figures, capped at 40
  micros = the Builder max); a setup with stop > 125 pts (< 1 micro) is skipped. Sizing distance = limit price (limit) or the
  signal bar close (market) to the stop.
- **Costs**: tools/quant/harness.simulate: $1.90 per micro round trip + 1 tick slippage every fill. Stop checked before target
  inside one bar; on a limit's fill bar only the stop. Never across a roll seam. 1m runs use the same simulate() on 1m arrays.

## The 10 strategies (main parameter set; neighbours = the one main parameter one step down / up)
| id | name | public source | exact rules | main param (neighbours) |
|---|---|---|---|---|
| S1 | ICT Silver Bullet, NY AM | ICT (M. J. Huddleston), "The ICT Silver Bullet" (YouTube/X, 2023): 10:00-11:00 NY window, after liquidity is taken, first FVG, enter on its retrace | Liquidity = confirmed swings formed 08:30 -> bar. Between 10:00 and 11:00 a bar sweeps such a swing high (low); then the first bearish (bullish) FVG whose third bar closes after the sweep and by 11:00; FVG limit valid until 11:00; stop beyond the highest high (lowest low) since the sweep, at placing | fractal n = 2 (1, 3) |
| S2 | ICT 2022 Mentorship model | ICT Mentorship 2022 (YouTube, episodes 2-12): killzone, raid on buy/sell-side liquidity, displacement + MSS leaving an FVG, enter at the FVG, stop above the raid high | Windows London 02:00-05:00 and NY 08:30-11:00 (sweep bar inside). Sweep of the latest confirmed swing high (low); MSS within 60 min of the sweep; an FVG of the MSS direction formed between the sweep bar and the MSS bar (newest one); FVG limit valid 60 min after the MSS; stop beyond the sweep extreme | fractal n = 2 (1, 3) |
| S3 | Judas swing at the NY open | ICT Mentorship 2016-17 "Judas Swing" (false move off the session open, then the real move through the opening price); NY index version uses the 09:30 open | Pre-open range = 08:30-09:30 high/low; O = 09:30 open. From 09:30 to the deadline: price takes the pre-open high, then a bar CLOSES below O -> short at market; stop beyond the high since 09:30. Mirror long. First side to complete | deadline 10:00 (09:45, 10:15) |
| S4 | Power of Three / AMD | ICT "Power of Three" (daily candle open-manipulation-distribution); AMD session form: Asia accumulates, London manipulates, NY distributes | Asia range 20:00-00:00, M = 00:00 open. London 02:00-05:00 takes exactly one side of the Asia range (both or none = no trade). NY 08:30 -> deadline: first bar that CLOSES on the far side of M (London took the low -> close above M -> long) -> market; stop beyond the London manipulation extreme (02:00-05:00 low / high) | entry deadline 11:00 (10:30, 11:30) |
| S5 | London killzone reversal | ICT killzones (London open 02:00-05:00 NY time): the London open raids the Asia high/low and reverses | Asia range 20:00-00:00. 02:00-05:00: sweep of the Asia high (low), then MSS (fractal n) within 60 min -> market; stop beyond the sweep extreme | fractal n = 2 (1, 3) |
| S6 | SMT divergence NQ vs ES | ICT "SMT divergence" (correlated indices fail to confirm each other at a swing; ES vs NQ) | Killzones 02:00-05:00, 08:30-11:00. Reference = each market's killzone high (low) so far. NQ trades above its reference while ES at the same bar does NOT exceed its own (or the mirror, ES above / NQ not): bearish SMT on the market that swept. Confirmation = an NQ close back below the NQ reference within the window -> NQ short at market; stop beyond the NQ extreme since the SMT bar | confirm within 30 min (15, 60) |
| S7 | CISD after a key-level sweep | ICT 2023-24 lectures "Change in State of Delivery": after a raid, a close beyond the OPEN of the candle series that delivered price into the raid | Key levels = PDH/PDL (prior trading day), Asia high/low (20:00-00:00), London high/low (02:00-05:00, NY window only). Windows 02:00-05:00 (PDH/PDL, Asia) and 08:30-11:00 (all). Sweep of a key high; delivery series = the consecutive up-close bars ending at or just before the sweep extreme bar; CISD = a bar closes below the OPEN of the first bar of that series, within N min of the sweep -> short at market; stop beyond the extreme | N = 30 min (15, 60) |
| S8 | Turtle Soup (original) | L. B. Raschke & L. Connors, "Street Smarts" (1995), "Turtle Soup": prior 20-day low made >= 4 sessions earlier; today trades below it; buy stop at that prior 20-day low; stop 1 tick under today's low | Daily lookback from the 5m/1m bars (RTH 09:30-16:00 highs/lows of the prior 20 sessions). 09:30-15:00: after price trades below the 20-day low (set >= 4 sessions ago), a buy-stop entry when price trades back up to it (fill at max(level, bar open) + slippage); stop 1 tick below the day's low at entry; 2R. Mirror for highs | lookback 20 (15, 25) |
| S9 | ICT Turtle Soup at PDH/PDL | ICT Mentorship ("Turtle Soup" = false break of an old high/low; prior day high/low as the liquidity) | Prior trading day high/low. 08:30-12:00: a bar sweeps the PDH; within N min a bar CLOSES back below the PDH -> short at market; stop beyond the high since the sweep. Mirror | N = 30 min (15, 60) |
| S10 | NY AM session reversal | ICT Mentorship 2022 / "London high/low raid" NY reversal profile: NY AM (09:30-11:00) runs London's high or low, shifts structure and reverses | London high/low = 02:00-05:00. 09:30-11:00: sweep of the London high (low); MSS (fractal n) within 60 min -> market; stop beyond the sweep extreme | fractal n = 2 (1, 3) |

## Runs and variant count
- 5m NQ 2021-10..2026-12-17: 10 strategies x 3 (main + 2 neighbours) = 30. ES 5m (main only) is the second-market check.
- 1m NQ 2026 (Jan 1 .. Dec 17): 10 x 3 = 30 registered (S6 x3 not runnable: no ES 1m). **Variant count = 60** (DSR uses 60).
- 1m NQ 2021-25: the same 30 1m variants re-run when data/ltf/NQNT_1m.csv exists (no new variants, no change).

## Numbers per variant (brief schema)
Per H.PERIODS: trades, per week, PF, net $, $/month, max DD, win %. ES 2021-25 (= 2025-04..2025-12 data) net. Placebo
(harness.placebo direction + time, 200 draws; for 1m the same code on 1m arrays), deflated Sharpe (n=60), max month share of
total profit, correlation with live LIT/ATLAS days (H.corr_with_current), evals at $250 fixed risk: Builder 50K ($3,000 target,
$2,000 EOD trailing locked at $50,100, $1,000 soft daily, 40 micros) and 25K ($1,500, $1,000 EOD trailing locked at $25,100,
$600 soft daily), a fresh eval started at every session of 2021-10..2026-12, pass % within 60 sessions, median trading days to
pass, $ per pass at $91.80 / $63.

## Verdict (fixed now)
SURVIVOR only if the 5m OR the 1m version passes the whole gauntlet of the brief (net > 0 and PF >= 1.15 in every period,
placebo p < 0.05 both, DSR >= 0.95 at n=60, ES 2021-25 net > 0, both neighbours net > 0 in 2021-25, no month > 40% of profit,
2-4 trades/week). The 1m version cannot pass before the 2021-25 1m data exists: if it already fails a 2026 period it is FAIL;
otherwise it is PENDING-1M (not a survivor). A 2-4 trades/week miss with every other gate passed = "add-on / filter candidate".
