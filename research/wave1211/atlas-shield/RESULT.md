# atlas-shield (WAVE 1211): PARTIAL. The switch version is nearly free insurance; the always-on version is too expensive.
1. **Always-on shield** (skip ADX-chop, skip fading an accepted break-and-retest, London EMA only 03:00-03:59): the fleet pays **~$490 a month in good markets** (Jan-Jun-like $5,302 -> $4,813; Jul-Oct-like $2,975 -> $2,487) to lift a 2021-25-like ATLAS market from **$775 to $1,439 a month** and halve blow-ups (7.9 -> 3.9 per 6 months). After the hindsight discount it is worth ~$180 of that $664. **Not worth it.**
2. **Switch SW1** (the shield turns on only when ATLAS's own last 40 trades sum below -1.58R, about -$470, and turns off at 0R): it **passed all 6 pre-registered gates**. It **cost $0 in 2026**: it fired on 25 sessions in Jan 2026, and those skips made +$2,595. It never fired Jul-Dec. In a 2021-25-like market it lifts the fleet **$775 -> $1,114 a month**, and blow-ups go 7.9 -> 5.6 per 6 months.
3. ATLAS alone at $500 a trade, backtest cost: 2021-25 **-$77,290 -> -$11,177** with SW1 (better than today in all 5 years, 2021 tied). At the measured +4.9 ticks: +$5,294 -> +$40,382.
4. **Hindsight discount:** all 3 rules were picked tonight after looking at 2021-25. About half of SW1's 2021-25 saving is just "trading less": random skips of the same count save $31,598 of its $66,113. Planning number after a further 50% haircut: **about +$90 a month for the fleet in a bad market, ~$0 in a good one.** Most of the edge sits in 2022. It is a cheap, small policy, not a fix for ATLAS.
5. Owner yes/no (below): run SW1 as a paper shadow now, and go live only with your phrase. No live file changed.

Pre-registered: `DESIGN.md` (commit 9f4f33d1, before any number). Code: `shield.py` (a+b), `fleet_shield.py` (c, AEGIS `fleet_sim.py`
imported unchanged), `posthoc.py` (labelled post-hoc). Outputs: `results.json`, `fleet.json`, `posthoc.json`, `flags.csv`
(per-trade rule flags, no prices), `switch_days.csv`. Data: NQ1! TradingView futures to 2026-12-03 (fleet stream to 2026-10-16),
VIX daily. ATLAS = 3 live members, identity-checked (0 mismatches), $500 a trade in micros (25K eval = half size, same R).
Costs: **bt** = engine ATLAS cost (12 ticks in / 10 out + $1.90); **meas** = +4.9 ticks in / +1 out + $1.90.

## The owner question (one paragraph)
ATLAS has a known weak spot: in a 2021-25-like market it loses money and drags the 5-account fleet from ~$2,975 to ~$775 a month.
You can buy insurance two ways. **Always on:** pay about **$490 a month in good markets to avoid about -$660 a month in bad ones**
($180 after discounting for hindsight). No. **Switch (SW1):** the shield turns on only after ATLAS's last 40 trades are down
1.58R (about $470) and turns off when they're back to even. In 2026 it would have cost you **$0 a month** (it fired once, in January,
and helped by $2,595). In a 2021-25-like market it is worth **+$339 a month** and about 2 fewer blown accounts per 6 months (about
+$90 a month if you only trust the part that beats random skipping). Do you want SW1 logged as a paper shadow now (what it would
have skipped, on the health page), and switched on live only with your own phrase after 2 weeks of shadow?

## (a) Always-on, ATLAS book alone ($500 a trade). Net $ and delta vs today
| rule | cost | 2026 H1 (premium) | 2026 H2 (Jul-Dec 3) | 2021-25 | trades/wk H1 / H2 / 21-25 | PF H1 / H2 / 21-25 |
|---|---|---|---|---|---|---|
| today | bt | $46,963 ($7,705/mo, DD -$3,064) | $20,414 ($3,828/mo, DD -$5,367) | -$77,290 (-$1,514/mo, DD -$94,660) | 4.61 / 3.66 / 5.67 | 2.58 / 1.98 / 0.83 |
| today | meas | $51,844 | $23,335 | +$5,294 | | 3.02 / 2.26 / 1.01 |
| R1 ADX chop (<20; MACD <18) | bt | -$16,801 | +$3,883 | +$73,630 | 2.97 / 2.46 / 3.81 | 2.55 / 3.11 / 0.99 |
| R2 V09 break-and-retest | bt | -$1,269 | +$312 | +$21,281 | 4.18 / 3.30 / 5.23 | 2.71 / 2.13 / 0.87 |
| R3 EMA 03h only | bt | **+$4,684** | -$5,117 | +$70,677 | 3.32 / 2.54 / 4.02 | 3.75 / 2.01 / 0.98 |
| **SH all three** | bt | **-$14,544 (-$2,386/mo)** | -$3,638 | **+$115,929** -> +$38,639 | 2.07 / 1.52 / 2.55 | 3.90 / 3.07 / 1.19 |
| SH | meas | -$17,607 | -$5,356 | +$65,204 -> +$70,499 | | 4.49 / 3.48 / 1.40 |
Note: R3 does not cost Jan-Jun (the 03:00 hour made the money), but it costs Jul-Dec. Reference F09 (ADX<20 all) reproduces
filters-trend to the dollar ($27,632 / $24,557 / -$287).

