---
title: K8 on its most profitable conditions (2026-12-07): the live set already is; nothing narrower won in both halves
family: kalshi
date: 2026-12-07
status: 66 variants in 7 families, chosen on Aug 3-Oct 2, checked on Oct 5-Dec 4 (+ forward Nov 19-Dec 4): 0 win. Bot unchanged.
---

# K8: which conditions make the most money? (night-kalshi9, owner 2026-12-07: "get Kalshi running on our most profitable conditions")

## In plain words
- **Where K8 is today:** PAPER, never live (no Kalshi key saved on the PC; the PC card says paper). Paper on the PC since Nov 19
  ($2.50 rows from Nov 20): **26 bets, 65% won, +$16.62**; last week (Nov 30-Dec 4) -$3.40; 4 of the last 10 won.
  Kalshi's public tape for the same days (Nov 19-Dec 4, 3 live legs, $2.50): 32 bets, 66% won, **+$18.93** (+$0.59 a bet).
- **Best conditions:** the live set (gold DOWN 05:15, gold UP + silver UP 16:45, ask up to 70c, every weekday) is already the
  best proven set. Every narrower set or extra leg chosen on the older half made LESS money on the newer half.
- **So the bot is not changed.** Live stays the owner's step (key + phrase on the phone page), at $2.50.

## Live set ($2.50 a bet, +20 s walk, exact fees, 3 a day)
| Period | Bets (a week) | Won | $ a bet | $ a month at $2.50 ($15) | Worst losing streak | Max drawdown $2.50 ($15) |
|---|---|---|---|---|---|---|
| PICK Aug 3-Oct 2 | 131 (14.6) | 70% | +$0.74 | +$47 (+$252) | 4 | -$12.18 (-$66.72) |
| CHECK Oct 5-Dec 4 | 131 (14.6) | 76% | +$1.01 | +$64 (+$393) | 5 | -$15.09 (-$98.66) |
| FORWARD Nov 19-Dec 4 (nobody chose on it) | 32 (12.4) | 66% | +$0.59 | +$32 (+$216) | 3 | -$7.27 (-$46.15) |
| All Aug 3-Dec 4 | 262 (14.6) | 72.5% | +$0.88 | +$55 (+$323) | 5 | -$15.09 (-$98.66) |
$15 a bet does not fit the $55 bankroll stops (week stop $13.75); it is shown only for the owner's later ladder.

## Families (choice made on PICK only; rule fixed in research/kalshi_k8_cond/PREREG.md)
| Family | Variants | Chosen on PICK | PICK $ (live set $96.59) | CHECK $ (live set $132.72) | FORWARD $ (live set $18.93) | Verdict |
|---|---|---|---|---|---|---|
| Leg sets (5 executor legs) | 30 | gold 05:15 + silver 05:15 + silver 16:00 + silver 16:45 | +$141.37 | +$65.32 | -$6.33 | fails (silver 05:15 collapsed: 51% won CHECK, 33% FORWARD) |
| Weekday | 20 | skip Fridays | +$101.46 | +$120.18 | +$18.17 | fails (Fridays made money in CHECK) |
| Price band (ask at +20 s) | 6 | ask <= 65c | +$95.71 | | | no variant beat the live set on PICK |
| Volatility (24 h, terciles) | 2 | skip top third | +$62.73 | | | no (and Nov-Dec vol is above every Aug-Sep level) |
| Trend (24 h / 5 days, with / against our side) | 4 | skip 5-day trend against | +$49.48 | | | no (every trend filter halves the $) |
| Calendar (holiday-adjacent, month ends, bond holidays) | 3 | skip bond-only holidays | +$96.59 | | | no |
| Correlated pair (cheaper of gold/silver 16:45) | 1 | | +$66.41 | | | no |

Per leg on its own (PICK / CHECK / FORWARD $ at $2.50): gold 05:15 +15.5 / +19.7 / -1.9; silver 05:15 +19.6 / -2.9 / -10.2;
silver 16:00 +25.7 / +8.4 / +3.8; gold 16:45 +10.6 / +26.6 / +14.7; silver 16:45 +20.4 / +17.7 / +6.1. Silver 05:15 stays paper.
Adding silver 16:00 to the live set (3-a-day cap) was +$17 on PICK but -$10 on CHECK: not proven.

**One honest near-miss (NOT wired):** dropping gold 05:15 on Fridays was better in both halves (+$4.62 / +$4.59) and forward
(+$7.42): that bet won 8 of 18 Fridays. It was not the PICK winner (skip all Fridays beat it by $0.25), it is one of 15 leg x day
cells, and shuffling weekdays finds such a cell 7% of the time by luck. Worth about +$2 a month at $2.50. Re-check in January.

## Files
research/kalshi_k8_cond/ (PREREG.md, fetch.py, study.py, result.json, RESULT.md = every variant, data/ = tape to Dec 4 + market lists).
