# d-native RESULT: does managing each setup the way its own traders do beat our one-size template?

Lane d-native, night 12-23. Research only, paper only, nothing live touched. PREREG 3e9e3aa4 (committed before any run), rulebooks
with sources in `rulebooks/` (written first). NQ 5m 2021-10..2026-12, ES 5m 2025-04.., $1.90 + 1 tick every fill, limit fills only
when price trades through, stop entries pay an extra tick in fast bars. Verdict = CG-1 exactly (s-gatecheck `cg1()`), placebo 200 + 200.
Re-run: `python -X utf8 research/discretion/d-native/run.py` (~4 min, 4 CPUs).

## The blunt answer
**Partly yes, mostly no.** Native management **did not turn any failing family into a CG-1 pass.** It **did** turn one family from a
big loser into a near-pass, and it made many losers lose much less. It **did not** improve the two setups that already pass.

1. **One family flipped from loser to near-pass: Crabel's opening-range breakout (ORB-C).** Our template version lost **-$19,860**.
   Crabel's own rules made **+$24,260** (2021-25 +$19,200, PF 1.18; 2026 H1 +$2,996; FRESH +$2,481). The rules: buy/sell stop at the
   open ± his "stretch", stop at the opposite level, out at the close, about 1 micro. Max drawdown fell from $22.9k to $6.4k.
   It passes 5 of 6 CG-1 checks (placebo p 0.02 / 0.005, DSR 0.98, ES +$3,302, both neighbours +$16k / +$34k, best month 17%).
   **It fails one: Jul 1-Oct 16 2026 at -$417.** So it is not a pass, and it is not a forward-paper candidate under the rule.
   It is the strongest near-miss of the night. 2021 lost -$889 and every year 2022-26 made money. 2026 without its 3 best trades: -$274.
2. **Why native helps when it helps: wider stops mean fewer micros and less commission.** Your point is right. The template puts
   $250 on a 1-tick-beyond stop, which means 5-25 micros on tight setups, and costs eat it. Here is what the natives' wider,
   structural stops did:
   - VWAP fade: -$223k became -$68k (25 micros became 10).
   - Overnight inventory: -$39k became -$6k (10 micros became 1.8).
   - Holy Grail 5m: -$18k became -$0.9k.
   - ICT sweep: -$5.2k became -$1.1k (13 trades).
   - Gao intraday momentum: -$19.5k became -$10.3k.
   - Brooks EMA pullback: -$18.6k became -$10.6k.

   But "loses less" is still a loss. **11 of 18** natives beat their template on net $ and **10 of 18** had a smaller drawdown.
3. **Native exits made the good setups worse.** The setups that already pass, IB-break-with-the-gap (IBX) and the opening drive,
   do better with the plain 2R target:
   - IBX, Dalton hold + 30-minute re-entry exit: still passes CG-1, but earns half as much (+$9.7k vs +$19.7k). The 50K eval pass
     rate drops from 36% to 17%.
   - IBX, 1-IB-width target: about the same money (+$18.4k), but Jul-Oct goes to -$130, so it fails.
   - Opening drive, Dalton hold-to-close: more money in 2021-25 (+$17.1k vs +$11.4k), but loses Jul-Oct (-$139) and all of 2026
     (-$866), so it fails.
   - Opening drive, 30-minute trailing stop: 4 of 6 checks.
4. **New: the opening-drive TEMPLATE passes CG-1 (6/6)** (`OD-N template`, the d-playbook OPEN_DRIVE_A rule at $250 / 2R).
   - Money: +$11,796 total; 2021-25 PF 1.33 and $226/month; 2026 H1 +$1,107, Jul-Oct +$493, all 2026 only +$390.
   - Checks: placebo p 0.02 / 0.015, DSR 0.98, ES +$1,385. Max DD $2,884; 1.4 trades a week.
   - **Fragile:** 2026 is -$1,907 without its 3 best trades. FRESH Oct 17-Dec 17 is -$1,210.
   - MFFU (all-years bootstrap): Builder 50K pass 29% (~36 days), first payout 14%, EV +$187 an eval; Builder 25K 29%; Rapid 25K 21%.
     The 2026-only pool is no better (29% / 10% first payout).
   - Under the rule this is a **forward-paper candidate only, never live**. It needs a red team first: OPEN_DRIVE_A was an addendum
     made after the first opening-drive rule fired only 10 times.
5. **These families fail both ways:** gap fill (Carter-style 1:1), Williams' Oops! (worse native than template), the Dalton 80% rule,
   the 80-20, the failed auction at the overnight extreme, and Zarattini's 5-minute ORB (native +$6.7k vs template -$8.0k, but
   2026 H1 -$1,902). Nothing positive in any form.