Year by year, bt (today -> SH): 2021 $5,354 -> $8,365 · 2022 -$21,902 -> +$23,335 · 2023 -$19,896 -> -$3,887 · 2024 -$36,065 -> -$1,988
· 2025 -$4,780 -> +$12,814 · 2026 H1 $46,963 -> $32,419 · H2 $20,414 -> $16,776. Meas: 2021 $8,439 -> $9,551 · 2022 -$5,927 -> $29,675
· 2023 $4,609 -> $6,307 · 2024 -$13,803 -> $6,891 · 2025 $11,977 -> $18,074.

**Placebo: random skips of the same count per member** (2,000 draws). "Excess" = rule minus random:
| rule | H1 rule / random / excess | H2 rule / random / excess (p) | 2021-25 rule / random / excess (p, Holm) |
|---|---|---|---|
| R1 | -16,801 / -14,387 / -2,414 | +3,883 / -7,169 / +11,052 (0.006) | +73,630 / +29,097 / +44,533 (0.004, 0.016) |
| R2 | -1,269 / -5,149 / +3,880 | +312 / -1,202 / +1,514 (0.28) | +21,281 / +2,919 / +18,362 (0.007, 0.020) |
| R3 | +4,684 / -8,483 / +13,167 | -5,117 / -8,142 / +3,025 (0.18) | +70,677 / +36,189 / +34,488 (0.002, 0.012) |
| SH | -14,544 / -21,952 / +7,408 | -3,638 / -13,016 / +9,378 (0.012, Holm 0.069) | +115,929 / +52,032 / +63,897 (0.0005, 0.0035) |
The rules beat random skipping. But about half of every 2021-25 saving is simply "trade less ATLAS in a market where ATLAS
loses". SH always-on fails its own bar: H2 Holm 0.069 > 0.05.

## (b) Switches, judged year by year (rules fixed in DESIGN.md before any result)
| switch | sessions ON 2022 / 23 / 24 / 25 / 26H1 / 26H2 | delta bt 2021 / 22 / 23 / 24 / 25 | 26 H1 / H2 | 2021-25 bt (meas) | G1-G6 |
|---|---|---|---|---|---|
| **SW1 own 40-trade line** | 151 / 180 / 196 / 109 / 25 / 0 | 0 / +29,987 / +10,111 / +21,470 / +4,544 | **+2,595 / 0** | **+$66,113** (+$35,088) | **PASS 6/6** (Holm 0.029) |
| SW2 prior VIX < 15 | 0 / 96 / 148 / 23 / 5 / 15 | 0 / 0 / +7,363 / +22,340 / +4,230 | +454 / +2,318 | +$33,933 (+$18,542) | fail G2 (cover 29% < 50%) |
| SW3 = SW1 or SW2 | 151 / 202 / 234 / 119 / 25 / 15 | 0 / +29,987 / +11,150 / +33,359 / +6,837 | +2,595 / +2,318 | +$81,334 (+$46,030) | PASS 6/6 (Holm 0.013) |
Gates: G1 H1 cost <= 25% of SH's: SW1 has none. G2 cover >= 50% of SH's: SW1 57%. G3 H2 >= -$500. G4 >= base in 4 of 5 years:
SW1 5 of 5, with 2021 tied (it was never on). G5 beats random, Holm < 0.05. G6 same sign at the measured cost.
SW3 also passes, but its VIX half (SW2) is partly hindsight: AEGIS had already seen "64% of the loss on VIX < 15 days". **SW1 is the
clean one.** Measured cost, SW1 by year: 2022 +$24,380, 2023 -$38, 2024 +$11,597, 2025 -$851. At that cost the gain is 2022 + 2024.

Post-hoc (labelled, not counted), `posthoc.json`. On SW1's ON days in 2021-25, ATLAS lost -$54,176. Switching ATLAS fully OFF
on those days would save $54,176, and the shield saves $66,113, because the trades it keeps made +$11,937. Inside ON days the
shield beats random skipping clearly only in 2022 (p 0.0005). 2023 p 0.44, 2024 p 0.11, 2025 p 0.10. In the fleet, "ATLAS off
on ON days" gives STRESS $1,258 (blow-ups 3.7) but costs Jan-Jun $297 a month: a re-test idea, not a pick.

