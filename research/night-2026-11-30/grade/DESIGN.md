# Lane "grade": a 4-fact A+/B/C score + 2 size maps on LIT and ATLAS. Pre-registered 2026-12-01 BEFORE any score was computed.

Owner: "the bot should risk a good amount based on each trade, think of A+ setups, B setups."

## Honest prior: this is close to a repeat
docs/TESTED_AND_REJECTED.md already rejects the same idea 5 times: setup grade "calm person" (2026-11-18), A+ quality score +
13 tilts (lit-edge 2026-10-30), edge-d meta size (2026-11-22), regime sizing (2026-11-17) and, 3 days ago, **Setup GRADES A+/A/B/C
+ conviction sizing (2026-11-28, research/grades-2026-11-28: 16 facts, 0 of 18 pass, LIT grade flips in Jul-Oct)**; bias as a
filter / size (2026-11-28 biasfilter, 0 of 24). So this run is limited to what those did NOT test, and is expected to say NO:
1. A hand-countable score: at most 4 facts, each a yes/no at its Jan-Jun median (no averaged 16-fact percentile, no model).
2. Two facts the 11-28 grade did not have: the overnight-direction bias at entry (biasfilter "B": NQ last closed 5m bar before
   entry vs the 18:00 ET open, with / against the trade; the "bias machine v1" branch is not in this checkout, so this simple
   bias stands in for it) and, for ATLAS, nothing new besides that (LIT's CISD strength = the book's displacement `disp`).
3. New out-of-sample trades the 11-28 study never saw: LIT 2026-10-26..11-16 (7 trades, research/strats_refresh/lit.json) and
   ATLAS 2026-10-20..11-20 (20 trades, research/strats_refresh/atlas.json). Small: reported, not decisive.
4. The 2-week MFFU eval pass at the owner's approved sizing on each bot's own account (LIT alone on the Builder 50K = frow("Z"),
   two_week room_f 0.4 kept to session 80; ATLAS alone on the Builder 25K, engine/account_b sizing).

## Trades (fixed sources, costs in as stored)
- LIT: research/lab/backtest_live.json (631, 2021-11 .. 2026-10-14, live loop = backtest) + research/strats_refresh/lit.json (7, to 11-16).
  $ = stored pnl (engine LIT size, qty_total micros). R = stored r.
- ATLAS: research/anatomy/trades_atlas.json (1,288, to 2026-10-13, $250 a trade) + research/strats_refresh/atlas.json (20, to 11-20, $250).
- Periods: H1 = 2026-01-01..06-30 (PICK), H2 = 2026-07-01..11-27 (CHECK; Jul-Nov), NEW = 2026-10-17..11-27 (subset of H2, info),
  REF = 2021-11..2025-12 (CHECK). History: NQ 5m from 2021-10-18; LIT 2021-25 on 5m fills, 2026 on 1m fills.

## Candidate facts (only bars strictly before the entry bar; NQ 5m futures, VIX prior daily close)
Both bots: tod (entry minute of day ET), vix (prior close), trend_d (prior session close vs mean of the 20 prior closes, +1 with
the trade / -1 against), atr_reg (5m ATR14 at the last closed bar / mean 5m true range of the prior 20 x 276 bars), bias_on
(overnight direction since 18:00 ET at the last closed bar, +1 with / -1 against / 0).
LIT only: depth (sweep depth in ATR), idm (inducement count), disp (displacement / CISD candle in ATR) - all from the engine log.
ATLAS only: stop_atr (stop pts / 5m ATR14).
LIT candidates = 8, ATLAS candidates = 6.

## The score (fitted on H1 ONLY, then frozen)
For each candidate: yes/no = above its H1 median (binary facts: +1 vs not). Good side = the side with the higher H1 mean R.
Rank candidates by |Welch t| of the H1 mean-R difference between sides; keep the top 4. Score = number of good sides (0-4).
Grades: A+ = score >= 3, B = 2, C <= 1.

## Size maps (2) per bot -> 4 variants; Holm over 4
- M1: A+ x1.5 / B x1.0 / C x0.5
- M2: A+ x1.5 / B x1.0 / C skipped
- LIT micros: q' = max(1, floor(q x m + 0.5)) for m > 0, 0 when skipped (a 1-micro trade can't be halved: stays 1). $ = pnl/q x q'.
- ATLAS: $ x m (the $250 reference book is fractional anyway).
- Equal-risk flat control per map and period: every trade at that map's mean multiplier over the period (no grade).
- Cost sensitivity: +1 tick each side = -$1.00 per micro per trade (LIT q'; ATLAS micros = 250 / (risk pts x $2)).

## Measures (per bot x map x period)
trades/week, PF, net $, $/month (net / calendar months in the period), max DD $ (daily equity), Spearman(score, R), mean R by
grade. p (H2 and REF) = share of 2,000 within-period shuffles of the grade labels whose (map net - flat control net) >= the
real one. Holm over the 4 H2 p-values.
Account (combo_account engine, 1,000 day-bootstrap paths, same seeds, H1 / H2 = Jul 1-Oct 16 (the engine's store end) / REF):
LIT on Builder 50K (frow "Z") and ATLAS on Builder 25K (R("b25","A")): eval 2-week pass % (pass within 10 sessions), 60-session
pass / fail %, median sessions to pass, slot $/month net of fees. Grade multipliers applied to the engine size
(q' = floor(q x m), min 1, 0 when skipped; capped at the plan's max).

## PASS (per variant)
raw net > today's flat size AND > its equal-risk flat control in H1 AND H2; REF net not below today by more than max(5% |today|,
$500); Holm p < 0.05; trades/week 2-4 (skip-C may lower it); account: $/month up in H1 and H2, 60-session fail not +3 points,
2-week pass not lower in H2. Anything else = NO. Expected: NO.
