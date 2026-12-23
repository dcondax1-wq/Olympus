# s-gate-rescore (wave 4, night 12-23): tonight's lanes under CG-1. Research only.

Gate = CG-1 (s-gatecheck GATE_PREREG.md, commit 0a82588d). `cg1()` imported from night-1223-s-gatecheck `rescore.py`, not
re-written. No strategy re-run, no tuning. PREREG for the two extra checks (playbook ES + neighbours) committed first: 1a332eb5.

## Plain words
- **39 strategies scored, 3 pass CG-1.** None is proven. All 3 go to forward paper tracking (forward3/), nothing goes live.
- **Pass 1: IB break with the gap, skipping big-news days (s-ibext).** The best of the three: ~1.7 trades a week, money in every
  period, beats random side and random time (p 0.003). About **$320 a month** at $250 risk.
- **Pass 2: IB break at midday, 12:00-14:00 (d-playbook cell).** ~1 trade a week, ~$100 a month. Same setup as pass 1, so it is
  partly the same bet (daily correlation 0.26).
- **Pass 3: opening drive on a flat-VIX day (d-playbook cell).** ~0.9 then ~0.5 trades a week, lost in the fresh window. Weakest.
- **Closest miss: the regime switch (s-regime RG-MAIN)** fails only the placebo (side p 0.17, time p 0.08).
- Luck check: the 2 playbook passes came from 224 cells, where CG-1 lets ~1.6 lucky ones through. So those 2 are what luck
  gives. s-ibext is 1 pass among 31 foundry strategies (luck: ~0.2), but its rule came from the playbook's 300 cells, so it
  carries that selection too.
- MFFU: none of them is an eval passer. Best is s-ibext: Builder 25K passes 35% of the time (55% on 2026 days), ~37 days.

## The 3 passes ($250 risk a trade, costs in; $/month and max DD per period)
| strategy | 2021-25 | 2026 H1 | Jul 1-Oct 16 | FRESH Oct 17-Dec 17 | trades/wk | corr LIT / ATLAS |
|---|---|---|---|---|---|---|
| IB break with the gap, no news (s-ibext) | $263/mo, DD $1,453 (PF 1.45) | $387/mo, DD $930 | $95/mo, DD $1,253 (PF 1.11) | $1,904/mo, DD $232 | 1.7 | 0.004 / 0.011 |
| IB break at midday (PB IB_EXT 12-14) | $95/mo, DD $1,990 (PF 1.29) | $159/mo, DD $842 | $54/mo, DD $283 | $640/mo, DD $880 | 1.0 / 0.9 | -0.006 / 0.030 |
| Opening drive, flat VIX (PB OPEN_DRIVE_A) | $149/mo, DD $2,012 (PF 1.35) | $20/mo, DD $1,102 | $319/mo, DD $379 | -$224/mo, DD $1,043 | 0.9 / 0.5 | 0.042 / -0.001 |

CG-1 rule detail: s-ibext placebo 0.003 / 0.003, annual Sharpe 1.62 (DSR n=1 1.00), ES all +$4,502 (sum of its 4 ES periods),
neighbours +$10,289 / +$11,492 / +$12,928 / +$14,186, best month 12%. IB midday: placebo 0.005 / 0.020, Sharpe 0.81 (DSR 0.978),
ES +$3,087 (94 trades), neighbours 11:30-13:30 +$4,921 / 12:30-14:30 +$1,131, best month 31%. Opening drive: placebo 0.0498 / 0.025,
Sharpe 0.83 (DSR 0.977), ES +$1,163 (73 trades; 2026 -$198), neighbours +-4% +$5,623 / +-6% +$9,987, best month 21%.

## MFFU odds (night-1223-s-funded's corrected sim, P0 plain, 4,000 paths, $250 a trade on 25K / $500 on 50K; all years / 2026 days)
| strategy | Builder 50K eval pass (days) | Builder 25K eval pass (days) | funded 25K from $0: first payout (days) | blown first | owner $/mo (F25) |
|---|---|---|---|---|---|
| s-ibext | 31% (39) / 39% (38) | 35% (37) / 55% (29) | 61% (48) / 63% (33) | 35% / 37% | $103 / $155 |
| IB midday | 10% (44) / 4% (49) | 12% (41) / 20% (40) | 31% (71) / 40% (70) | 41% / 39% | $31 / $47 |
| Opening drive | 16% (40) / 6% (44) | 16% (41) / 13% (40) | 40% (61) / 31% (61) | 45% / 53% | $45 / $32 |
Check: the s-ibext numbers match the lane's own MFFU run (B50 29.7%, B25 35.7%, F25 61.2%). Eval = 60-session window; slow
strategies mostly run out of time, they do not blow up. The playbook trades store no open-loss (MAE), so the sim uses its -0.5R default.

