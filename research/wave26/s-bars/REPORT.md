# Different bars: does ATLAS do better on Renko, range, volume, tick or Heikin-Ashi charts?

**No.** Not one of 62 tested pairs (7 chart types x ATLAS and five near misses) passed the marks set before the run. Luck alone would
give something as good as the best of all 152 variants 90% of the time (White reality check, p 0.90). Nothing changes live. No yes / no card.

**The useful find:** ATLAS leans on the exact 5-minute clock. Start the same 5-minute candles 1 to 4 minutes later and its 2026 test profit falls from
$30,900 to between $9,500 and $17,300. Rules nobody tuned barely move. A fair guess for ATLAS is about 40% of its 2026 test number, not all of it.

All money: $250 risk a trade in whole micros, $1.90 a micro + 1 tick on market fills, simulated, one position at a time, at most 2 trades a day. This is not
the live account's size rule.

## 1. ATLAS (all three rules together) on each chart

| chart | bars a day | 2021-25 net | 2026 Jan-Jun | 2026 Jul-Oct 16 | Oct 17-Dec 17 | ES (Apr 2025 on) |
|---|---|---|---|---|---|---|
| **5-minute clock (today)** | 274 | **+$17,224** (PF 1.12) | **+$20,567** | **+$4,884** | **+$4,904** | -$854 |
| 10-minute clock | 137 | -$12,937 | +$332 | +$366 | -$1,924 | +$649 |
| 15-minute clock | 91 | -$20,170 | +$2,796 | +$769 | -$371 | +$3,773 |
| Heikin-Ashi | 274 | +$12,970 | +$736 | +$682 | -$521 | +$14,255 |
| volume | 85 | -$130 | +$6,134 | +$1,808 | +$215 | -$7,268 |
| tick proxy | 102 | -$6,360 | +$329 | -$566 | +$134 | -$13,735 |
| range | 138 | +$3,755 | +$4,972 | +$2,266 | +$1,604 | -$10,368 |
| Renko | 138 | -$6,637 | +$406 | +$556 | +$517 | -$11,632 |

ATLAS on ES loses a little even on its own 5-minute clock.

## 2. The five near misses
None passed. The closest was the IB extension on volume bars: +$14,711 against +$13,242 on the clock in 2021-25, but slightly worse in 2026 Jan-Jun.
ACD A and the IB extension make about the same on most charts, because the bar only decides the minute of the entry. AMD and Turtle swing more, with no pattern.

## 3. Same 5-minute candles, started later (2026, from 1-minute data)

| | :00 (today) | :01 | :02 | :03 | :04 | average of the four |
|---|---|---|---|---|---|---|
| **ATLAS together** | **$30,910** | $9,463 | $10,893 | $15,468 | $17,278 | **$13,276** (43%) |
| S/R | $7,340 | -$3,757 | -$535 | $171 | $2,474 | -$412 |
| MACD | $11,648 | $7,401 | $2,161 | $756 | $13,915 | $6,058 |
| EMA | $14,354 | $4,582 | $9,576 | $12,280 | $7,232 | $8,418 |
| AMD (never tuned) | $4,835 | $5,203 | $3,220 | $3,526 | $3,992 | $3,985 |
| ACD A (never tuned) | $2,623 | $3,114 | $1,822 | $4,207 | $4,667 | $3,453 |
| ACD C (never tuned) | $3,167 | $2,508 | $2,410 | $2,982 | $1,508 | $2,352 |
| IB extension (never tuned) | $6,308 | $6,271 | $5,963 | $5,889 | $6,251 | $6,094 |

- The real clock also beat all 100 charts that close at random every 5 minutes on average (their mean: $7,369).
- **Seen against unseen weeks.** Until Oct 16, the last day ATLAS was chosen on, the real clock made $2,738 a month and the shifted ones $857. On the unseen weeks after,
  $2,447 against $2,506: the lead was gone. That is what fitting looks like. It is only 28 trades, so it is a strong hint, not proof.
- The good side: every shifted clock still made money in 2026, before and after Oct 16. In 2026 something real may be left, but much smaller.

## 4. Shaking the candles a little, all years (30 random tries each)

| net $, median of 30 | 2021-25 | 2026 |
|---|---|---|
| ATLAS, real candles | $17,224 | $30,355 |
| every price nudged up to 1 tick | $17,056 | $29,324 |
| every price nudged up to 4 ticks | $11,852 | $27,689 |
| 5% of candles glued to the next | $5,355 | $25,118 |
| 10% of candles glued to the next | **-$1,595** | $20,323 |
| IB extension, 10% glued (yardstick) | $13,044 of $13,242 | $6,444 of $6,518 |

Small feed differences between TradingView and NinjaTrader should not hurt ATLAS. A different way of cutting time does.

## 5. What it means for a 25K account (ATLAS, $250 risk, started on every session)

| | eval passed (+$1,500) | first payout level (+$1,350) |
|---|---|---|
| 2026, real clock | 85% | 85% |
| 2026, shifted clocks | 33%, 37%, 48%, 70% | 34%, 43%, 50%, 70% |
| 2021-25, real clock | 30% | 31% |
| 2021-25, best other chart (Heikin-Ashi) | 33% | 35% |

Starts overlap, so these are not independent tries. The 50% best-day rule and the daily pause are left out.

## 6. One idea it raised, also tested: "only take trades that most shaken charts agree on"
Fails for ATLAS together: 2021-25 rises from $17,224 to $20,124, but 2026 Jan-Jun falls from $20,567 to $18,016, and dropping trades at random does as well (p 0.23).
The EMA rule alone improved in all three NQ periods (2021-25: $5,524 to $11,454; p 0.007, about 0.03 after counting the four tries), but on ES the filter made it
worse in 2026 Jan-Jun (-$1,201 to -$4,237), so it fails its marks. Worth watching on paper, not worth trading.

## What this cannot tell
- 1-minute data exists for 2026 only, so the shifted clock cannot be checked on 2021-25. Section 4 is the nearest check there.
- Shifted candles straddle 09:30 and other round times, which can cost ATLAS some honest information. So 43% is an estimate, not a law.
- Range, volume and tick bars built from 5-minute data are coarser than real ones; we have no tick count. The finer 2026 versions from 1-minute data did worse:
  -$6,355 to +$1,492 for ATLAS, against $30,910.
- Gluing candles also slows the chart slightly.
- Turtle here is the multi-day form no MFFU account allows; it was tested for the bar question only.

## Trust checks
My detector equals the repo's own ATLAS generator trade for trade: 1,423 of 1,423 on NQ, 474 of 474 on ES (`parity.json`). A bar counts only after its last
source candle closed; a test cuts the data mid-day and proves no earlier bar changes. 228 variants and looks in all, every rule written down first (`PREREG.md` + addenda A-D).

Re-run: `cd research/wave26/s-bars`, then `python -X utf8 run.py` with `parity`, `charts NQ`, `charts ES`, `chop 100`, `one`, `phase 100`, `starts`,
`shake NQ 30 0-3`, `shake NQ 30 4-6`, `shake ES 30 1-1`, `score` (about 10 minutes in all).
