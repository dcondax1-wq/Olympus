# s-jan RESULT (2026-12-24): NO CARD. No add-on next to ATLAS raises the January first-payout odds by 5 points. Keep ATLAS alone.

PREREG `13759a93` (committed alone, before any run). Research only: no engine/, server.py, live_model*.json or config change; no orders.
Engine = s-size `run.py` imported as a module (same Funded / Eval classes, same January paths: seed 24, 5-day blocks,
2,000 paths x 18 sessions from Tue Jan 5). Funded = A20 (20% of the room a trade, live). Evals = live eval sizing, **ATLAS only
(LIT paused)**. Add-on trades are converted to per-micro P&L and sized by the same ATLAS rule. Limits: 1 position at a time and max
2 trades a day per strategy, flat by 15:55. Re-run: `python -X utf8 research/foundry/s-jan/run.py` (~10 s). Numbers: `results.json`.

**Checks.** The unchanged s-size `run_jan` gives its committed numbers exactly (A20 ATLAS funded 30.4% / 0% / $76 and 7.4% / 0.1% / $16).
My day engine handles overlapping trades properly: P&L counts at the exit, and a second open trade is sized on the room left after
the first trade's full stop. With the overlap switched off it gives s-size's numbers exactly (`event_code_equals_s_size_when_no_overlap`).
With the overlap on, ATLAS alone moves to 30.1% / 0% / $75 and 7.8% / 0.1% / $17, because ATLAS overlaps itself on 11 days (2026)
and 103 days (2021-25). Every candidate below is compared with that same engine on the same paths.

## ATLAS funded 25K ($429 now, first payout at $1,350) and Builder 50K eval (+$1,238), January (18 sessions)
| candidate | funded 2026: 1st payout / blown / owner $ | funded 2021-25: 1st payout / blown / owner $ | change in 1st payout odds (2026 / 21-25) at 4 ticks slip | B50 eval pass (blown) 2026 / 2021-25 |
|---|---|---|---|---|
| **ATLAS alone** | **30.1% / 0.0% / $75** | **7.8% / 0.1% / $17** | (28.6% / 6.6%) | 47.9% (0%) / 19.2% (0%) |
| + BOOK-B | 32.5% / 0.0% / $86 | 10.7% / 0.1% / $24 | +2.5 / +2.8 | 52.0% (0%) / 21.9% (0%) |
| + A- (O5 + S4-5m + ACDC) | 33.4% / 0.0% / $94 | 11.2% / 0.1% (+1 path) / $23 | +3.2 / +3.1 | 50.7% (0%) / 23.8% (0%) |
| + R2-A + R5-B | 31.1% / 0.0% / $82 | 7.8% / 0.1% / $16 | +1.1 / -0.1 | 50.3% (0%) / 20.9% (0%) |
| + Opening drive | 31.5% / 0.0% / $86 | 9.2% / 0.1% (+1 path) / $20 | +1.6 / +1.3 | 51.8% (0%) / 20.9% (0%) |
| + Crabel ORB (native) | 31.9% / 0.0% / $95 | 8.1% / 0.1% / $19 | +1.2 / 0.0 | 57.9% (0%) / 21.6% (0%) |
| sens: + R2-A only / + R5-B only | 31.1% / 30.0%, 0% | 7.4% / 8.1%, 0.1% | | 49.8% / 48.5% (2026) |

Other evals, ATLAS alone vs the best add-on (A-) (pass / blown, 2026 and then 2021-25): Builder 25K #2 6.7% / 0%, 3.1% / 1.2% vs 6.7% / 0%,
3.9% / 1.3%. Rapid 25K 7.1% / 0%, 0.8% / 11.1% vs 9.6% / 0.3%, 2.0% / 14.1%. Rapid 25K #2 4.8% / 0.1%, 0.5% / 10.4% vs 6.5% / 0.4%,
1.0% / 15.3%. Every add-on raises the Rapid blow-ups in 2021-25 (BOOK-B: 11% -> 17%).

## Verdict (PREREG rule: +5 points in both pools, blow-ups not higher, owner $ higher)
- **No card.** The best add-ons are A- (+3.3 / +3.4 points, but 1 more blown path in 2021-25) and BOOK-B (+2.4 / +2.8 points, no extra
  blow-ups, +$11 / +$6 owner $). Both miss the 5-point bar in both pools, and at 4 ticks slippage too.
- Why it is small: at 20% of the room ($109 risk today) most add-on trades do not fit even 1 micro. Their stops are $240-$500 a
  micro in 2026 (2021-25: $130-$300), against ATLAS's ~$93 ($57), so the funded account takes only 0.2-2.5 add-on trades in
  18 sessions out of the 3-17 that the lists offer.
  The rule that keeps the account safe is also the rule that keeps the add-ons out.
- What carries January: ATLAS alone, about 30% (2026-like market) to 8% (2021-25-like market) for a first payout ($250 to the
  owner = $200 after the 80% split), with ~0% blow-up. Builder 50K eval with ATLAS only: 48% / 19% (LIT on: s-size 72% / 26%).

## Honest limits
- **In-sample picks.** Every candidate was chosen on this same 2021-26 data (s-freq's leans came from d-playbook with 0 of 224 cells
  significant; A- is a post-run neighbour; the opening drive's 2026 rests on 1 trade; Crabel ORB fails Jul-Oct). Any gain shown here
  is an upper bound.
- **2026 is thin for the add-ons.** BOOK-B made +$212 in H1 (PF 1.02); O5 lost money in 2026 at $250 risk; most of BOOK-B's 2026 money
  is FRESH Oct 17-Dec 17. The 2026 pool is one year resampled in 5-day blocks, so it is not 18 new sessions.
- **Slippage.** ATLAS's real fills slip ~4 ticks a signal (s-fills). The 4-tick column charges $2 a micro on every ATLAS and add-on
  trade: ATLAS alone falls to 28.6% / 6.6%, and the add-on gains stay at +3 points or less. The add-ons have no live fills
  measured. Their stop-entry ORB and IB breaks may slip more than ATLAS.
- Not modelled, as in s-size: news bans, ATLAS's streak_shrink and its never-opposite-LIT rule, the 7-day keep-alive, the Jan 5 start
  gap. Lists without MAE (s-freq, s-combo) use s-size's default open loss (half the stop). A- has no trades after Dec 17.
  ATLAS's Oct 14-25 data gap stays out, while the add-ons trade those days, which slightly favours the add-ons.
- Not tested (outside the PREREG): a fixed 1-micro add-on that ignores the room rule. It would take more add-on trades and also
  more risk near the floor. That is a separate safety question, not a free gain.
