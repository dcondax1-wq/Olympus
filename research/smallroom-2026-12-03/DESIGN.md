# Small-room Builder 25K eval: what should the bot do? (pre-registered 2026-12-03, BEFORE any result)

RESEARCH ONLY. No live file, no engine file, no live_model*.json, no sizing change. The owner decides.

## Question
The Builder 25K #2 eval (Zlarior LIT + ATLAS combo, engine/combo25) reports $375 of drawdown room and $618 to pass.
What should the bot do on a Builder eval while the room is small?

## Start state
Balance +$882 (the PC feed: 25,882), to pass $618, room $375 -> floor +$507, held there until the account passes
(the floor only moves up with a new peak; a new peak above +$1,507 is already a pass). Session 20 (two_week sizing).
Sensitivity row: room $250 (same to-go).
Note: by MFFU's rule (EOD trailing $1,000, locks at start + $100) a +$882 balance should have >= $782 of room; the $375
figure is taken as given (the owner's / bot's number). A second sensitivity row uses room $782.

## Small-room regime
room < $500 (= 0.5 x the 25K's normal $1,000 room; normal LIT risk = 0.4 x room). Outside it every variant = today.

## Variants (5, fixed)
- V0 TODAY: tools/money/combo_account Eval, b25, Z+A, first-in, ATLAS x0.5 in the eval (the parity-proven combo25 rules), own sizing.
- V1 SKIP: no entry while room < $500 (room only grows by trading: expected to freeze the eval; reported, not tested).
- V2 ONE-MICRO: every entry (LIT and ATLAS) 1 micro while room < $500.
- V3 LIT-ONLY: no ATLAS entry while room < $500; LIT sized as today.
- V4 ATLAS-SB-HALF: ATLAS half size (floor 1) outside Silver Bullet hours (03-04, 10-11, 14-15 ET) while room < $500.

## Data, costs, paths
combo_account_trades.json (futures only: CME NQ1! / NinjaTrader bars; $1.90 a micro + 1 tick, the repo's fills).
Spans judged separately: H1 = 2026 Jan-Jun, H2 = 2026 Jul-Oct 16, REF = 2021-11..2025. 2,000 paths x 60 sessions,
whole days drawn with replacement (seed 7), the SAME paths for every variant.

## Metrics
P(pass) and P(fail) within 60 sessions (+ within 10), median sessions to pass, $ EV of the eval =
P(pass) x V_funded - P(fail) x $63 (re-buy), V_funded = the mean owner $ of a funded Builder 25K (combo Z+A, funded rules,
126 sessions, tools/money/combo_account Funded) on the same span. Stuck (room under every bot's stop line) = counted apart.

## Test + verdict
Each of V2-V4 vs V0, per span: paired exact sign test (McNemar) on pass/no-pass per path; 3 variants x 3 spans = 9 p-values,
Holm at 0.05. A variant is a YES card only if P(pass) is higher AND P(fail) not higher by > 2 points in ALL 3 spans, with
the H1/H2/REF pass gains Holm-significant in at least H1 and H2. Otherwise NO (keep today's sizing).
