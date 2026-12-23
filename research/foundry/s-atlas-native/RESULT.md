# s-atlas-native (wave 5, 12-23): each ATLAS member managed the way its own practitioners trade it. Research only.

PREREG d3853299 (committed before any run). Entries fixed (the live member route, 1,439 member signals 2021-10 -> 2026-12-22);
only exits differ. $250 risk a trade, costs in ($1.90 a micro + 1 tick). Gate = CG-1 (`s-gatecheck/rescore.py` cg1(), imported).
MFFU = `s-prop/mffu_sim.py` via s-prop's own `sim_cell` (2,000 paths, seed 7).

## Blunt answer
**No. Today's one shared template beats every "native" version, for every member and for the whole book. 0 of 6 member
versions and 0 of 3 native books pass the live rule; none pass CG-1. No proposal card. Nothing live changes.**
- The template's edge is the **far VIX-band target (5-8R days)**. Every practitioner exit (partials at the swing / value line,
  chandelier or EMA trails, MACD-momentum exits, Dalton "other side of the range" targets) banks earlier and cuts those days.
  Same finding as the 12-11 member autopsies ("every one removes 5-8R targets"), now from the practitioner side.
- Book: today $19,000 / $21,326 / $4,884 (2021-25 / 2026 H1 / Jul-Oct). Native A -$10,600 / $8,946 / $802. Native B
  -$6,481 / $14,699 / -$44. Native exits roughly halve 2026 and turn 2021-25 negative.
- Only one cell beat today anywhere: **EMA native B (Raschke EMA21 trail) in 2026 H1, $9,215 vs $8,368**. It loses Jul-Oct
  ($990 vs $3,852), 2021-25 (-$7,185 vs +$5,571) and fresh (-$1,791 vs +$2,134). That is a one-period fluke, not an edge.
- MFFU: every native book is worse. Funded 25K first payout (2026 days) 77% today vs 58% (A) / 38% (B). B50 eval pass
  (2026 days) 74% vs 58% / 46%. Pass takes 8 days today vs 16 / 12.
- Side finding, NOT tested for (not in the PREREG, no proposal): **S/R alone** is the steadiest funded stream in this run:
  funded 25K first payout 91% / blown 8% on 2026 days (44% / 55% on all days), vs the whole book 77% / 23%. Worth a
  pre-registered lane if the owner wants a calmer funded account. Its 2021-25 is still thin ($90/month).
