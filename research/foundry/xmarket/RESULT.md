# Cross-market / relative value (foundry lane day-1221-f-xmarket, 2026-12-21): 0 survivors

**Plain words:** 7 published NQ-vs-ES / fear-gauge strategies, tested exactly as the sources write them (PREREG c55c4b94, 22
variants, nothing tuned). **None survives.** None of them is even positive in 3 of the 4 periods. The ES confirmation filter on
the classic opening-range breakout makes it *worse* (2026 H1 +$3,725 without ES, +$918 with it). Nothing live changes.
Big caveat: ES 5m only starts 2025-04-14, so 5 of the 7 can't be tested on 2021-24 yet. Re-run with the same command when the
PC's 5-year history lands. Given how they look on 2025-26, a turnaround is unlikely.

Per 1 micro, $1.90 + 1 tick every fill. Periods: 2021-25 (ES-based: 2025-04-14..12-31 only) | 2026 H1 | Jul 1-Oct 16 | FRESH Oct 17-Dec 17.

| # | Strategy (source) | Trades/wk | PF by period | Net $ by period | Placebo p side / time | DSR | ES check (2025) | Why it fails |
|---|---|---|---|---|---|---|---|---|
| S1 | GGR intraday pairs, 2 sigma (Gatev-Goetzmann-Rouwenhorst 2006) | 0.75 | 0.87 / 2.55 / 0.57 / 0.00 | -123 / +952 / -223 / -427 | 0.89 / 0.35 | 0.03 | +$724 | loses 3 of 4 periods, placebo |
| S2 | ES-confirms-NQ 30-min ORB (Crabel 1990 + Murphy 1991) | 3.13 | 0.91 / 1.09 / 1.07 / 1.97 | -999 / +918 / +330 / +3,250 | 0.30 / 0.10 | 0.11 | -$1,137 | 2025 loses, PF < 1.15 in 2026, placebo, ES loses, best month 51% |
| S3 | Dow Theory non-confirmation at PDH/PDL (Hamilton 1922) | 1.32 | 0.98 / 1.92 / 0.55 / 0.47 | -20 / +1,359 / -630 / -142 | 0.14 / 0.11 | 0.06 | +$50 | loses 3 of 4 periods |
| S4 | Dual momentum NQ vs ES, monthly (Antonacci 2014) | 0.13 | - / 4.73 / 0.70 / 0.05 | 0 / +4,976 / -2,087 / -2,903 | 0.56 / 0.25 | 0.03 | - | needs 12 months of ES: first signal 2026-05; loses both checks |
| S5 | VXN/VIX ratio stretch, long NQ (Whaley 2000; Connors-Alvarez) | 0.13 | 0.30 / 0.71 / - / inf (1 tr) | -1,539 / -355 / 0 / +55 | 0.86 / 0.90 | 0.00 | -$241 | loses everywhere (full 2021-25 data) |
| S6 | GGR daily NQ/ES ratio, 60-day z (GGR; Vidyamurthy 2004) | 0.07 | 0 / 0 / 0 / 0 | -296 / -1,011 / -881 / -334 | - / 0.44 | 0.00 | -$105 | 6 trades, all stopped |
| S7 | Market + VXN same direction, fade next day (Connors-Hayward 2004) | 0.24 | 0.80 / 0.01 / 0.00 / inf (1 tr) | -1,036 / -3,001 / -502 / +503 | 0.99 / 0.89 | 0.00 | -$497 | loses everywhere (full 2021-25 data) |

Neighbours (sensitivity only) are in results.json; none rescues a strategy (e.g. S2 OR 60 min: +$1,063 / +$1,138 / -$1,944 /
+$2,712; S1 1.5 sigma: -$1,335 / -$1,023 / +$445 / +$2,026).

## Closest 3
1. **S2 ES-confirmed ORB**: the only one making money in 2026 (3 of 4 periods positive, 3.1 trades a week), but PF 1.07-1.09 in
   2026 (needs 1.15), 2025 -$999, placebo p 0.30 / 0.10, ES the other way round -$1,137, half the profit from one month. The ES
   filter removes good trades: the plain ORB control made +$3,725 in H1. Eval: 50K pass 11% (median 43 sessions), 25K 38% (25).
2. **S3 Dow non-confirmation**: +$1,359 in 2026 H1 (PF 1.92), then -$630 Jul-Oct and -$142 fresh. A 2026-H1 pattern, like LIT.
3. **S1 GGR intraday**: +$952 in H1 (PF 2.55), loses every other period; 0.75 trades a week.

Correlation with live LIT / ATLAS days: all |r| <= 0.06 (they'd be new money, but there's no money to add).

## Already rejected (not re-run)
NQ/ES lead-lag at the open (2026-11-30 factory, 12-07 lane A1-A3), NQ/ES relative strength at 10:00 and as an ATLAS filter
(11-13 E2, 12-07 lane), ICT SMT trigger with sweep (11-20; the ICT lane owns that version), Connors VIX stretch (12-07 vol lane),
VXN-VIX as a LIT/ATLAS filter (12-01, 12-21 step 4).

## Count and re-run
22 variants (7 x 3 + the S2 control). ES checks are the second-market test, not extra picks.
Re-run on the PC's history (merge into data/ES_5m.csv, data/ES_1d.csv or set QUANT_DATA): `python -X utf8 research/foundry/xmarket/run.py all` (~40 s).
