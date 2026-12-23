# Foundry wave 3 lane s-overnight (night-1223-s-overnight): the Globex session - PRE-REGISTRATION

Written and committed ALONE before any run (its commit hash is the proof). research/foundry/WAVE_BRIEF.md + WAVE2_BRIEF.md apply
(no trade-count rule, any hold time, STRONG / WATCH / FAIL tiers, $ in every row). Paper research only; no engine / live_model /
sizing / server / arming file is touched. Nothing below changes after a result is seen.

## 1. Already tested on this data: NOT re-run (cited, not counted)
Checked 2026-12-23: docs/TESTED_AND_REJECTED.md, `tools/mnemosyne.py search`, research/foundry/*/PREREG.md (ict, orb, auction,
calendar, s-calendar2, s-atlasx, s-volbreak), research/handoff/2026-12-07/quant/meanrev.md. The PC's 1-minute 2021-25 history is
not here yet (H.span_1m = "2026-only"), so no "re-test on new data" applies today.

| Idea the lead listed | Already tested where | Result |
|---|---|---|
| Asia range breakout at the London open | foundry ORB (54fe96c06): Asia box 19:00-03:00 -> London break 03-07, 1x box target; ORB London 03:00-03:30 break | PF 0.96 / 0.81 / 1.07 / 1.20; London ORB -$10.8k 2021-25. REJECTED |
| Asia range fade at the London open | foundry ICT (7bd18bf6): London killzone reversal (Asia H/L raid 02-05 + MSS); Power of Three / AMD (closest, DSR 0.50) | REJECTED |
| London move faded at the NY open | new-strategy hunt 11-17 (London 02:00 -> 09:30 extension fade); ICT NY AM reversal of the London H/L | lose Jul-Oct. REJECTED |
| Overnight high / low as RTH reversal levels | edge hunt A 11-22 (ON high/low sweep fade); LIT-type sweeps of ON pools | REJECTED |
| Overnight inventory correction (one-sided night -> fade to prior close) | foundry auction ONI (98a17de7); factory overnight_inventory_fade 11-30 | PF 0.58 Jul-Oct. REJECTED |
| Dalton open types unconditional (Open-Drive, Open-Test-Drive, Open-Rejection-Reverse) | foundry auction OD / OTD / ORR; day-1215 AMT | OD 2026H1 PF 1.13, ES -$1.8k. FAIL |
| Gap fade by ATR size bucket (0.1-0.5 and 0.5-1.0 ATR to prior close) | 12-07 meanrev GAP_A / GAP_B; popular-classic 11-23 gap fill; edge2 gap fade; G1 gap fade + failed first 30 min (paper lead 11-2x) | REJECTED |
| Connors & Raschke ADX Gapper; Monday / Sunday weekend gaps | foundry trend N2; factory 11-30; factory round 3 | REJECTED |
| Overnight drift 18:00 -> 09:30; night after a down day | 12-07 ON_A / ON_B; foundry calendar C4 | REJECTED |
| Gao et al. overnight + first 30 min -> last 30 min | wave 2 s-momentum; 12-15 regime trend IMOM | REJECTED |

## 2. New tests (not in any list above)
Common to all: NQ 5m, 1 micro through tools/quant/harness.py `simulate` ($1.90 a round trip + 1 tick every fill, roll seams
respected), scaled to $250 risk a trade (trade $ = R x $250, R = 1-micro $ / 1-micro risk at the stop; size follows the stop).
Definitions (all known before the entry): ATR = ATR14 of the RTH daily true range, known at the prior close. PC = prior RTH close
(15:55 bar close). PDH / PDL = prior RTH high / low. Gap = 09:30 open - PC. ON range = trading day D's bars from 18:00 (D-1) to
the 09:25 bar (ONH / ONL). London = 03:00 - 09:25 bars of day D. Flat at the 16:00 bar open (= 15:55 close) unless a target or
stop hits first; one trade a day per rule; Monday-Friday trading days. All trades are inside RTH 09:30-15:55 -> fits every MFFU
account (no overnight, no weekend). Where a source gives no stop, the stop is 1 tick beyond the setup's extreme as written.
Stop-entry rules (O6): the harness has market / limit entries only, so the fill = the open of the bar AFTER the first bar that
trades through the trigger (a 5-minute late fill, a cost against the rule, said now).

| id | Source | Rule (pre-registered set) | Neighbours (sensitivity only) |
|---|---|---|---|
| O1 London continuation into NY | Kathy Lien, "Day Trading and Swing Trading the Currency Market" (2008): the London session sets the day's direction and New York extends it | London move M = 09:25 close - 03:00 open. M >= +0.25 ATR -> LONG at the 09:30 open; M <= -0.25 ATR -> SHORT. Stop 1 tick beyond the London low (long) / high (short). No target, flat 15:55 | threshold 0.15 / 0.35 ATR |
| O2 Full gap and go | Scott Andrews, "Understanding Gaps" (2008) and Peter Reznicek (ShadowTrader) gap rules: a full gap (open outside the prior day's range) not filled early tends not to fill | Open > PDH (gap up) or < PDL. At 10:00 (09:30-09:55 bars): gap still unfilled (30-min low > PC for up) AND the 09:55 close still beyond PDH (PDL) -> go WITH the gap at the 10:00 open. Stop 1 tick beyond the 09:30-10:00 range on the far side. No target, flat 15:55 | check at 09:45 / 10:30 (range and close up to then) |
| O3 Partial gap fill | Reznicek / Andrews gap statistics: a partial gap (open inside the prior day's range) fills to the prior close more often than not | Open inside [PDL, PDH] and abs(gap) >= 0.10 ATR -> FADE at the 09:30 open. Target = PC. Stop = the gap size beyond the entry (1:1). Flat 15:55 if neither | min gap 0.05 / 0.20 ATR |
| O4 Overnight -> intraday reversal | Branch & Ma 2012 "Overnight return, the invisible hand behind intraday returns?" (negative overnight / intraday autocorrelation); Lou, Polk & Skouras 2019 JFE "A tug of war" | Overnight return = 09:30 open - PC. > 0 -> SHORT at 09:30; < 0 -> LONG. Stop 1 tick beyond the ONH (short) / ONL (long). No target, flat 15:55. Main threshold 0 (any sign: the paper's form) | min abs(gap) 0.10 / 0.20 ATR (both one step up: 0 has no step down) |
| O5 Opening drive vs opening fade after a large overnight move | Dalton, Jones & Dalton "Mind Over Markets" (open types: Open-Drive vs Open-Rejection-Reverse) applied to the day after a large overnight move | abs(gap) >= 0.50 ATR. At 10:00: if the 09:55 close is beyond the 09:30 open in the gap's direction = drive -> go WITH the gap; if beyond it against the gap = fade -> go AGAINST the gap. Enter at the 10:00 open. Stop 1 tick beyond the 09:30-10:00 range on the far side. No target, flat 15:55 | large = 0.40 / 0.60 ATR |
| O6 Oops! | Larry Williams, "Long-Term Secrets to Short-Term Trading" (1999): open gaps beyond yesterday's extreme, buy (sell) stop back at yesterday's low (high), exit at the close | Open < PDL -> buy stop at PDL + 1 tick; open > PDH -> sell stop at PDH - 1 tick; trigger valid 09:30-15:30. Stop 1 tick beyond the RTH extreme so far at the trigger bar. No target, flat 15:55 | gap beyond PDH / PDL >= 0.10 / 0.20 ATR (main 0 = any; both one step up) |
| O7 ON extreme as the NY target | ShadowTrader / Andrews overnight-range statistics (RTH revisits an overnight extreme on most days; resting orders sit beyond ONH / ONL) | At 10:00, if neither ONH nor ONL has been traded in 09:30-09:55 and the 09:55 close is inside the ON range: go toward the NEARER ON extreme at the 10:00 open. Target = that extreme. Stop 1 tick beyond the 09:30-10:00 range on the far side. Flat 15:55 | decision at 09:45 / 10:30 |

Second look (counted): each main rule's same signals on NQ 1m bars (H.simulate_1m; 1m data covers 2025-12-28 on only, so this
shows 2026H1 / Jul-Oct / fresh, never 2021-25). The 1m run never changes a verdict; it is shown.

Variant count: 7 rules x 3 (main + 2 neighbours) on NQ 5m = 21, + 7 main on ES 5m = 28, + 7 main on NQ 1m = **35 variants**.
DSR uses n = 35.

## 3. Verdict (pre-registered set only; the foundry re-checks)
- STRONG: net > 0 and PF >= 1.15 in every H.PERIODS period (2021-10..2025-12, 2026H1, 2026 Jul1-Oct16, FRESH Oct17-Dec17);
  H.placebo direction AND time p < 0.05 (200 each); deflated Sharpe >= 0.95 (n = 35); ES same rules net > 0 over 2021-25
  (ES 5m starts 2025-04-14: 2025 Apr-Dec only, said plainly); both neighbours net > 0 in 2021-25; no calendar month > 40% of net.
- WATCH: net > 0 in every period, PF >= 1.10 over 2021-25 and over 2026 combined, raw placebo p < 0.10 (side or time), both
  neighbours net > 0 in 2021-25.
- else FAIL -> dated line in docs/TESTED_AND_REJECTED.md.
- Shown for every rule: trades/week, PF, net $, $/month at $250 risk, max DD $, Builder 50K (+$3,000, $2,000 EOD trailing, $1,000
  soft day loss) and Builder 25K (+$1,500, $1,000, $600) eval pass % and median days (tools/quant/events_study.eval_sim, start every
  day), owner prices 50K $91.80 / 25K $63 / $43 / Rapid 25K $97.20, correlation with live LIT / ATLAS days, prop_note.

## 4. Output and re-run
research/foundry/s-overnight/run.py -> results.json (wave schema), results.md, RESULT.md, trades_<id>_<sym>.csv.
Re-run (when the PC's 1-minute 2021-25 history lands, the 1m second look covers 2021-25 automatically through H.load_bars "1m"):
`python -X utf8 research/foundry/s-overnight/run.py`
