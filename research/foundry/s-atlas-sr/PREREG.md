# s-atlas-sr (wave 5, 12-23): ATLAS's S/R member ALONE on the ATLAS funded 25K vs full ATLAS on the same account. PRE-REGISTERED.

Research only. engine/, server.py, live_model*.json, second_model.json, config/ read only. Nothing armed, no orders.

## Selection bias, stated plainly
This idea was found AFTER looking: s-atlas-native (12-23, cf7c27d0) printed S/R alone at 91% funded-25K first payout / 8% blown
on 2026 days. S/R was picked out of 3 members x 3 arms (9 rows) because it looked best on the funded account. So: the
2026 funded numbers are partly selection; the honest checks are 2021-25 and fresh (Oct 17-Dec 22), and any pass is a forward-
paper candidate, never a live change. The variant count for DSR is set to 9 (the rows it was picked from), and CG-1 uses n=1 as
the gate defines it (both shown).

## Streams (no new rules, nothing tuned)
- SR = ATLAS's S/R member exactly as live (template management), entries = live member route `s-live-cg1/runs/atlas_NQ_1.0.json`,
  re-simulated by `s-atlas-native/native.py` (reproduces the route to the cent).
- ATLAS = the full book (EMA + MACD + S/R, template, one position) from the same simulator.
- Both at ATLAS's funded size: $250 risk a trade, micros = floor(250 / (stop x $2)), max 20, costs in.

## Tests
1. CG-1 for SR (cg1() imported from research/foundry/s-gatecheck/rescore.py; placebo 200 side + 200 time; ES = MES port;
   neighbours = stop x0.8 / x1.25 route files; best month <= 40%).
2. CLAUDE.md live proof rule vs full ATLAS: SR net $ > ATLAS net $ in 2026 H1 AND Jul 1-Oct 16 AND 2021-25 (fresh shown).
   Second, account-level reading (pre-registered, also required for a "yes" card): on the Builder 25K FUNDED account (the one
   ATLAS runs), SR first-payout odds AND owner $/month both better than ATLAS on the all-days pool AND on the 2026-days pool AND
   on each single-period pool (2021-25 days, 2026 H1 days, Jul 1-Dec 22 days).
3. MFFU (s-prop/mffu_sim.py via s-prop run.sim_cell, 4,000 paths, seed 7, block bootstrap of days, 126 funded days = 6 months):
   funded 25K first payout %, days to it, blown before payout, blown within 6 months (= blow-ups per account per 6 months),
   payouts per 6 months, owner $/month; pools all days / 2026 days / 2021-25 / 2026 H1 / Jul-Dec. Evals (B50 / B25 / Rapid 25K)
   shown for reference.
4. Consistency: the ATLAS account is a Builder 25K funded = best day <= 50% of the cycle's profit at each payout request (the sim
   enforces it; a 30% best-day rule belongs to the Rapid EOD EVAL, docs/ACCOUNT_RULES.md). Report both: share of payout cycles
   delayed by the 50% rule (sim counter if exposed, else from the day path: at the first time profit >= $1,350, best day /
   profit), and the same ratio against 30% (what a Rapid eval / a 30% rule would do), plus the Rapid 25K eval pass with its
   30% rule (in the sim).
Verdict = CG-1 + live rule (1) + account rule (2). Anything passing all = a yes/no card proposal in RESULT.md, never a live change.