6. **Order-flow absorption was not tested.** There is no 2021-25 order-flow data here, and `add_repo dcondax1-wq/olympus-data` was
   refused (no access). For the same reason the 1-minute redo was **not done**: every number above is on 5m bars.

**What this means for the owner:** "risk it differently" matters most through **size and stop width**: fewer micros, wider
structural stops, and commission stops eating the edge. It does not make bad setups good. The one rule worth watching is Crabel's
ORB with his own stop and close exit. It misses CG-1 by one window ($417), so it is a watch-list item, not a card. Nothing here
changes a live bot.

Honest count: 36 versions (18 native + 18 template twins; 3 twins are shared, so 33 distinct), each with 2 neighbours + an ES run.
Wave-wide DSR at n = 36 is in results.json (`dsr_wave_n36`). With ~33 distinct tries at a ~0.7% false-pass rate, about 0.2 lucky
passes are expected. The IBX pair re-confirms s-ibext: our template twin reproduces s-ibext's 446 trades to the cent; 11 half-days
are skipped by our day filter.

Deviations from the PREREG text, all fixed before any result was seen:
- OD-G template enters at 10:05, as written.
- R-HG takes only the first signal per side per day; the PREREG was silent on this.
- OD-T "prior completed 30-minute bar" is read as the bar BEFORE the one that just closed.
- Bars of early-close days (< 70 RTH bars) are skipped for every version.

<!-- tables -->
## Every version, template vs native (NQ 5m, $1.90 + 1 tick a fill; nets = 2021-25 / 2026 H1 / Jul1-Oct16 / FRESH Oct17-Dec17)

### Opening-range breakout

| version | trades/wk | PF 21-25 | net $ | $/month 21-25 | max DD (all) | win % | avg win / avg loss | avg micros | CG-1 | MFFU eval pass (all years, bootstrap) |
|---|---|---|---|---|---|---|---|---|---|---|
| ORB-N template | 4.7 | 0.99 | $-1,315 / $-6,319 / $369 / $-707 | $-26 | $11,187 | 34.4% | $393 / $-216 | 2.93 | **0/6** (periods, placebo, sharpe, es, neighbours, month_share) | - |
| ORB-N native | 4.7 | 1.07 | $7,997 / $-1,902 / $1,084 / $-500 | $158 | $6,668 | 24.2% | $503 / $-154 | 1.67 | **1/6** (periods, placebo, sharpe, es, month_share) | - |
| ORB-C template | 4.5 | 0.89 | $-15,667 / $-4,412 / $2,466 / $-2,247 | $-310 | $22,905 | 34.5% | $381 / $-226 | 4.89 | **0/6** (periods, placebo, sharpe, es, neighbours, month_share) | - |
| ORB-C native | 4.5 | 1.18 | $19,200 / $2,996 / $-417 / $2,481 | $381 | $6,401 | 44.1% | $315 / $-213 | 1.07 | **5/6** (periods) | 50K 35% (15 d), 25K 35%, Rapid 13%; 1st payout 50K 10% |

### IB break with the gap (IBX)

| version | trades/wk | PF 21-25 | net $ | $/month 21-25 | max DD (all) | win % | avg win / avg loss | avg micros | CG-1 | MFFU eval pass (all years, bootstrap) |
|---|---|---|---|---|---|---|---|---|---|---|
| IBX-N template | 1.6 | 1.47 | $13,441 / $2,303 / $336 / $3,625 | $266 | $1,940 | 53.7% | $236 / $-178 | 1.3 | **6/6** PASS | 50K 36% (38 d), 25K 36%, Rapid 23%; 1st payout 50K 23% |
| IBX-N native | 1.6 | 1.24 | $5,420 / $1,952 / $318 / $1,963 | $107 | $2,154 | 31.0% | $276 / $-93 | 1.3 | **6/6** PASS | 50K 17% (39 d), 25K 17%, Rapid 3%; 1st payout 50K 6% |
| IBX-V template | = the template twin above (same trigger) | | | | | | | | | |
| IBX-V native | 1.6 | 1.48 | $12,995 / $2,025 / $-130 / $3,543 | $258 | $1,825 | 55.1% | $220 / $-178 | 1.3 | **5/6** (periods) | 50K 32% (39 d), 25K 31%, Rapid 26%; 1st payout 50K 19% |

### Opening drive