## (c) Fleet (AEGIS fleet_sim, PC start Dec 10, today's sizing P0, 1,000 paths x 6 months). Net cash $/month, blow-ups / 6 months
| stream | Jan-Jun-like | Jul-Oct-like | 2021-25 both bots | **STRESS (ATLAS goes 2021-25)** | blow-up in 60 d (H1 / H2 / STRESS) |
|---|---|---|---|---|---|
| today | $5,302 (1.4) | $2,975 (2.4) | -$108 (14.4) | **$775 (7.9)** | 24.9 / 37.3 / 87.7% |
| SH always-on | $4,813 (0.4) | $2,487 (1.6) | +$37 (8.8) | **$1,439 (3.9)** | 9.6 / 26.5 / 57.2% |
| **SW1** | **$5,600** (1.0) | **$2,975** (2.4) | -$21 (11.1) | **$1,114 (5.6)** | 17.3 / 37.3 / 76.0% |
| SW2 | $5,382 (1.4) | $3,410 (1.7) | -$85 (13.2) | $901 (7.0) | 24.6 / 27.4 / 83.7% |
| SW3 | $5,600 (1.0) | $3,410 (1.7) | -$13 (10.7) | $1,184 (5.1) | 17.3 / 27.4 / 72.9% |
| AEGIS W40 (line -> ATLAS on 1 account) | $5,213 (1.4) | $2,951 (2.4) | -$61 (10.8) | $1,044 (5.2) | from results_warn_pc.json |
Base reproduces AEGIS to the dollar ($5,302 / $2,975 / -$108 / $775). The switch state is the historical state of each trade's
own day, so in STRESS the 2021-25 delay (about 40 trades before it turns on) is included. Eval in the fleet (pass / fail in 42
sessions), 50K Z50 STRESS: today 73.2 / 25.8, SW1 77.9 / 19.5, SH 82.0 / 16.1. 25K Z25: today 48.9 / 4.0, SW1 56.6 / 4.3, SH 63.4 / 3.3.

**Eval speed, ATLAS alone** (every session a start; 50K at $500 and 25K at $250 give the same %), pass / fail in 10 days · in 30 days · median days:
| | 2026 H1 | 2026 H2 | 2021-25 |
|---|---|---|---|
| today | 53.1 / 17.2 · 70.3 / 22.7 · 6 | 49.1 / 25.9 · 56.2 / 42.0 · 6 | 17.4 / 70.7 · 18.9 / 80.6 · 3 |
| SH always-on | 39.8 / 4.7 · 85.9 / 5.5 · 11 | 25.9 / 0.9 · 66.1 / 18.8 · 13 | 19.5 / 30.6 · 34.8 / 59.4 · 10 |
| SW1 | 56.2 / 7.8 · 85.2 / 7.8 · 7 | = today | 18.7 / 51.3 · 25.6 / 73.7 · 6 |
| SW3 | 56.2 / 7.8 · 85.2 / 7.8 · 7 | 49.1 / 12.5 · 59.8 / 38.4 · 7 | 20.0 / 47.7 · 27.1 / 72.2 · 6 |
SH slows the pass to 11-13 days, which is outside the 7-10-day goal. SW1 keeps the 6-7-day pass.

## How much to trust it (post-hoc)
- The rules (ADX, V09, 03h) came from about 105 variants tried tonight across 5 lanes, each picked after its 2021-25 and Jul-Dec
  numbers were seen. So neither period is out of sample for the rules. The switch structure, the -1.58R line (AEGIS, calibrated on
  2026 H1) and the 0R exit were fixed before this lane's numbers.
- Discount used: (1) keep only the excess over random skipping (SW1: $34,515 of $66,113 = 52%); (2) halve it for selection.
  So 2021-25 planning for SW1 = ~$17k over 51 months = ~$340 a month for the ATLAS book alone. For the fleet, roughly a quarter
  of the raw +$339 = **~+$90 a month in a bad market**. In a good market the line stays quiet, so the premium is ~$0 either way.
- The gain leans on one year (2022). At the measured cost, 2023 and 2025 are flat. The only clean test is trades after 2026-12-03.

## Proposal (needs owner yes/no; Claude never arms live)
Paper shadow of SW1: each day, log the 40-trade line and which ATLAS signals SH would skip (watch only, as AEGIS item 2's line).
Re-grade after 2 weeks or the first time the line fires. Live only by the owner's phrase. A lead/bot lane would wire it
(`engine/second.py` is out of this lane's scope).
