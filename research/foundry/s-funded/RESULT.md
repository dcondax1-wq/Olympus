# s-funded RESULT (night 12-23): verdict NO (near miss). P5 (stop + cap exit + half size) cuts blow-ups and gets the first payout sooner, but in 2026 it does not add money

PREREG 5596e3ff (committed before any run). Research only: no engine/, live_model, server.py change; no orders.
Simulator = s-prop's mffu_sim (night-1223-s-prop @ 325ea32c, copied unchanged into `sprop/`), same 4,000-path block bootstrap
(mean block 5 days, seed 7), $250 a trade on 25K, $500 on 50K, costs in. Re-run: `python -X utf8 research/foundry/s-funded/funded.py` (~15 s).
Reproduction check: s-prop's own sim on the same data gives exactly its published numbers (F25 26% / 80%, B25 10% / 64%,
B50 12% / 62%, R25 3% / 49%).

## Two corrections to s-prop (found before the run, written in the PREREG)
1. **ATLAS's open losses were never counted.** trades_atlas.json stores mae_r as a positive size; s-prop's min(mae_r, 0) made it 0,
   so a trade could never hit the floor while open. Fixed here (P0 below = plain ATLAS with the fix: a few points more blow-ups).
2. **ATLAS funded is at $429 profit, not $1,946.** PC status 12-22 22:06 ET: $429.18, floor -$117 ($546 room), best day in the
   cycle $676 ("best day 158% of the cycle: $923 more profit on other days"). s-prop's December numbers used a misread.

## Policies (the cap X comes from the rule, nothing fitted)
X = the biggest day that does not make the 50% rule harder: max(cycle profit so far, best day so far, half of what the cycle needs).
P1 stop for the day at +X. P2 profit order at X (exit there), then stop. P3 half size when the best day is within 80% of the cap.
P4 trade everything, ask for every payout MFFU allows. P5 = P1 + P2 + P3.

## The table (all years / 2026 only)
"owner $/mo" = mean owner $ after the 80% split over 6 funded months per account (blown = $0). Days = trading days to the first payout.
"Jan" = first payout inside the 18 January sessions if the account starts Jan 5.

| account | policy | first payout odds | median days | blown before a payout | owner $/mo | Jan first payout |
|---|---|---|---|---|---|---|
| Funded 25K from $0 | P0 plain ATLAS | 24% / 77% | 23 / 21 | 75% / 23% | $55 / $351 | 9% / 33% |
|  | P1 stop at +X | 24% / 77% | 23 / 21 | 76% / 23% | $33 / $127 | 10% / 33% |
|  | P2 exit at the cap | 33% / 75% | 12 / 14 | 67% / 25% | $73 / $289 | 25% / 52% |
|  | P3 half size near the limit | 28% / 84% | 35 / 25 | 68% / 16% | $55 / $360 | 7% / 28% |
|  | P4 every payout | 24% / 77% | 23 / 21 | 75% / 23% | $55 / $351 | 9% / 33% |
|  | **P5 all three** | **38% / 84%** | 18 / 17 | **62% / 16%** | **$90 / $345** | **20% / 46%** |
| Builder 25K eval -> funded | P0 | 10% / 61% | 33 / 33 | 90% / 39% | $21 / $277 | 2% / 7% |
|  | P2 | 12% / 58% | 21 / 27 | 88% / 42% | $26 / $223 | 5% / 14% |
|  | P3 | 11% / 64% | 43 / 37 | 87% / 36% | $21 / $275 | 1% / 6% |
|  | P5 | 15% / 65% | 28 / 29 | 85% / 34% | $35 / $269 | 4% / 12% |
| Builder 50K eval -> funded | P0 | 9% / 57% | 32 / 29 | 90% / 43% | $45 / $543 | 2% / 10% |
|  | P5 | 15% / 63% | 26 / 26 | 85% / 37% | $63 / $505 | 4% / 16% |
| Rapid EOD 25K eval -> funded | P0 | 2% / 46% | 52 / 54 | 83% / 36% | $12 / $850 | 0% / 0% |
|  | P5 | 9% / 64% | 46 / 43 | 78% / 31% | $46 / $1,176 | 0% / 2% |

P1 alone loses money: stopping after a good trade throws away the big days. P4 changes nothing: by the time ATLAS clears the 50%
rule, its balance is already far above $2,100, so every request is the $1,000 max anyway.

## Verdict (PREREG rule: +5 points first-payout odds, owner $/mo not lower, blow-ups not +2, on F25 AND B25, both pools)
- P5 passes on all three Builder accounts over all years (+14 / +6 / +5 points, +$35 / +$14 / +$18 a month, 5-14 points fewer
  blow-ups) but **fails the 2026 pool on money**: -$6 (F25), -$8 (B25), -$38 (B50) a month, and B25 2026 odds +4.1 (needs +5).
- P2 and P3 each pass one cell only. P1 and P4: no.
- **Label: NO (near miss, P5).** By the rule no card is earned. What P5 buys: safety (fewer dead accounts) and a sooner first
  payout. What it costs: a little of the big-day upside in a good market.

## ATLAS funded right now ($429 profit, best day $676, $546 above the floor)
- **What must happen for a payout request, in plain words:** ATLAS needs **+$923 more** (balance $1,352). That clears both MFFU
  checks at once: $1,350 for the first payout, and twice the $676 best day. Any new day bigger than $676 moves the bar to twice
  that day. Then the first request is about **$250 ($200 to you)**. The $1,000 max comes next, at $2,100 in a new cycle with no
  day above $500. A loss of about $546 closes the account: that's about two full ATLAS losers at $250 (the live bot sizes down
  near the floor, which this sim does not).
- Trading is OFF until Tue Jan 5, so nothing can happen before then (the keep-alive only keeps it open).
- **January (18 sessions from Jan 5), from today's numbers:**

| policy | first request in Jan | max request too | blown in Jan | mean $ to you in Jan |
|---|---|---|---|---|
| P0 plain ATLAS | 14% / 43% | 0% / 4% | 69% / 32% | $102 / $330 |
| P2 exit at the cap | 33% / 60% | 7% / 20% | 68% / 32% | $223 / $469 |
| P3 half size | 17% / 47% | 1% / 4% | 42% / 11% | $104 / $321 |
| P5 all three | 29% / 58% | 4% / 15% | 42% / 12% | $176 / $415 |

  The 69% / 32% January blow-up for plain ATLAS is at a fixed $250 a trade with $546 of room. The live bot's room-based sizing
  works like P3's half size near the floor, so the live number is nearer the P3 / P5 rows.

## Not modelled / limits
- Fixed $250 / $500 risk (s-prop PREREG), not the live room-based sizing.
- P2's cap fill uses each trade's recorded best open profit (MFE). The 33 refresh trades (10-14 .. 12-21) have no MFE, so only
  their final P&L is capped (conservative). 1 tick a micro slippage on the cap exit.
- The sim's first request is what MFFU allows that day, min($1,000, profit - $1,100). The owner's plan says $250 at $1,350.
  Because the best-day rule makes ATLAS's balance overshoot, a fresh funded account's first request is often already the $1,000 max.
  From today's state, the request at about $1,352 is about $250.
- Overlapping trades are applied in entry order. The news ban and the 7-day rule are not modelled (keep-alive covers the 7-day rule).
