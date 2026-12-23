# s-gate-rescore: pre-registration (night 12-23, written BEFORE the ES / neighbour numbers of any playbook cell were seen)

Research only. Gate = CG-1 exactly as research/foundry/s-gatecheck/GATE_PREREG.md (commit 0a82588d); code imported from
night-1223-s-gatecheck `rescore.py` (`cg1`), never re-implemented.

## Foundry lanes (s-raschke, s-overnight, s-events, s-leadlag, s-regime, + any of s-london / s-combo / s-ibext / s-tod with results)
Scored straight from each lane's pushed results.json (main pre-registered variant; s-regime: RG-MAIN and its 6 fails as listed).
No re-runs. Already seen before this file: no foundry-lane strategy passes; RG-MAIN fails placebo only.

## d-playbook's 8 good-in-both cells as fixed strategies (playbook_cells.py)
Trades = d-playbook's stored trades, $250 risk (qty250). Measured by this lane: foundry periods, the two 200-shuffle placebos
on the cell's own signals (harness.placebo, eod 15:55 as the lane), daily Sharpe, month share, eval odds, correlation.
Already seen before this file: periods / placebo / Sharpe for all 8. Two cells hold all three: IB_EXT tod 1200-1400 and
OPEN_DRIVE_A vixchg flat. Only those two get ES + neighbours (the others already fail CG-1).
- **ES:** d-playbook never ran ES and stored no ES trades, so its own `signals()` code runs unchanged on ES 5m bars
  (2025-04-14 ->), simulated on ES (MES $5/pt, its commission), $250 risk, same cell filter. CG-1 rule: ES net > 0 over all of it.
- **Neighbours (d-playbook pre-registered none; fixed here before looking, both must be net > 0 over 2021-25):**
  - tod 1200-1400 -> entry time 11:30-13:30 and 12:30-14:30 ET.
  - vixchg flat (prior-day VIX change within +-5%) -> within +-4% and within +-6%.
- Selection note (reported, not a rule): the 8 cells were picked from 224 by d-playbook; CG-1 lets ~0.7% of no-edge strategies
  through, so ~1.6 lucky passes are expected from 224 cells. A playbook pass is therefore weaker than a foundry pass.
