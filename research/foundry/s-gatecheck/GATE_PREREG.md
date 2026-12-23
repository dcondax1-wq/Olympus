# s-gatecheck: the calibrated gate, PRE-REGISTERED (night 12-23, written before any re-score of the real 128 strategies)

Research only. A proposal for the owner (yes/no card), never a live change. Live money still needs CLAUDE.md's proof rules.

## Why
128 strategies / 1405 variants, 0 survivors. Measured on 18,036 simulated strategies on real NQ / ES 5m bars with the
foundry's own simulator and costs (gatecheck.py, power.json): the current gauntlet passes **0% of strategies with a real,
planted edge, even true PF 1.50 at 10 trades a week.** Two rules can never pass:
- **Placebo + Holm:** 200 shuffles make the smallest possible p = 1/201 = 0.005. Holm over the wave's 125 strategies
  multiplies it by 125 -> 0.62 at best. The rule needs < 0.05. Impossible for any strategy, any edge.
- **Deflated Sharpe with n = 1405:** needs an annual Sharpe of ~2.2+; a true PF 1.20 at 3 a week has ~0.9.
Without those two, the 2-month FRESH window (9 trades at 1 a week) still has to show PF >= 1.15 by itself, and "ES 2021-25"
is really 8.5 months (ES 5m starts 2025-04-14).

## How it was chosen (calibration on SIMULATED strategies only)
A fixed family of 720 gates (search.py: period rule x placebo rule x Sharpe rule x ES rule x neighbours x month rule) was
scored on the simulations. Criterion, fixed before looking: worst false-pass over the six no-edge cells (random entry and
true PF 1.00, at 1 / 3 / 10 a week) <= 0.78% per strategy (= at most ~1 expected false survivor in a 128-strategy wave;
stricter than the 5% asked), then the best mean power on true PF 1.20 and 1.30 at 1 and 3 a week. Winner below.

## THE CALIBRATED GATE (CG-1): a strategy passes only if ALL six hold
Scored from the numbers each lane already wrote (research/foundry/<lane>/results.json), main pre-registered variant only;
neighbours are sensitivity, never candidates. No re-runs, no new tuning, nothing changed in any lane.
1. **Periods:** net > 0 (with trades) in 2021-10..2025-12, in 2026 H1 and in 2026 Jul 1-Oct 16; AND net > 0 over all of
   2026 (H1 + Jul-Oct + FRESH Oct 17-Dec 17 added up). The FRESH window is shown, not judged alone.
2. **Placebo:** raw random-side p <= 0.05 AND raw random-time p <= 0.05 (the lane's 200-shuffle p, no Holm: the joint gate
   is what keeps the wave's false passes near 1). Missing = fail.
3. **Sharpe:** the daily Sharpe is real: deflated Sharpe with n = 1 >= 0.95 (exact from dsr_detail; else the lane's dsr
   inverted at its own variant count, flagged "approx"). Missing = fail.
4. **ES:** net > 0 over all the ES data the lane ran (2025-04-14 -> 2026-12, `es.net_all`, else the sum of its ES periods).
   Missing = fail.
5. **Neighbours:** both neighbours net > 0 over 2021-25.
6. **Month:** best month <= 40% of total profit (missing / total <= 0 = fail).

Measured (power.json "calibrated", 1,002 simulated strategies per cell):

| true edge | 1 trade/wk | 3 trades/wk | 10 trades/wk |
|---|---|---|---|
| random entry (true PF ~0.96) | 0.1% | 0.4% | 0.0% |
| true PF 1.00 (zero edge after costs) | 0.7% | 0.4% | 0.3% |
| true PF 1.10 | 3.7% | 8.3% | 20.1% |
| true PF 1.20 | 11.0% | 27.7% | 61.7% |
| true PF 1.30 | 21.3% | 50.7% | 87.1% |
| true PF 1.50 | 41.8% | 82.3% | 98.4% |

Current gauntlet on the same strategies: 0.0% in every cell.

## What a pass means (and does not)
- A CG-1 pass = "this beat luck on our data at a level where about 1 in a 128-strategy wave could still be luck." It goes to
  the owner as a yes/no card for FORWARD PAPER tracking first; live money still needs CLAUDE.md's proof rules.
- The gate controls luck, not hidden tuning: it trusts that the lane's PREREG really was written before the run.
- Most real edges at 1-3 trades a week still FAIL it (power 11-51% for PF 1.2-1.3): 5 years of 5m data cannot prove a small
  edge that trades rarely. A fail is "not proven", not "no edge".

## Re-score report (rescore.py -> RESCORE.md / rescore.json), written AFTER this file is committed
For each of the 128: CG-1 pass / fail rule by rule; for passes: trades/week, PF and net per period, $/month and max DD as
the lane reported them (per 1 micro; $250-risk figures where the lane gave them), MFFU 50K / 25K pass odds + days from the
lane's eval block, correlation with LIT / ATLAS.
