# WAVE 1211 ml-meta: RESULT: REJECT (no model skips losers out of sample; every skip gate costs money somewhere)

**LIT:** the models can't tell LIT winners from losers at all (out-of-sample AUC 0.51 / 0.50, permutation p 0.31 / 0.42). A skip gate would have cut **-$2,270 to -$2,860** from Jul-Oct 16 2026 ($250 a trade).
**ATLAS:** the models look "skilled" (AUC 0.60, p 0.005), but all of that comes from knowing WHICH member fired. The member alone scores AUC 0.63, better than the full model. MACD wins 23% of the time but earns the most per trade, so a win-rate model skips the trades that pay. Gate: **-$6.1k in 2026 H1**, +$1.0k in H2.
**Pooled LIT+ATLAS:** the same story. Gate: -$8.1k ATLAS 2026 H1, -$1.8k H2. LIT trades are never skipped.
**Eval speed:** no gate helps. The 25K ($250 a trade) pass rate in 10 days drops from 55% to 43-50% (ATLAS) and from 32% to 26% (LIT).
**Lesson for the other lanes:** for both strategies, a winning trade is not the same as a paying trade. ATLAS trades WITH the 1h trend win more often (55% vs 49% in 2026) but pay less ($195 vs $266 a trade). Any filter judged on win % will cut money.
Nothing to wire, nothing needs the owner. Same verdict as the 2026-10-23 meta-label study, now with the owner's EMA / MACD / level features and data to Dec 3.

Design pre-registered in `DESIGN.md` (commit 9c2415aa, before any fit). 6 variants (LIT / ATLAS / pooled x logistic / boosting), Bonferroni alpha 0.0083.
Code: `gen_lit.py` (live LIT through engine/lit.run_x to 2026-12-03), `features.py` (shared WAVE 1211 feature set, closed bars only;
cut-data check on 20 trades: OK), `run.py` (purged monthly walk-forward, 2-day embargo, first test month once 150 trades are in the training set).
Trades: LIT 618 (2022-01-11..2026-12-03), ATLAS 1,124 (book atlas_fresh_fixed, to 2026-12-02); the first 60 sessions (late 2021) are dropped as indicator warm-up.
$ = every trade at a fixed **$250 risk** (LIT book cost restated to MFFU $1.90/micro; ATLAS also with the measured +4.9 ticks/entry = "meas").

## Skill (out of sample, all walk-forward trades)
| variant | OOS trades | AUC | Brier skill vs base rate | perm p (Bonferroni 0.0083) | verdict |
|---|---|---|---|---|---|
| LIT logistic | 459 | 0.509 | -0.105 | 0.31 | no skill |
| LIT boosting | 459 | 0.499 | -0.083 | 0.42 | no skill |
| ATLAS logistic | 956 | 0.602 | +0.006 | 0.005 | "skill" = member mix (member alone 0.628) |
| ATLAS boosting | 956 | 0.598 | +0.003 | 0.010 | same, fails Bonferroni |
| POOLED logistic | 1,586 | 0.590 | -0.007 | 0.005 | same |
| POOLED boosting | 1,586 | 0.574 | -0.001 | 0.010 | same |
ATLAS AUC by span (logistic): 2021-25 0.60, **2026 H1 0.44 (worse than a coin)**, 2026 H2 0.67. Member-only model: 0.63 / 0.54 / 0.64 (`atlas_mechanical.json`).

## Money: all trades vs skip gate (bottom 25% of predicted win chance skipped), $250 a trade
| strategy / span | all: trades/wk, win %, PF, net $, $/mo, max DD | best gate (which) | gate net $ change | random-skip placebo p |
|---|---|---|---|---|
| LIT 2021-25 (OOS from 2023-05) | 2.4/wk, PF 0.94, -$2,351, -$73/mo, DD -$6,464 | logistic: PF 1.04, +$1,071 | +$3,422 | 0.20 |
| LIT 2026 H1 (pick) | 3.1/wk, PF 3.34, +$16,785, $2,823/mo, DD -$1,939 | logistic PF 4.03 | -$469 | 0.09 |
| LIT 2026 Jul-Oct 16 (check) | 2.6/wk, PF 2.61, +$7,380, $2,080/mo, DD -$1,282 | logistic PF 2.40 | **-$2,270** | 0.73 |
| LIT 2026 Oct 17-Dec 3 (forward) | 1.5/wk, PF 0.03, **-$1,563**, 10 trades | no skips (logistic) | $0 | - |
| ATLAS 2021-25 (OOS from 2022-10) | 4.6/wk, PF 1.01, +$1,683 (meas -$9,311), DD -$12,417 | logistic PF 1.05 | +$2,250 | 0.33 |
| ATLAS 2026 H1 | 4.0/wk, PF 2.95, +$23,822, $4,006/mo, DD -$1,278 | logistic PF 2.78 | **-$6,129** | 0.80 |
| ATLAS 2026 H2 (Jul-Dec 2) | 3.1/wk, PF 2.92, +$14,311, $2,792/mo, DD -$1,303 | logistic PF 3.39 | +$1,038 (4 skips) | 0.006 |
Gates are never better in every span, and that is the pre-registered bar (2). Full numbers per variant: `results.json`.

## Eval speed (rolling daily starts, 2026; Builder 25K +$1,500 / $1,000 EOD trailing at $250 a trade; 50K +$3,000 / $2,000 at $500)
| book | pass % in 10 days | fail % in 10 | pass % in 30 | fail % in 30 | median days to pass |
|---|---|---|---|---|---|
| LIT all trades, 25K | 31.7 | 11.2 | 44.2 | 43.8 | 7.5 |
| LIT logistic gate, 25K | 25.8 | 2.9 | 49.6 | 28.8 | 13 |
| ATLAS all trades, 25K | 55.0 | 9.6 | 76.7 | 18.3 | 7 |
| ATLAS logistic gate, 25K | 50.4 | 7.9 | 76.7 | 18.3 | 8 |
| LIT+ATLAS one account, 25K | 65.8 | 23.3 | 72.1 | 27.1 | 5 |
| same, logistic gate | 58.3 | 25.0 | 67.5 | 32.1 | 5 |
50K at $500 a trade gives the same percentages, because target and drawdown scale with the size. The LIT gate slows passes (median 7.5 -> 13 days) in exchange for fewer fails. That trade is NOT faster evals; the owner wants 7-10 days.

## What is new vs TESTED_AND_REJECTED
- 2026-10-23 meta-labeling: size only, data to Oct 16, old ATLAS book. Here: a skip gate, the owner's EMA / MACD / RSI / ADX /
  S-R feature set, data to Dec 3, ATLAS's current book, plus a pooled model. The answer is the same.
- New fact: the ATLAS "skill" in both studies is the member mix. Predicting win % works against $ (MACD: 23% wins, +$74 a trade; EMA: 50% wins, +$33 a trade).
- Descriptive only (no rule picked; `results.json` univariate): ATLAS with-trend trades win 42% vs 27% (2021-25) and 55% vs 49% (2026), but pay $3 vs $25 and $195 vs $266 a trade. LIT is the same: counter-trend (by the 1h EMA stack) wins more often and pays about the same. A trend filter on win % would remove money.

Proposal: none. Re-run when LIT has about 150 more 1m trades. If anyone tries ML again, the label must be $ (R), not win / lose, and it must be checked against a member-only baseline.
