# s-london (Foundry wave 4, night 12-23): the London-session family - RESULT

**Plain words: 0 STRONG, 0 WATCH, 9 FAIL.** No London-session rule makes money in every period
once costs are in. The Asia-box break held to the NY open, the London-trend pullback at the NY open, the London extreme as the NY
target, Raschke's first hour at 03:00, and each of them with ES confirmation (plus O1 + ES) all lose at least one period. Nothing
changes live. PREREG commit 18c03d27 (committed alone, before any run); 36 variants.

All $ at $250 risk a trade (size follows the stop), costs in ($1.90 a micro round trip + 1 tick every fill), NQ 5m.
Periods P1-P3 + fresh: 2021-10..2025-12 / 2026 H1 / 2026 Jul1-Oct16 / fresh Oct17-Dec17. ES-confirmed rows (E) exist only from
2025-05 (ES 5m starts 2025-04-14): their P1 = 2025 May-Dec. Every trade closes the same CME day: fits every MFFU account.

| id | rule | net $ P1 / P2 / P3 / fresh | $/month | PF | trades/wk | max DD (all) | placebo p side / time | DSR | ES 2025 Apr-Dec | neighbours 2021-25 net | verdict |
|---|---|---|---|---|---|---|---|---|---|---|---|
| L1 | Asia box break (5m close beyond 19:00-03:00 box, 03:00-04:55) held to the NY open, stop beyond the box's other side | -1,351 / -457 / +2,576 / -526 | -27 / -77 / +726 / -258 | 0.98 / 0.913 / 2.116 / 0.672 | 3.3 / 3.1 / 3.1 / 2.0 | $8,980 | 0.8408 / 0.6219 | 0.0014 | -2,901 | -4,448 / +3,975 | FAIL |
| L2 | London trend >= 0.25 ATR, buy/sell the 50% pullback of the London range 09:30-11:00, stop beyond the London extreme, flat 15:55 | -4,151 / +1,281 / +103 / -504 | -82 / +215 / +29 / -248 | 0.888 / 1.319 / 1.081 / 0.512 | 1.1 / 1.2 / 0.9 / 0.8 | $6,053 | 0.6567 / 0.6418 | 0.0226 | -922 | -2,371 / -2,759 | FAIL |
| L3 | London trend >= 0.25 ATR, with it at 09:30, target = the London extreme (>= 0.10 ATR away), stop beyond the other extreme | -679 / +1,132 / +407 / +549 | -13 / +190 / +115 / +270 | 0.942 / 1.88 / 2.184 / 2.097 | 0.8 / 1.1 / 0.8 / 1.0 | $2,613 | 0.199 / 0.2239 | 0.0523 | -988 | -1,240 / -356 | FAIL |
| L5 | Raschke first hour at 03:00: stop entry beyond the 03:00-04:00 range on the side the hour closed, stop the other side, flat 11:30 | +13,374 / +5,688 / -406 / -2,363 | +265 / +957 / -114 / -1,160 | 1.089 / 1.303 / 0.966 / 0.642 | 4.0 / 4.1 / 4.5 / 4.1 | $13,699 | 0.0348 / 0.3284 | 0.0195 | -9,507 | +1,194 / +14,624 | FAIL |
| L1E | L1 + ES also closed beyond its own Asia box the same side first | -1,830 / -562 / +2,241 / +471 | -231 / -94 / +632 / +231 | 0.695 / 0.854 / 2.913 / 1.778 | 2.1 / 2.0 / 1.7 / 1.1 | $2,847 | 0.5622 / 0.4378 | 0.0174 | -2,192 | -1,189 / -1,388 | FAIL |
| L2E | L2 + ES London move same side >= 0.25 ES ATR | -999 / +814 / +589 / -602 | -126 / +137 / +166 / -296 | 0.768 / 1.231 / 2.141 / 0.2 | 0.8 / 1.0 / 0.6 / 0.5 | $2,163 | 0.3731 / 0.4229 | 0.0289 | -364 | -63 / -700 | FAIL |
| L3E | L3 + ES London move same side >= 0.25 ES ATR | -25 / +595 / +161 / +82 | -3 / +100 / +45 / +40 | 0.985 / 1.462 / 1.502 / 1.164 | 0.7 / 1.0 / 0.7 / 0.7 | $735 | 0.1443 / 0.1393 | 0.1371 | +106 | -66 / +26 | FAIL |
| L5E | L5 + ES first hour closed the same direction | -9,575 / +3,388 / -2,853 / -854 | -1,209 / +570 / -804 / -419 | 0.603 / 1.199 / 0.728 / 0.832 | 3.7 / 3.7 / 3.8 / 3.4 | $11,371 | 0.2886 / 0.6816 | 0.0051 | -7,919 | -9,857 / -5,538 | FAIL |
| O1E | s-overnight O1 exactly + ES London move same side >= 0.25 ES ATR | +80 / +621 / -277 / +1,086 | +10 / +104 / -78 / +533 | 1.017 / 1.152 / 0.761 / 2.064 | 1.2 / 1.4 / 1.2 / 1.4 | $1,663 | 0.209 / 0.2388 | 0.0458 | +246 | +2,355 / +83 | FAIL |