| version | trades/wk | PF 21-25 | net $ | $/month 21-25 | max DD (all) | win % | avg win / avg loss | avg micros | CG-1 | MFFU eval pass (all years, bootstrap) |
|---|---|---|---|---|---|---|---|---|---|---|
| OD-N template | 1.4 | 1.33 | $11,406 / $1,107 / $493 / $-1,210 | $226 | $2,884 | 44.9% | $329 / $-211 | 1.57 | **6/6** PASS | 50K 29% (36 d), 25K 29%, Rapid 21%; 1st payout 50K 14% |
| OD-N native | 1.4 | 1.46 | $17,108 / $1,215 / $-139 / $-1,942 | $339 | $4,631 | 40.4% | $416 / $-209 | 1.57 | **5/6** (periods) | 50K 32% (29 d), 25K 32%, Rapid 4%; 1st payout 50K 10% |
| OD-T template | = the template twin above (same trigger) | | | | | | | | | |
| OD-T native | 1.4 | 1.27 | $7,866 / $1,657 / $-9 / $-637 | $156 | $2,689 | 44.4% | $275 / $-177 | 1.57 | **4/6** (periods, placebo) | - |
| OD-G template | 4.3 | 0.84 | $-20,042 / $793 / $-2,220 / $1,921 | $-397 | $23,818 | 38.8% | $310 / $-223 | 2.95 | **0/6** (periods, placebo, sharpe, es, neighbours, month_share) | - |
| OD-G native | 4.7 | 0.8 | $-9,967 / $664 / $827 / $-1,822 | $-198 | $10,970 | 47.7% | $83 / $-92 | 1.46 | **0/6** (periods, placebo, sharpe, es, neighbours, month_share) | - |

### Trend-day EMA20 pullback

| version | trades/wk | PF 21-25 | net $ | $/month 21-25 | max DD (all) | win % | avg win / avg loss | avg micros | CG-1 | MFFU eval pass (all years, bootstrap) |
|---|---|---|---|---|---|---|---|---|---|---|
| EMA-N template | 4.3 | 0.88 | $-18,914 / $-222 / $-1,452 / $1,941 | $-375 | $24,759 | 34.2% | $424 / $-245 | 6.41 | **0/6** (periods, placebo, sharpe, es, neighbours, month_share) | - |
| EMA-N native | 2.2 | 0.88 | $-7,068 / $-2,223 / $-2,276 / $993 | $-140 | $14,734 | 45.7% | $221 / $-218 | 4.52 | **0/6** (periods, placebo, sharpe, es, neighbours, month_share) | - |

### Mean reversion to value

| version | trades/wk | PF 21-25 | net $ | $/month 21-25 | max DD (all) | win % | avg win / avg loss | avg micros | CG-1 | MFFU eval pass (all years, bootstrap) |
|---|---|---|---|---|---|---|---|---|---|---|
| VA-N template | 0.9 | 0.97 | $-580 / $392 / $1,115 / $-1,869 | $-11 | $4,344 | 43.0% | $252 / $-197 | 2.07 | **1/6** (periods, placebo, sharpe, neighbours, month_share) | - |
| VA-N native | 0.9 | 1.0 | $-6 / $-221 / $1,240 / $-1,869 | $-0 | $4,986 | 56.1% | $151 / $-202 | 2.07 | **2/6** (periods, placebo, sharpe, month_share) | - |
| VW-N template | 5.2 | 0.31 | $-179,893 / $-20,611 / $-16,082 / $-6,331 | $-3,565 | $222,917 | 17.4% | $403 / $-277 | 24.95 | **0/6** (periods, placebo, sharpe, es, neighbours, month_share) | - |
| VW-N native | 4.9 | 0.7 | $-64,776 / $-7,735 / $-157 / $4,996 | $-1,284 | $73,884 | 22.3% | $648 / $-252 | 9.78 | **0/6** (periods, placebo, sharpe, es, neighbours, month_share) | - |

### Gap reversal / gap fill

| version | trades/wk | PF 21-25 | net $ | $/month 21-25 | max DD (all) | win % | avg win / avg loss | avg micros | CG-1 | MFFU eval pass (all years, bootstrap) |
|---|---|---|---|---|---|---|---|---|---|---|
| GAP-ON template | 1.1 | 1.16 | $4,386 / $-309 / $-570 / $617 | $87 | $3,798 | 44.5% | $290 / $-207 | 3.16 | **2/6** (periods, placebo, sharpe, es) | - |
| GAP-ON native | 1.0 | 0.69 | $-13,237 / $-398 / $-1,385 / $1,531 | $-262 | $16,971 | 31.4% | $461 / $-282 | 4.88 | **0/6** (periods, placebo, sharpe, es, neighbours, month_share) | - |
| GAP-OI template | = the template twin above (same trigger) | | | | | | | | | |
| GAP-OI native | 1.0 | 0.61 | $-12,972 / $-3,304 / $-679 / $-725 | $-257 | $18,040 | 31.1% | $280 / $-218 | 4.88 | **0/6** (periods, placebo, sharpe, es, neighbours, month_share) | - |
| GAP-F template | 3.6 | 0.88 | $-14,229 / $-5,076 / $-1,648 / $-1,266 | $-282 | $25,017 | 35.1% | $366 / $-234 | 4.87 | **0/6** (periods, placebo, sharpe, es, neighbours, month_share) | - |
| GAP-F native | 3.6 | 0.7 | $-29,635 / $-2,658 / $-903 / $-799 | $-587 | $36,655 | 44.9% | $200 / $-229 | 4.69 | **0/6** (periods, placebo, sharpe, es, neighbours, month_share) | - |

