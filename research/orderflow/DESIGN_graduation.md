# POSEIDON graduation gate (pre-registered 2026-12-01 ~13:30 ET, day-of-ready, BEFORE any Sim lane trade reached the cloud)

PAPER / SIMULATION ONLY. This note only decides WHEN the owner is ASKED. Nothing here arms, routes, sizes or switches a real
account; the answer is always the owner's own yes, and he types the live phrase himself. Code: `engine/of_grad.py` (the gate,
one implementation, used by the PC's status post and by the cloud), `tools/of_graduate.py` (the cloud tracker + Decide card).
At the time of writing: 0 Sim lane trades visible in the cloud (no `NQ_lane.json.gz` day was ever pulled; the PC's `ofl` status
block is cut from the ext posts), and the full-year out-of-sample check has never run (research/orderflow/oos: 0 new days).

## What graduates
Lane A exactly as the practice lane trades it (`engine/of_lane.py`: the paper bot's FIRST absorbed level fade of the day, E5
entry, stop 1 tick beyond the signal bar, 2R from the fill, flat 15:55, max 1 a day, $200 risk on Sim). No rule, level,
threshold, target or size is tuned by this note.

## The gate (ALL three; judged as written, never loosened after seeing data)
1. **Full-year out-of-sample** (`research/orderflow/oos/result.json`, written by `tools/of_oos_night.py` when the PC's year of
   tick days reaches the cloud):
   - its own verdict rule (fixed 2026-11-28) says `pass`: >= 20 out-of-sample trades, mean R > 0, PF >= 1.3, the 2026 H1 / H2
     halves each mean R >= 0 (where >= 5 trades); AND
   - **the out-of-sample days split in two by date (older half / newer half): each half >= 10 trades and PF >= 1.30**
     (`laneA.new_halves`, added to `research/orderflow/oos/run.py` today; the in-sample 2026-09-28..11-25 days are never in it).
   - Missing file, verdict `weak`, or halves not computed = **pending**. Verdict `fail`, or a half under PF 1.30 with >= 10
     trades = **failed**.
2. **Forward Sim trades** (the practice lane's own closed, filled trades from 2026-11-28; every closed trade counts, $ = the Sim
   account's $ after $1.90 a micro round trip):
   - judged ONCE on the first **30** trades (later trades are reported, never a re-try):
     **PF ($) >= 1.20, net $ > 0, max drawdown <= 6 x the lane's risk a trade ($1,200 at $200), and fills on average <= 2 ticks
     worse than the paper bot's E5 model fill** (checked when >= 10 fills are measured; fewer = not judged).
   - **Stop early** (= failed) at any time after >= 10 trades: net $ <= -6 x risk a trade, or drawdown > 6 x risk a trade.
   - Under 30 trades and not stopped = **watching** (the count and its pace are shown).
3. **The paper ladder is not stopped** (`research/evalplan/ladder.json` "stopped" empty: research/evalplan/PLAN.md section 3).
   A stopped ladder = failed (it stays paper).

## When all three pass: one Decide card, nothing else
`poseidon-graduated`: "POSEIDON graduated: put it on Zlarior 25K #2 at $100 a trade?" = research/evalplan/PLAN.md step 2 as
pre-registered there (the 25K #2 eval, SMALL $100 a trade, quiet days only, max 1 a day / 3 a week; its stop rule: lane A's own
sum on the account <= -$300, or 10 eval trades <= 2 won, or the account's room under $400). Options yes / no / later. A yes lets
the lead build that one account's switch (default OFF); the owner types the live phrase himself. The card is added once (an id
already on the Decide card, any status, is never added again). Failed = no card, the reason is shown, POSEIDON stays on Sim.

## Where it shows
- PC status post: `ck.og` (<= ~160 bytes, rides the checklist block that is never cut) + the OF pillar's words
  ("Sim lane ON: 3/30 trades, PF 1.40, +$120; year check pending").
- Cloud: `research/orderflow/graduation.json` (nightly `tools/learn_night.py` step `ofgrad`, after `oos`), Telegram `/oflane`.
