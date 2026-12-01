# Lane grade: A+/B/C setup score + size maps on LIT and ATLAS. NO (2026-12-01, paper research, nothing live changed)

The owner asked for bigger size on A+ setups and smaller size on B setups. The answer is NO, the same answer as the 2026-11-28
grades study and the four earlier tries. The 4-fact score picked on Jan-Jun 2026 ranks Jan-Jun well, which proves nothing
because that is where it was fitted. It then flips on Jul-Nov: the "A+" trades are the WORST group on both bots. On each bot's
own MFFU eval, every map passes fewer 2-week evals and fails more in Jul-Oct.

Pre-registered in DESIGN.md before any score was computed. Run: `grade.py` (writes results_raw.json + mult.pkl), then
`accounts.py` (writes results_accounts.json). results.json combines both.

## Picked on Jan-Jun 2026 only (top 4 of the candidate facts by |t|, each a yes/no at its H1 median)
- LIT: with the daily trend (t 1.8), sweep depth <= 2.19 ATR, ATR regime <= 0.80, overnight bias AGAINST the trade. CISD
  strength (displacement) and inducements didn't make the top 4 (t -0.5 / +0.3).
- ATLAS: entry before 04:45 ET (London), overnight bias against, daily trend against, stop <= 1.8 ATR.

## Does the grade rank trades? (mean R by grade)
| bot | Jan-Jun (fit) A+ / B / C | Jul-Nov A+ / B / C | 2021-25 A+ / B / C | Spearman H1 / H2 / REF |
|---|---|---|---|---|
| LIT | +1.79 / +0.11 / +0.21 | **-0.25** / +1.05 / +1.02 | +0.14 / +0.02 / -0.08 | +0.13 / **-0.16** / +0.05 |
| ATLAS | +2.22 / +0.27 / +0.48 | **-0.12** / +1.01 / +0.82 | +0.09 / +0.11 / -0.04 | +0.19 / **-0.25** / -0.06 |
New trades since the 11-28 study (Oct 17-Nov 27, small): LIT 7 trades, A+ -0.78R; ATLAS 20 trades, A+ -0.55R vs C +2.33R.

## Money (LIT at the engine's own size, ATLAS at $250 a trade, costs in)
| bot / sizing | Jan-Jun $/mo | Jul-Nov $/mo | 2021-25 $/mo | PF H1 / H2 / REF | trades/wk H1 / H2 | max DD H2 / REF | p (H2) / Holm |
|---|---|---|---|---|---|---|---|
| LIT today (flat) | $5,701 | $1,839 | $25 | 4.98 / 2.49 / 1.01 | 3.1 / 2.2 | -$1,396 / -$19,426 | - |
| LIT M1 1.5/1/0.5 | $8,260 | **$1,159** | $142 | 5.97 / 1.78 / 1.07 | 3.1 / 2.2 | -$1,820 / -$17,704 | 0.98 / 1.0 |
| LIT M2 1.5/1/skip | $8,150 | **$440** | $174 | 6.54 / 1.35 / 1.11 | 2.4 / 1.6 | -$1,820 / -$16,974 | 0.98 / 1.0 |
| ATLAS today (flat) | $4,299 | $2,168 | $292 | 3.01 / 2.37 / 1.09 | 4.3 / 3.2 | -$1,627 / -$11,662 | - |
| ATLAS M1 | $5,476 | **$1,625** | $392 | 3.67 / 1.95 / 1.12 | 4.3 / 3.2 | -$1,919 / -$11,081 | 0.90 / 1.0 |
| ATLAS M2 | $5,109 | **$1,146** | $433 | 4.08 / 1.76 / 1.17 | 2.9 / 2.2 | -$2,826 / -$11,232 | 0.85 / 1.0 |
Every map also loses to its equal-risk flat control in Jul-Nov (e.g. LIT M1 $5,710 vs $9,293 net). 2021-25 is a little better
with the maps (+$117..+$408/mo) but not significant (shuffle p 0.13-0.22) and it can't make up for losing the live half.
+1 tick each side: same picture (LIT M1 H2 $5,514 vs flat $8,883 net).

## The eval (combo_account engine, every MFFU rule, 1,000 paths; H2 here = Jul 1-Oct 16, the engine store's end)
| account / sizing | Jan-Jun 2-wk pass / 60-day fail / $/mo | Jul-Oct 2-wk pass / 60-day fail / $/mo | 2021-25 2-wk pass / fail / $/mo |
|---|---|---|---|
| LIT Builder 50K today (two_week room_f 0.4 to s80) | 49.4% / 8.3% / $867 | 43.9% / 12.1% / $736 | 13.8% / 55.6% / -$8 |
| LIT M1 | 52.8% / 10.4% / $863 | **31.1% / 22.1% / $450** | 12.5% / 55.3% / -$18 |
| LIT M2 | 52.7% / 8.7% / $812 | **28.7% / 25.0% / $261** | 13.8% / 44.2% / -$17 |
| ATLAS Builder 25K today | 61.4% / 17.3% / $717 | 33.1% / 23.4% / $262 | 26.0% / 66.4% / -$4 |
| ATLAS M1 | 59.9% / 17.3% / $786 | **27.6% / 27.2% / $219** | 24.9% / 65.2% / -$11 |
| ATLAS M2 | 59.0% / 16.0% / $661 | **24.8% / 29.2% / $153** | 24.7% / 64.0% / $1 |
On LIT's 50K the maps cost $286-475 a month in Jul-Oct and nearly double the fails (12 -> 22-25%).

## Adversarial notes
- Look-ahead: facts use only the last CLOSED 5m bar before entry, the prior VIX close and prior RTH closes; thresholds from H1 only.
- 82 of 1,218 ATLAS trades in the engine store have no match in the anatomy book: they keep x1.0 (dilutes, doesn't flip).
- LIT 2026 trades are often 1 micro (wide stops): x0.5 can't shrink them, so M1's "C" cut is partly a no-op; M2 (skip) has no
  such issue and is worse.
- The "bias machine v1" branch is not in this checkout; the simple overnight-direction bias stood in for it.

## Plain verdict
Size by setup grade: NO for LIT and NO for ATLAS. This is the 6th time (10-30, 11-17, 11-18, 11-22, 11-28, today). The facts
the bots can see at entry don't say in advance which trade will win; "A+" in one half is the worst group in the next. Keep the
flat size (it already follows the stop and the eval room). Stop re-testing entry-fact grades. Revisit only with information
the bots don't have today (real order-flow at the sweep once POSEIDON has 30+ forward trades).
Suggested line for docs/TESTED_AND_REJECTED.md:
- 2026-12-01 Setup grade v2, 4 facts at H1 medians (+ overnight bias, CISD strength) + maps 1.5/1/0.5 and 1.5/1/skip, LIT + ATLAS
  (night lane grade, pre-registered): H1 picks flip, A+ is the worst group in Jul-Nov on both bots (LIT -0.25R, ATLAS -0.12R);
  LIT $1,839 -> $1,159 / $440 a month Jul-Nov, ATLAS $2,168 -> $1,625 / $1,146; Holm 1.0; LIT 50K 2-week pass 43.9 -> 31.1 / 28.7%,
  fail 12 -> 22-25%. 0 of 4. Don't re-test entry-fact grades.