## Red flags
- **s-ibext:** its rule is a d-playbook cell (IB_EXT gap-with) plus a "skip news days" filter that the playbook's own results
  suggested. Without that filter the cell FAILS CG-1 (Jul-Oct -$334, ES). Jul-Oct is thin (PF 1.11, +$336); the fresh window
  is 16 trades at PF 7.15 (lucky streak, not the norm). ES lost Jul-Oct (-$620). 315 variants counted by the lane.
  Its neighbours / ES / Sharpe were written in another shape than CG-1 reads: read through an input adapter (rescore_w4.normalize,
  listed per row in rescore.json "adapted"); the gate itself untouched.
- **IB midday:** picked from 224 cells; the later neighbour (12:30-14:30) only +$1,131 over 4 years; Jul-Oct +$189.
- **Opening drive flat VIX:** side placebo 0.0498, right at the 0.05 line; 2026 H1 only +$120; lost the fresh window; ES lost in
  2026; fewer trades each period (0.9 -> 0.5 a week).
- All three: ~1-2 trades a week -> 40 forward trades take 5-15 months.

## Every strategy scored (39)
| # | strategy | lane | /wk 21-25 | net 21-25 | net 2026 | failed | first failed: why |
|---|---|---|---|---|---|---|---|
| 1 | IB extension in the gap's direction, no high-impact news days | s-ibext | 1.67 | $13,263 | $6,518 | 0 (PASS) | all six hold |
| 2 | Playbook cell: OPEN_DRIVE_A when vixchg = flat | d-playbook | 0.9 | $7,525 | $795 | 0 (PASS) | all six hold |
| 3 | Playbook cell: IB_EXT when tod = 1200-1400 | d-playbook | 0.97 | $4,803 | $2,413 | 0 (PASS) | all six hold |
| 4 | Regime switch: 4-vote day class (gamma, compression, slope, vol stretch), |S|>=2 | s-regime | 3.5 | $21,927 | $12,363 | 1 (placebo) | side 0.1739, time 0.0835 |
| 5 | Opening drive vs fade after a large overnight move (gap >= 0.5 ATR; 10:00 close  | s-overnight | 1.07 | $19,339 | $-1,264 | 3 (periods, placebo, sharpe) | nets $19,339, $-1,046, $654, $-872; all 2026 $-1,264 |
| 6 | Regime switch by VXN stretch vs 10-day mean only | s-regime | 9.78 | $16,415 | $13,523 | 3 (placebo, sharpe, neighbours) | side 0.1204, time 0.6407 |
| 7 | Playbook cell: IB_EXT when gapdir = with | d-playbook | 1.87 | $13,578 | $6,818 | 3 (periods, es, neighbours) | nets $13,578, $3,852, $-334, $3,300; all 2026 $6,818 |
| 8 | London continuation into NY (London move >= 0.25 ATR -> with it at 09:30, stop b | s-overnight | 1.75 | $2,741 | $4,023 | 3 (placebo, sharpe, neighbours) | side 0.3284, time 0.2935 |
| 9 | Day-after-FOMC drift (direction of the 14:00-15:55 Fed-day move, next RTH sessio | s-events | 0.15 | $673 | $-337 | 3 (periods, placebo, sharpe) | nets $673, $51, $-176, $-212; all 2026 $-337 |
| 10 | Same members, no gate (reference) | s-regime | 40.61 | $163,186 | $4,293 | 4 (placebo, sharpe, es, neighbours) | side None, time None |
| 11 | Overnight -> intraday reversal (fade the overnight return at 09:30, stop beyond  | s-overnight | 4.86 | $7,446 | $-16,557 | 4 (periods, placebo, sharpe, month_share) | nets $7,446, $-6,517, $-4,266, $-5,774; all 2026 $-16,557 |
| 12 | Holy Grail 60m (ADX14 > 30 rising, EMA20 touch) | s-raschke | 0.04 | $1,901 | $-573 | 4 (periods, placebo, sharpe, es) | nets $1,901, $-281, $104, $-396; all 2026 $-573 |
| 13 | Release-hour range (08:30-09:30) break at the open, CPI/NFP/PPI/RS days | s-events | 0.73 | $1,735 | $846 | 4 (periods, placebo, sharpe, month_share) | nets $1,735, $-1,033, $590, $1,289; all 2026 $846 |
| 14 | Playbook cell: EMA_PULLBACK when onr = high | d-playbook | 1.08 | $14 | $2,230 | 4 (placebo, sharpe, es, neighbours) | side 0.0896, time 0.0647 |
| 15 | Regime switch by prior range / ATR20 only | s-regime | 13.24 | $79,724 | $-5,584 | 5 (periods, placebo, sharpe, es, neighbours) | nets $79,724, $496, $2,154, $-8,234; all 2026 $-5,584 |
| 16 | Regime switch by 20-day slope / ATR20 only | s-regime | 11.99 | $58,886 | $1,475 | 5 (periods, placebo, sharpe, es, neighbours) | nets $58,886, $1,941, $-683, $217; all 2026 $1,475 |
| 17 | Regime switch, families swapped (diagnostic) | s-regime | 8.49 | $26,210 | $-4,053 | 5 (periods, placebo, sharpe, es, neighbours) | nets $26,210, $-4,459, $1,286, $-880; all 2026 $-4,053 |
| 18 | Regime switch by dealer gamma sign only | s-regime | 8.48 | $7,266 | $19,416 | 5 (periods, placebo, sharpe, es, neighbours) | nets $7,266, $14,892, $-645, $5,169; all 2026 $19,416 |
| 19 | Playbook cell: OPEN_DRIVE_A when onr = mid | d-playbook | 0.66 | $4,744 | $616 | 5 (periods, placebo, sharpe, es, neighbours) | nets $4,744, $-493, $-141, $1,250; all 2026 $616 |
| 20 | Playbook cell: IB_EXT when vixchg = down | d-playbook | 0.99 | $3,179 | $1,703 | 5 (periods, placebo, sharpe, es, neighbours) | nets $3,179, $809, $-411, $1,305; all 2026 $1,703 |
| 21 | Playbook cell: OPEN_DRIVE_A when pdtype = trend | d-playbook | 0.48 | $780 | $1,017 | 5 (placebo, sharpe, es, neighbours, month_share) | side 0.2935, time 0.2139 |
| 22 | Retail-sales 08:30 15-min range break (RS-only days) | s-events | 0.17 | $537 | $-779 | 5 (periods, placebo, sharpe, neighbours, month_share) | nets $537, $-1,013, $-12, $246; all 2026 $-779 |
| 23 | Raschke 3-10 First Cross, 60m | s-raschke | 0.55 | $93 | $2,077 | 5 (periods, placebo, sharpe, neighbours, month_share) | nets $93, $-633, $1,048, $1,662; all 2026 $2,077 |
| 24 | ISM 10:00 15-min range break | s-events | 0.36 | $66 | $2,036 | 5 (placebo, sharpe, es, neighbours, month_share) | side 0.3483, time 0.2935 |
| 25 | Playbook cell: EMA_PULLBACK when vixchg = up | d-playbook | 0.87 | $-17 | $488 | 5 (periods, placebo, sharpe, es, neighbours) | nets $-17, $2,325, $-1,543, $-294; all 2026 $488 |
| 26 | Turtle Soup Plus One daily, held 4 days | s-raschke | 0.1 | $-2,012 | $-2,299 | 5 (periods, placebo, sharpe, neighbours, month_share) | nets $-2,012, $0, $-2,838, $539; all 2026 $-2,299 |
| 27 | Raschke 3-10 First Cross, 15m | s-raschke | 2.19 | $-2,115 | $3,972 | 5 (periods, placebo, sharpe, es, neighbours) | nets $-2,115, $881, $2,343, $748; all 2026 $3,972 |
| 28 | Oops! (open beyond the prior RTH extreme, stop entry back through it, stop beyon | s-overnight | 1.26 | $-4,282 | $-7,134 | 5 (periods, placebo, sharpe, es, month_share) | nets $-4,282, $-3,961, $-2,153, $-1,020; all 2026 $-7,134 |
| 29 | Taylor 3-day cycle buy / short-sell day, held to the sell day | s-raschke | 0.92 | $-6,993 | $-2,164 | 5 (periods, placebo, sharpe, neighbours, month_share) | nets $-6,993, $-5,931, $-411, $4,178; all 2026 $-2,164 |
| 30 | Taylor buy / short-sell day, day-flat | s-raschke | 0.92 | $5,767 | $-6,203 | 6 (periods, placebo, sharpe, es, neighbours, month_share) | nets $5,767, $-4,660, $-1,797, $254; all 2026 $-6,203 |
| 31 | Turtle Soup daily, held 4 days | s-raschke | 0.26 | $559 | $-4,347 | 6 (periods, placebo, sharpe, es, neighbours, month_share) | nets $559, $-2,363, $-1,189, $-795; all 2026 $-4,347 |
| 32 | Both break together: prior-day high / low breakout only when ES also broke | s-leadlag | 2.38 | $-225 | $1 | 6 (periods, placebo, sharpe, es, neighbours, month_share) | nets $-225, $2,604, $-2,842, $239; all 2026 $1 |
| 33 | Overnight NQ/ES relative move z at the RTH open, fade, two-leg dollar-neutral sp | s-leadlag | 0.32 | $-483 | $1,713 | 6 (periods, placebo, sharpe, es, neighbours, month_share) | nets $-483, $734, $1,538, $-559; all 2026 $1,713 |
| 34 | Full gap and go (open outside the prior range, unfilled and still outside at 10: | s-overnight | 1.34 | $-1,798 | $1,628 | 6 (periods, placebo, sharpe, es, neighbours, month_share) | nets $-1,798, $59, $-1,655, $3,224; all 2026 $1,628 |
| 35 | SMT divergence at the overnight (Globex) high / low, NY AM, reclaim confirm | s-leadlag | 1.55 | $-2,582 | $-1,130 | 6 (periods, placebo, sharpe, es, neighbours, month_share) | nets $-2,582, $1,356, $-2,459, $-27; all 2026 $-1,130 |
| 36 | ES leads NQ: 15-minute residual catch-up (NQ fades its residual vs ES) | s-leadlag | 9.38 | $-4,348 | $3,809 | 6 (periods, placebo, sharpe, es, neighbours, month_share) | nets $-4,348, $4,983, $951, $-2,125; all 2026 $3,809 |
| 37 | ON extreme as the NY target (10:00, neither ON extreme taken -> toward the neare | s-overnight | 1.51 | $-5,213 | $-2,072 | 6 (periods, placebo, sharpe, es, neighbours, month_share) | nets $-5,213, $876, $-1,955, $-993; all 2026 $-2,072 |
| 38 | Partial gap fill (open inside the prior range, gap >= 0.10 ATR -> fade to the pr | s-overnight | 1.95 | $-7,325 | $1,831 | 6 (periods, placebo, sharpe, es, neighbours, month_share) | nets $-7,325, $1,779, $21, $31; all 2026 $1,831 |
| 39 | ATLAS only on event days (derived from quant/events V1, 12-20; no run) | s-events | None | ? | $0 | 6 (periods, placebo, sharpe, es, neighbours, month_share) | nets ?, ?, ?, ?; all 2026 $0 |

Fail counts: periods 29, placebo 35, Sharpe 34, ES 25, neighbours 29, best month 19.

## Lanes not available when scored
- s-london, s-combo, s-tod: branch pushed with PREREG only (no results.json yet). Re-run `rescore_w4.py` once they land; it picks
  them up by itself.
- s-ibext landed during this lane (cfcbf9f3) and is included.

## Files / re-run (all research; ~1 min total)
- `playbook_cells.py --trades <d-playbook trades.csv.gz>`: the 8 good-in-both cells as fixed strategies (reproduction check: every
  cell's trades rebuilt exactly from its own signals). `playbook_es_nb.py --lane <d-playbook folder>`: ES (the lane's own signal
  code on ES bars) + pre-registered neighbours, only for the 2 cells that held periods / placebo / Sharpe.
- `rescore_w4.py`: fetches every lane branch, scores with s-gatecheck's cg1, MFFU odds for passes -> `rescore.json`.
- `build_board.py`: CG-1 column merged into research/foundry/LEADERBOARD.md (no row dropped) + the full 167-row CG-1 table
  (waves 1-2 from s-gatecheck + tonight). Note: tools/foundry/run.py rewrites LEADERBOARD.md on its next run; re-run build_board.py after it.
- `forward3/run.py`: forward paper log for the 3 passes from 2026-12-23 (lane code imported, rules sha256-frozen, forward2's
  decision rule imported unchanged: 40 trades, net > 0, PF >= 1.15, side placebo p < 0.10). Checked on Oct 17-Dec 22: it
  reproduces the lanes' fresh trades (s-ibext 17 trades +$3,669 = fresh +$3,879 and Dec 18-22 -$210; IB midday 10 trades +$1,283; opening drive 4 + 1 after Dec 17).
  Run nightly: `python -X utf8 research/foundry/s-gate-rescore/forward3/run.py`.
