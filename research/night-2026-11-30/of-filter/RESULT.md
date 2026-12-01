# Lane of-filter: real order flow as a filter on LIT and ATLAS (2026-12-01, paper research only)

Pre-registered in DESIGN.md before the run (plus one dated addendum before the follow-up). Nothing live changed.

## Plain answer
- **No order-flow filter is proven to make LIT or ATLAS more money. Verdict: WATCH, not a card.**
- Real tick order flow only exists for **2026-09-27 to 2026-11-26** (53 day files, 44 sessions, quote-rule side 100%).
  There is **none for 2026 Jan-Jun and none for 2021-25**, so the owner's proof rule (pick on H1, check Jul-Oct and 2021-25) cannot be met
  on real order flow. In those 8.5 weeks there are only **17 LIT and 32 ATLAS trades**.
- 0 of 12 pre-registered tests pass (Holm p >= 0.82). Absorption at the sweep (the classic footprint read) shows up on 13 of 17 LIT and
  28 of 32 ATLAS trades, so it barely separates anything.
- One sign is consistent: **ATLAS, skip the trade when aggressive flow between the sweep low/high and the entry runs against it (F4).**
  On real ticks: +$256/month (first half) and +$473/month (second half) at ATLAS's $250 a trade. It skipped 4 trades (0, -1, -1, -1R). Raw p 0.07, Holm 0.82.
  On the price-bar proxy over history: +$86/month in 2026 H1 (2 trades skipped), +$100/month Jul-Nov, +$30/month in 2021-25 (18 of 1,112 trades skipped, p 0.21).
  The proxy matches the real ticks badly (it agreed on 1 of 4 real skips), and the Jul-Nov proxy skips fall inside the window where the idea was chosen.
  So the clean evidence is 2 trades in H1 and a weak p 0.21 in 2021-25. That is too thin for a live change.
- LIT: every skip filter costs money in the first half (-$2.2k to -$7.2k a month at $500 a trade) because the skipped trades include
  big winners (10-13 +5.5R, 10-01 +5.5R). This repeats the 2026-11-23 proxy finding: LIT's "flow against" trades are its best ones.

## Data used (exact)
- OF: engine/ofsum day files (scratchpad/ofv5/data/pc_days): NQ_bars5m (o,h,l,c,vol,buy,sell,unk,n,b10,b20,b50,bth,sac,sruns),
  NQ_fp5m (footprint: price level, sell vol, buy vol), NQ_meta. Range 2026-09-27 .. 2026-11-26. No depth (DOM) files.
- Trades: LIT research/lab/backtest_live.json + research/strats_refresh/lit.json (live settings, parity checked);
  ATLAS research/anatomy/trades_atlas.json + research/strats_refresh/atlas.json. Costs in (stored R). LIT priced at $500 a trade, ATLAS at the stored $250.
- Sweep-extreme bar found in the OF bars at the stored price: LIT 15/17 exact (median error 0 ticks), ATLAS 31/32 (median 1 tick).
  Only bars that had closed before the entry were used.
- The real 5m delta vs the BVC price-bar proxy (12,028 bars): correlation 0.55, same sign 75%.