## Eval (Builder 50K $91.80 / 25K $63-$43; 2026 H1 starts, pass % / median days; '-' = no eval finished) and correlation
- L1: 50K -, 25K 21.1% / 62 days; corr LIT -0.006 / ATLAS 0.107
- L2: 50K -, 25K 25.0% / 18 days; corr LIT 0.044 / ATLAS 0.029
- L3: 50K -, 25K 100.0% / 174 days; corr LIT 0.044 / ATLAS 0.037
- L5: 50K 25.8% / 11 days, 25K 35.9% / 4 days; corr LIT 0.042 / ATLAS 0.17
- L1E: 50K 100.0% / 114 days, 25K 29.7% / 90 days; corr LIT 0.002 / ATLAS 0.01
- L2E: 50K -, 25K 33.3% / 18 days; corr LIT 0.028 / ATLAS 0.065
- L3E: 50K -, 25K -; corr LIT 0.051 / ATLAS 0.043
- L5E: 50K 28.9% / 17 days, 25K 28.9% / 4 days; corr LIT 0.047 / ATLAS 0.068
- O1E: 50K -, 25K 25.8% / 30 days; corr LIT 0.049 / ATLAS 0.073

## The 3 closest and why they fail
1. **L3 London extreme as the NY target:** wins all three 2026 windows (+$190 / +$115 / +$270 a month, PF 1.88 / 2.18 / 2.10) but
   loses 2021-25 (-$679, PF 0.94), both neighbours lose 2021-25 (-$1,240 / -$356), placebo p 0.20 / 0.22, ES 2025 -$988. A 2026-only effect.
2. **O1E = O1 + ES confirmation:** the ES filter does NOT rescue O1: 2025 May-Dec +$80 (PF 1.02), Jul-Oct now LOSES (-$277), placebo
   0.21 / 0.24, DSR 0.05. Fewer trades, no better edge.
3. **L5 Raschke first hour at 03:00:** +$13.4k over 2021-25 (PF 1.09) and +$957 a month in 2026 H1, side placebo p 0.035, but loses
   Jul-Oct (-$114/mo) and fresh (-$1,160/mo), ES 2025 -$9.5k, DSR 0.02. The usual flip: worked until mid-2026, stopped.

ES confirmation made 3 of 5 rules worse (L1, L5, O1) and the other 2 only smaller; it is not the missing piece.
Eval: no rule passes reliably (best 25K 36% L5, which then loses the second half of 2026); L1E's 50K 100% is 114 days = stalls, not a pass.

## Why each failed (the gauntlet checks)
- L1: net<=0 or PF<1.15 in 2021-10..2025-12, 2026H1, FRESH Oct17-Dec17; placebo p side 0.8408 / time 0.6219; DSR 0.0014; ES 2025 Apr-Dec net -2901; neighbour 2021-25 net -4448 / +3975; top month share 7.708
- L2: net<=0 or PF<1.15 in 2021-10..2025-12, 2026Jul1-Oct16, FRESH Oct17-Dec17; placebo p side 0.6567 / time 0.6418; DSR 0.0226; ES 2025 Apr-Dec net -922; neighbour 2021-25 net -2371 / -2759; top month share None
- L3: net<=0 or PF<1.15 in 2021-10..2025-12; placebo p side 0.199 / time 0.2239; DSR 0.0523; ES 2025 Apr-Dec net -988; neighbour 2021-25 net -1240 / -356; top month share 0.652
- L5: net<=0 or PF<1.15 in 2021-10..2025-12, 2026Jul1-Oct16, FRESH Oct17-Dec17; placebo p side 0.0348 / time 0.3284; DSR 0.0195; ES 2025 Apr-Dec net -9507
- L1E: net<=0 or PF<1.15 in 2021-10..2025-12, 2026H1; placebo p side 0.5622 / time 0.4378; DSR 0.0174; ES 2025 Apr-Dec net -2192; neighbour 2021-25 net -1189 / -1388; top month share 3.775
- L2E: net<=0 or PF<1.15 in 2021-10..2025-12, FRESH Oct17-Dec17; placebo p side 0.3731 / time 0.4229; DSR 0.0289; ES 2025 Apr-Dec net -364; neighbour 2021-25 net -63 / -700; top month share None
- L3E: net<=0 or PF<1.15 in 2021-10..2025-12; placebo p side 0.1443 / time 0.1393; DSR 0.1371; neighbour 2021-25 net -66 / +26; top month share 0.905
- L5E: net<=0 or PF<1.15 in 2021-10..2025-12, 2026Jul1-Oct16, FRESH Oct17-Dec17; placebo p side 0.2886 / time 0.6816; DSR 0.0051; ES 2025 Apr-Dec net -7919; neighbour 2021-25 net -9857 / -5538; top month share None
- O1E: net<=0 or PF<1.15 in 2021-10..2025-12, 2026Jul1-Oct16; placebo p side 0.209 / time 0.2388; DSR 0.0458; top month share 1.144

## Skipped (already tested, not re-run; PREREG section 1)
Asia box stop-entry break with a 1x box target (ORB), London ORB either side, London killzone reversal / AMD / CISD / NY reversal of
the London H/L (ICT), London move faded at the NY open (11-17 hunt), O1 unfiltered (s-overnight), popular ICT London breakout.

## Re-run
`python -X utf8 research/foundry/s-london/run.py` (~35 min with placebos; `--quick` 8 min) then `python research/foundry/s-london/report.py`.