### Liquidity sweep reversal (ICT / LIT style)

| version | trades/wk | PF 21-25 | net $ | $/month 21-25 | max DD (all) | win % | avg win / avg loss | avg micros | CG-1 | MFFU eval pass (all years, bootstrap) |
|---|---|---|---|---|---|---|---|---|---|---|
| SW-N template | 0.8 | 0.79 | $-6,780 / $734 / $550 / $294 | $-134 | $9,204 | 33.5% | $427 / $-250 | 8.64 | **0/6** (periods, placebo, sharpe, es, neighbours, month_share) | - |
| SW-N native | 0.1 | 0.14 | $-1,122 / $-7 / $0 / $0 | $-22 | $1,598 | 23.1% | $217 / $-178 | 1.77 | **0/6** (periods, placebo, sharpe, es, neighbours, month_share) | - |

### Raschke patterns

| version | trades/wk | PF 21-25 | net $ | $/month 21-25 | max DD (all) | win % | avg win / avg loss | avg micros | CG-1 | MFFU eval pass (all years, bootstrap) |
|---|---|---|---|---|---|---|---|---|---|---|
| R-82 template | 0.6 | 0.7 | $-6,047 / $-2,263 / $-326 / $830 | $-120 | $8,885 | 30.3% | $344 / $-222 | 5.69 | **0/6** (periods, placebo, sharpe, es, neighbours, month_share) | - |
| R-82 native | 0.6 | 0.57 | $-6,767 / $-2,348 / $-185 / $-82 | $-134 | $9,773 | 12.9% | $479 / $-141 | 4.76 | **0/6** (periods, placebo, sharpe, es, neighbours, month_share) | - |
| R-HG template | 0.8 | 0.56 | $-15,875 / $-1,617 / $-766 / $-76 | $-315 | $19,153 | 27.9% | $411 / $-274 | 16.65 | **0/6** (periods, placebo, sharpe, es, neighbours, month_share) | - |
| R-HG native | 0.2 | 0.93 | $-360 / $-642 / $137 / $0 | $-7 | $1,951 | 40.4% | $283 / $-223 | 3.98 | **0/6** (periods, placebo, sharpe, es, neighbours, month_share) | - |

### Overnight range plays

| version | trades/wk | PF 21-25 | net $ | $/month 21-25 | max DD (all) | win % | avg win / avg loss | avg micros | CG-1 | MFFU eval pass (all years, bootstrap) |
|---|---|---|---|---|---|---|---|---|---|---|
| ON-I template | 1.9 | 0.59 | $-32,418 / $-1,132 / $-4,469 / $-1,470 | $-642 | $40,551 | 25.9% | $421 / $-254 | 10.42 | **0/6** (periods, placebo, sharpe, es, neighbours, month_share) | - |
| ON-I native | 1.9 | 0.86 | $-6,244 / $3,326 / $188 / $-3,078 | $-124 | $7,688 | 45.4% | $214 / $-199 | 1.77 | **0/6** (periods, placebo, sharpe, es, neighbours, month_share) | - |
| ON-F template | 2.4 | 0.87 | $-9,916 / $224 / $-229 / $1,272 | $-197 | $15,428 | 34.8% | $365 / $-215 | 2.62 | **0/6** (periods, placebo, sharpe, es, neighbours, month_share) | - |
| ON-F native | 2.4 | 0.92 | $-6,726 / $1,540 / $-1,909 / $852 | $-133 | $15,437 | 31.5% | $440 / $-217 | 2.62 | **0/6** (periods, placebo, sharpe, es, neighbours, month_share) | - |

CG-1 rule names: periods (net > 0 in 2021-25, 26H1, Jul-Oct and all 2026), placebo (side and time p <= 0.05), sharpe (DSR n=1 >= 0.95), es (ES net > 0), neighbours (both > 0 in 2021-25), month_share (best month <= 40%). Every number: results.json; every trade: trades/<version>_<mode>.csv.gz; MFFU detail incl. 2026-only pools: mffu.json.