## Results, real ticks (A = Sep 27-Oct 26, B = Oct 27-Nov 26; $/month, change vs baseline in brackets)
| test | A $/mo | B $/mo | all $/mo | PF | trades/wk | max DD | Builder 50K pass/fail % (20 sessions) | perm p | Holm |
|---|---|---|---|---|---|---|---|---|---|
| LIT baseline | +9,548 | -1,908 | +3,559 | 3.16 | 1.93 | -2,090 | LIT+ATLAS 56.8 / 43.2 | | |
| LIT F1 absorbed only | +7,316 (-2,232) | -1,444 (+464) | +2,737 | 3.36 | 1.48 | -1,582 | 65.9 / 22.7 | 0.50 | 1.0 |
| LIT F2 skip blocks against | +2,312 (-7,236) | -981 (+927) | +591 | 1.56 | 0.91 | -2,094 | 45.5 / 13.6 | 0.82 | 1.0 |
| LIT F3 absorbed x1.5 | +13,205 (+3,657) | -2,630 (-722) | +4,928 | 3.21 | 1.93 | -2,881 | 56.8 / 43.2 | 0.50 | 1.0 |
| LIT F4 skip leg delta against | +9,548 (0) | -1,073 (+835) | +3,996 | 4.43 | 1.59 | -1,176 | 65.9 / 18.2 | 0.13 | 1.0 |
| LIT F5 CVD divergence only | +5,640 (-3,908) | -835 (+1,073) | +2,256 | 4.11 | 1.02 | -914 | 61.4 / 13.6 | 0.38 | 1.0 |
| LIT F6 skip stacked imbalance | +6,786 (-2,762) | -1,908 (0) | +2,241 | 2.36 | 1.82 | -2,090 | 56.8 / 43.2 | 1.0 | 1.0 |
| ATLAS baseline | +3,285 | +2,061 | +2,645 | 2.36 | 3.64 | -1,627 | | | |
| ATLAS F1 absorbed only | +3,540 (+255) | +2,295 (+234) | +2,889 | 2.70 | 3.18 | -1,371 | 56.8 / 43.2 | 0.15 | 1.0 |
| ATLAS F2 skip blocks against | +703 (-2,582) | +2,594 (+533) | +1,692 | 3.51 | 1.48 | -516 | 63.6 / 13.6 | 0.22 | 1.0 |
| ATLAS F3 absorbed x1.5 | +5,055 (+1,770) | +3,209 (+1,148) | +4,090 | 2.46 | 3.64 | -2,313 | 56.8 / 43.2 | 0.15 | 1.0 |
| ATLAS F4 skip leg delta against | +3,541 (+256) | +2,534 (+473) | +3,015 | 2.92 | 3.18 | -1,113 | 56.8 / 43.2 | 0.07 | 0.82 |
| ATLAS F5 CVD divergence only | +4,032 (+747) | -79 (-2,140) | +1,883 | 3.19 | 1.82 | -1,026 | 56.8 / 34.1 | 0.25 | 1.0 |
| ATLAS F6 skip stacked imbalance | +2,296 (-989) | +2,061 (0) | +2,173 | 2.12 | 3.41 | -1,627 | 56.8 / 43.2 | 0.77 | 1.0 |
+1 tick each side changes no sign (results.json "ALL_+1tick"). ATLAS F3 is mostly leverage: 28 of 32 trades get x1.5 and the max DD goes from -$1,627 to -$2,313.
The eval column covers 44 sessions only, and the lower fail rates (LIT F1/F4/F5, ATLAS F2) come from cutting B-half losers after giving up A-half winners.

## Follow-up, price-bar proxy of ATLAS F4 on history (DESIGN addendum, one test)
| span | baseline $/mo | P-F4 $/mo | skipped | skipped mean R | PF | trades/wk | max DD | Builder 50K pass/fail % (ATLAS alone, $500) | placebo p |
|---|---|---|---|---|---|---|---|---|---|
| 2026 H1 | 4,227 | 4,313 (+86) | 2 | -1.04 | 3.01 -> 3.14 | 4.29 | -1,533 | 88.9/11.1 -> 94.4/5.6 | 0.045 |
| 2026 Jul-Nov | 2,077 | 2,177 (+100) | 2 | -1.03 | 2.37 -> 2.53 | 3.10 | -1,627 -> -1,373 | 76.7/23.3 -> 83.3/16.7 | 0.069 |
| 2021-25 | 285 | 315 (+30) | 18 | -0.34 | 1.09 -> 1.10 | 5.04 | -11,935 -> -10,951 | 29.9/70.1 -> 32.7/67.3 | 0.21 |
It meets the addendum's numeric bar, but it is not a card: (1) the proxy agrees with the real tick rule on only 1 of 4 skips; (2) both Jul-Nov skips are inside the
window where F4 was chosen; (3) 2 skipped trades in H1 is a knife edge (a skip of one +R winner flips it); (4) counting all 13 tests, Holm is far above 0.10.

## Next (honest)
- Let PREREG_ticks OF1/OF2 run by themselves at 60 tick days, as frozen. This lane's early look is not that gate.
  For the record: on 44 days OF1 (absorbed only) costs LIT -$2.2k in A, and OF2 (skip blocks against) costs LIT -$7.2k in A.
- Keep ATLAS F4 (real ticks) as a WATCH line. Re-score it only on tick days recorded after 2026-11-26, with the rule frozen as in DESIGN.md.
  It needs at least 20 new flagged trades before anyone looks at it again. At the current rate (about 1 flagged ATLAS trade a fortnight) that is many months away.
- For the lead, a TESTED_AND_REJECTED line: "2026-12-01 OF as a filter on LIT/ATLAS (night-research/of-filter): 6 frozen real-tick filters x 2 bots on 44
  tick sessions (17 LIT / 32 ATLAS trades): 0 of 12 pass (Holm >= 0.82). LIT skip filters cost -$2.2k to -$7.2k/mo in the first half (they cut big winners).
  ATLAS leg-delta skip +$256/+$473/mo, 4 trades. Its bar proxy is +$86/+$100/+$30/mo H1/Jul-Nov/2021-25 on 2/2/18 skips and matches the ticks on 1 of 4: WATCH only."