- Replication: my simulator gives the live member route to the cent (0 of 1,439 trades off by > 0.5 pt; book $19,000 /
  $21,326 / $4,884 / $5,000 vs s-live-cg1's route check $18,928 / $21,326 / $4,884 / $5,000; 2 trades of one-position timing).

## What practitioners do (sources) -> the native rules tested
Sources come from a web pass; the books themselves could not be opened. Where only secondary or folklore sources exist, it says so.
| member | practitioner convention | source | native A tested | native B tested |
|---|---|---|---|---|
| EMA pullback | stop past the pullback low, take profit at the prior swing high, then trail with the 20 EMA | Connors & Raschke, *Street Smarts* (1995), "Holy Grail" (the EMA-trail wording is secondary) | half at the pre-pullback high (floor 1R); chandelier 3 x ATR14 on the rest; BE after the half; exit if the 15m EMA21 < EMA50; flat 15:55 | no target, no BE: out on the first 5m close through the EMA21 |
| | chandelier trail = highest high since entry - 3 ATR | LeBeau & Lucas (1992); Elder, *Come Into My Trading Room* (2002) | | |
| | partials "as the market makes them available"; fails against the higher timeframe | Grimes, *Art & Science of Technical Analysis* (2012) (secondary) | | |
| MACD divergence | divergence = strongest signal; stop past the latest low; profit at the value zone (EMA13/26), then at the channel line | Elder, *Trading for a Living* (1993) / *New Trading for a Living* (2014) | half at the 5m EMA26 (floor 1R); rest at EMA22 +/- 2.5 ATR22 (channel stand-in); BE after the half; 15-min check kept | one exit when the MACD histogram crosses back through zero against the trade; 15-min check kept |
| | exit when momentum turns (oscillator / force index) | Elder Triple Screen (secondary); Appel (2005) defines MACD, gives no intraday exits | | |
| S/R sweep-reclaim | failed auction rotates through value to the other side of the range | Dalton, *Mind Over Markets* (1990/2013), *Markets in Profile* (2007) | half at the range midpoint (floor 1R), rest at the opposite extreme (session range from 18:00); BE after the half; 15-min check | all at the opposite extreme (floor 1.5R), no BE, 15-min check |
| | failure test should move away at once; partials near the first target | Grimes (2012) (secondary); Crabel (1990) "should work right away" | | |
| | first target the range midpoint, last the opposing liquidity; partial at 1R | ICT-style traders (folklore, no primary text) | | |
| all | fixed-fractional risk on the structural stop | Van Tharp (1999/2007); Elder's 2% rule | = today's sizing, kept in every arm | |
| debated | BE at +1R has no primary source (Grimes / LeBeau say early BE cuts expectancy); partials lower expectancy, reduce variance | | | |
Sit-out rules were not re-run (d-skip 12-23: 16 rules, 0 pass). 1R scalp / profit locks / plain 2nd target / trend filters /
regime sizing were not re-tested (TESTED_AND_REJECTED).

## Book and member table ($250 a trade, costs in; FRESH = Oct 17-Dec 22, shown only)
| arm | trades/wk 21-25 / 2026 H1 | PF 21-25 / H1 / Jul-Oct | net $ 21-25 / H1 / Jul-Oct / fresh | $/month 21-25 / H1 / Jul-Oct | max DD $ (21-25) | win % 21-25 / H1 | CG-1 | live rule |
|---|---|---|---|---|---|---|---|---|
| **BOOK today** | 4.98 / 4.22 | 1.13 / 3.06 / 2.18 | 19,000 / 21,326 / 4,884 / 5,000 | 377 / 3,586 / 1,377 | 12,810 | 37 / 54 | FAIL: es | (base) |
| BOOK native A | 5.22 / 4.37 | 0.92 / 1.90 / 1.16 | -10,600 / 8,946 / 802 / 1,246 | -210 / 1,505 / 226 | 18,911 | 42 / 55 | FAIL: periods, sharpe, es, neighbours | NO |
| BOOK native B (= best-mix: H1 picked B for all 3) | 5.21 / 4.29 | 0.95 / 2.45 / 0.99 | -6,481 / 14,699 / -44 / -1,136 | -128 / 2,472 / -12 | 17,839 | 30 / 36 | FAIL: periods, sharpe, es, neighbours, month | NO |
| EMA today | 2.53 / 2.32 | 1.08 / 2.57 / 3.25 | 5,571 / 8,368 / 3,852 / 2,134 | 110 / 1,407 / 1,086 | 11,088 | 49 / 60 | FAIL: placebo (side 0.065), es | (base) |
| EMA native A | 2.53 / 2.32 | 0.81 / 1.76 / 1.67 | -12,790 / 4,492 / 1,496 / 423 | -253 / 756 / 422 | 15,977 | 38 / 52 | FAIL: 6 of 6 | NO |
| EMA native B | 2.53 / 2.32 | 0.85 / 2.89 / 1.67 | -7,185 / 9,215 / 990 / -1,791 | -142 / 1,550 / 279 | 13,032 | 27 / 28 | FAIL: periods, placebo, sharpe, es, neighbours | NO (H1 only) |
| MACD today | 1.57 / 1.12 | 1.15 / 3.78 / 1.24 | 8,616 / 9,879 / 394 / 1,376 | 171 / 1,661 / 111 | 10,777 | 19 / 38 | FAIL: placebo (side 0.060) | (base) |
| MACD native A | 1.57 / 1.12 | 1.04 / 1.34 / 0.45 | 1,359 / 868 / -908 / 38 | 27 / 146 / -256 | 7,257 | 47 / 55 | FAIL: periods, placebo, sharpe, es | NO |
| MACD native B | 1.57 / 1.12 | 0.92 / 1.76 / 0.45 | -2,702 / 1,686 / -900 / -66 | -54 / 284 / -254 | 6,880 | 33 / 48 | FAIL: 6 of 6 | NO |
| S/R today | 1.50 / 1.12 | 1.10 / 3.95 / 1.90 | 4,522 / 5,438 / 1,208 / 695 | 90 / 914 / 340 | 3,323 | 36 / 66 | FAIL: es | (base) |
| S/R native A | 1.50 / 1.12 | 1.08 / 2.74 / 1.26 | 3,131 / 3,553 / 384 / 528 | 62 / 598 / 108 | 3,915 | 45 / 62 | FAIL: sharpe (0.92), es | NO |
| S/R native B | 1.50 / 1.12 | 1.08 / 2.26 / 0.95 | 3,799 / 4,002 / -94 / 286 | 75 / 673 / -26 | 5,122 | 30 / 45 | FAIL: periods, sharpe, es, neighbours | NO |
Members are shown without the one-position rule (each member's own selection); the book applies one position after the re-sim.

## CG-1 detail
| arm | placebo side / time p | DSR (n=1) | ES net $ (MES, 2025-04 -> 12-22) | neighbours 2021-25 $ (stop x0.8 / x1.25) | best month share |
|---|---|---|---|---|---|
| BOOK today | 0.005 / 0.005 | 0.999 | -1,650 | 13,927 / 17,858 | 15% |
| BOOK native A | 0.045 / 0.015 | 0.531 | -12,104 | -11,796 / -10,355 | 8% |
| BOOK native B | 0.020 / 0.015 | 0.716 | -3,793 | -9,933 / -7,409 | 79% |
| EMA today / A / B | 0.065 / 0.030 ; 0.27 / 0.53 ; 0.090 / 0.070 | 0.959 / 0.209 / 0.559 | -5,164 / -9,121 / -4,298 | 6,209 / 6,707 ; -12,134 / -12,273 ; -7,047 / -6,665 | 20% / n.a. / 4% |
| MACD today / A / B | 0.060 / 0.040 ; 0.30 / 0.020 ; 0.25 / 0.36 | 0.973 / 0.622 / 0.357 | 6,077 / -3,328 / -75 | 7,487 / 7,107 ; 2,447 / 787 ; -1,766 / -3,872 | 32% / 1% / n.a. |
| S/R today / A / B | 0.005 / 0.005 ; 0.010 / 0.005 ; 0.020 / 0.005 | 0.981 / 0.923 / 0.874 | -1,958 / -87 / -151 | 415 / 3,536 ; 447 / 3,158 ; -372 / 3,547 | 15% / 19% / 23% |
Placebo = own simulator with the arm's management (PREREG): 200 random-side and 200 random-time shuffles of the same entries.
The book today reproduces s-live-cg1's verdict (fails ES only).

## MFFU payout sim (all days since 2021 / 2026 days only; B50 $500 a trade, others $250)
| arm | B50 eval pass | B50 median days | B25 pass | Rapid 25K pass | funded 25K 1st payout | funded 25K blown before payout | owner $/month (funded 25K) |
|---|---|---|---|---|---|---|---|
| BOOK today | 38% / 74% | 6 / 8 | 40% / 78% | 12% / 57% | 26% / 77% | 74% / 23% | $63 / $349 |
| BOOK native A | 27% / 58% | 16 / 16 | 26% / 62% | 9% / 34% | 23% / 58% | 77% / 42% | $37 / $180 |
| BOOK native B | 26% / 46% | 10 / 12 | 28% / 49% | 3% / 7% | 16% / 38% | 81% / 55% | $25 / $76 |
| EMA today / A / B | 36/66 ; 18/53 ; 20/38 % | 9/12 ; 23/25 ; 16/20 | 35/67 ; 17/52 ; 20/38 % | 3/19 ; 2/16 ; 0/1 % | 20/64 ; 16/57 ; 5/20 % | 79/34 ; 83/40 ; 84/56 % | 34/169 ; 19/116 ; 7/28 |
| MACD today / A / B | 39/65 ; 12/13 ; 14/21 % | 11/13 ; 43/40 ; 29/36 | 39/62 ; 11/7 ; 12/15 % | 3/12 ; 7/3 ; 0/1 % | 23/57 ; 27/21 ; 10/18 % | 74/36 ; 64/60 ; 77/58 % | 38/120 ; 22/15 ; 11/20 |
| S/R today / A / B | 34/68 ; 26/45 ; 31/46 % | 32/31 ; 33/35 ; 22/28 | 30/64 ; 22/40 ; 30/43 % | 27/61 ; 5/6 ; 6/9 % | 44/91 ; 35/63 ; 28/50 % | 55/8 ; 60/22 ; 70/43 % | 71/268 ; 43/98 ; 43/86 |
Prices for the read: Builder 50K $91.80, Builder 25K $63, Rapid 25K $97.20 (owner prices). No open-loss (MAE) data: s-prop's
default MAE -0.5R is used, the same for every arm.

## Honest limits
- Partials split the position in exact halves ($ math allows half a micro); at 2-6 micros a real split rounds.
- Elder's channel is approximated by EMA22 +/- 2.5 ATR22; Dalton's "other side" by the session range since 18:00 (the swept
  level's own range is not stored in the entry file). Both are stated in the PREREG before the run.
- Exits use 5m bars for EMA and S/R and 1m for MACD in 2026 (the live member code's resolution), so 2021-25 stays a 5m test.
- One-position in the book can change which entries are taken when exits move (it does: native A 1,146 vs 1,092 trades
  2021-25). Members alone keep exactly the same entries.

## Files / re-run (~10 min, 4 CPUs)
`native.py check` (replication), `NPL=200 PATHS=2000 native.py run` -> results.json, `table.py` -> tables.md. Log: run_log.txt.
