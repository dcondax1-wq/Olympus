# d-risk RESULT: pro risk + trade-management habits vs live, through the MFFU rules (paper only)

Pre-registered: PREREG.md 07b90fd0 + addendum A eb079372, both committed before any rule result. Code: regen.py (live LIT twin
2021-10 -> 2026-12), build.py (trade table + replays), run.py (MFFU accounts, 2,000 block-bootstrap paths, seed 23), table.py.
Full table (11 rules x 3 accounts, every metric, each cell 2026 Jan-Jun / 2026 Jul-Dec / 2021-25): RESULT_TABLE.md.

## Verdict: NO rule beats live in both 2026 and 2021-25. Live risk handling stays. No owner card.

Payout $/month change vs live (Monte Carlo 6-month slot, net of fees), Jan-Jun 26 / Jul-Dec 26 / 2021-25:

| rule | Builder 50K combo | Builder 25K combo | Rapid EOD 25K | read |
|---|---|---|---|---|
| daily loss stop 1R | -172 / -127 / +4 | -58 / -35 / +3 | -698 / -200 / -3 | cuts the next-trade winners; fails |
| daily loss stop 2R | -6 / 0 / +1 | +4 / 0 / 0 | +36 / 0 / 0 | almost never fires (LIT max 1 a day): same as live |
| max 1 trade a day | -498 / -201 / +7 | -222 / -68 / +4 | -2,203 / -249 / -2 | worst rule: drops the ATLAS winners |
| max 2 trades a day | +58 / -26 / +1 | +29 / -5 / 0 | -104 / -41 / -4 | noise |
| stop after the 1st win | +19 / -23 / 0 | +8 / -15 / 0 | -656 / -64 / -11 | fails |
| half size after 2 losses | -64 / -74 / +21 | -54 / -27 / +14 | -340 / -194 / +1 | blow-ups 44% -> 0%, but see note 1 |
| x1.5 on A+ (daily bias) only | -21 / +35 / -11 | -40 / +28 / -7 | -559 / +131 / -1 | more blow-ups (B25 Jul-Dec 1.9% -> 8%) |
| scale out half at 1R + BE | -108 / -164 / +10 | -23 / -61 / +5 | -1,003 / -385 / +2 | kills the big winners (note 2) |
| 60-min time stop | +16 / -163 / +2 | +27 / -76 / +1 | +99 / -322 / -14 | fails Jul-Dec hard |
| VIX-scaled size | -77 / +24 / -6 | -27 / +19 / -5 | -169 / +31 / -6 | fails |

Live baseline payout $/month: Builder 50K combo $749 / $315 / -$38; Builder 25K combo $341 / $124 / -$24; Rapid EOD 25K $2,821 / $579 / -$41.
Holm p for every rule = 1.0 (none is higher in all 3 periods).

## What the numbers say (plain)
1. **Half size after 2 losses** is the only habit that changes blow-up odds a lot (Builder 50K 2021-25: 44% -> 0%), but it does it by
   leaving the eval crawling just above the floor (75% still open after 60 days, median $239 of room left) instead of passing or
   dying, and it earns $27-340 a month LESS in both 2026 halves. Not a fix; it turns deaths into zombies.
2. **Scaling out at 1R** hurts because our money is in the few big targets (LIT up to 8R, ATLAS's runners): per micro, LIT
   $6,721 -> $4,890 and ATLAS $20,287 -> $8,824 over 2021-26. The live one-target rule is right for these strategies.
3. **Time stop 60 min**: per micro LIT $6,721 -> $2,977, ATLAS $20,287 -> $12,803. Slow trades still pay here.
4. **Daily caps / max trades**: LIT already takes max 1 a day and has the weekly stop (2 stops -> half size); extra caps only remove
   ATLAS winners. Daily loss 2R and max 2 a day are the same as live in practice.
5. 2021-25 every row loses money (~-$10 to -$55 a month): no risk habit turns the 2021-25 book profitable; the edge, not the risk
   handling, is the problem there.

## Data checks
- LIT regenerated from live_model.json (656 trades) matches the 12-07 golden book per year (2022-25 within 1 trade; 2026 +$1.3k
  per micro lower: today's live params). ATLAS 1,288 golden trades (tools/atlas_fills.units) + 28 twin trades from 10-26.
- 1R-touch replay vs the engine's own MFE: 653 / 656 agree; vs data/lit_journal.jsonl: 119 / 119.
- Leaderboard near-misses: research/foundry stores no per-trade streams -> not available (as pre-registered).
- Not modelled: open loss inside a trade, cross-account hedging skips, 7-day inactivity, the 01-05 pause (rows assume both bots trade).
