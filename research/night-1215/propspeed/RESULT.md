# Prop speed: which accounts turn the edge into payouts fastest (helper research 2026-12-15, paper only)

Nothing was bought, armed or changed. Numbers = the repo's fleet engine (real fills, costs in, MFFU rules as in
docs/ACCOUNT_RULES.md, the owner's real prices, live eval sizing two_week 0.4, Builders closed after payout 4).

## The answer in 5 lines
1. **Best account per slot: Rapid EOD 50K ($165) running LIT + ATLAS.** About **$2,714 a month** in a Jul-Oct-like market
   ($4,512 Jan-Jun-like), first payout ~44 sessions (~2 months) after the buy, then daily payouts with no cap.
2. **Every account should run BOTH bots.** LIT-only or ATLAS-only is worse on every account in both 2026 halves
   (Builder 25K: both $509/mo vs LIT $296, ATLAS $154). LIT alone on a Rapid almost never pays (30% best-day rule).
3. **Next buy: 1 Rapid EOD 50K, on Tue Jan 6 (after the holiday stretch), with at most 2 re-buys (max $495 at risk).**
   Then, when a Builder 25K dies or closes after payout 4, replace it with a Rapid 50K instead of a new 25K.
4. **How many at once: MFFU's cap is 5 sim-funded.** Target fleet = Builder 50K + 3 Rapid 50K + 1 Rapid 25K:
   **~$10,300/mo** Jul-Oct-like vs **~$3,600/mo** for today's 5 accounts. Bad (2021-25-like) market: about **-$120 to -$250/mo**
   (only fees are lost; worst 10% about -$2,400 over 6 months with the 2-re-buy caps).
5. **The big unknown: MFFU's risk team.** If MFFU moves a Rapid live once it has paid ~$7,000, Rapid 50K drops to ~$1,035/mo and
   the target fleet to ~$5,100/mo (still the best of the fleets tested), and a live move puts every other sim account to sleep.

## Per account and bot mix (one slot, 6 months, re-buy on any death, net of the owner's fees)
Jul-Oct 2026-like market (the honest base case), 1,000 paths. Full tables for all 5 markets: `tables.md`.

| Account (owner's price) | Bots | 1st eval pass / fail | sessions to pass (median) | sessions to 1st payout (median) | payouts in 6 mo | **net 6 mo** | **$/month** | Jan-Jun-like $/mo | 2021-25-like $/mo |
|---|---|---|---|---|---|---|---|---|---|
| Rapid EOD 50K $165 | LIT + ATLAS | 95% / 5% | 22 | 44 | 13.5 | **$16,284** | **$2,714** | $4,512 | -$60 |
| Builder 50K $91.80 | LIT + ATLAS | 86% / 14% | 6 | 30 | 5.0 | **$7,690** | **$1,282** | $1,138 | -$48 |
| Builder 50K $91.80 | LIT + half ATLAS in eval (today) | 88% / 12% | 9 | 34 | 4.7 | $7,301 | $1,217 | $1,066 | -$30 |
| Rapid EOD 25K $97.20 | LIT + ATLAS | 96% / 4% | 28 | 54 | 8.1 | **$5,839** | **$973** | $1,643 | -$39 |
| Builder 25K $63 | LIT + ATLAS | 87% / 12% | 8 | 34 | 4.0 | **$3,056** | **$509** | $520 | -$39 |
| Rapid EOD 50K | ATLAS only | 90% / 8% | 37 | 66 | 4.2 | $5,130 | $855 | $2,375 | -$62 |
| Builder 50K | LIT only | 86% / 14% | 9 | 46 | 2.8 | $4,344 | $724 | $737 | -$18 |
| Builder 25K | LIT only | 88% / 11% | 10 | 49 | 2.4 | $1,778 | $296 | $335 | -$17 |
| Rapid EOD 25K | ATLAS only | 88% / 4% | 41 | 72 | 1.7 | $1,497 | $250 | $639 | -$40 |
| Rapid EOD 25K | LIT only | 86% / 1% | 59 | 91 | 1.7 | $1,148 | $191 | $221 | -$22 |
| Builder 25K | ATLAS only | 75% / 14% | 17 | 60 | 1.3 | $924 | $154 | $303 | -$35 |

21 sessions = about 1 month. "Pass / fail" = the first eval bought; Rapid evals that neither pass nor fail are still open.
Real start dates agree (every 2026 start Jan 2 - Apr 13, the real 126 sessions after it): Rapid 50K both $4,133/mo,
Builder 50K both $1,031, Rapid 25K both $1,687, Builder 25K both $487. Real 2021-25 starts: every both-bots plan loses money (up to $119 a month).

**Fastest to the first payout:** a Builder with both bots (Builder 50K ~30 sessions, Builder 25K ~34). **Most $ per month:**
the Rapids, because after the first payout they pay daily with no cap, while a Builder stops at 4 payouts.
**Fail odds the owner pays for:** in 2026-like markets a slot re-buys 0.4-2 extra evals in 6 months ($40-$175); in a
2021-25-like market 2-5 extra evals (Rapid 50K uncapped: $760 avg, $1,155 worst 10%; with the 2-re-buy cap at most $495).

## Fleets (all accounts on the SAME market path: copies win and lose together)
| Fleet (5 = MFFU's sim-funded cap) | Jul-Oct-like $/mo | Jan-Jun-like $/mo | 2021-25-like $/mo | worst 10% Jul-Oct (6 mo) | net < $0 (Jul-Oct / 2021-25) | if a Rapid goes live at $7k paid (Jul-Oct $/mo) |
|---|---|---|---|---|---|---|
| F0 today's 5 as they run (50K LIT + half ATLAS, 25K ATLAS, 25K #2 LIT, 2 Rapid 25K both) | $3,613 | $4,990 | -$160 | +$6,347 | 1% / 86% | $3,137 |
| F1 = F0 with both bots on both Builder 25Ks | $4,182 | $5,393 | -$186 | +$8,756 | 1% / 85% | $3,705 |
| F5 50K + 1 Rapid 50K + 1 Builder 25K both + 2 Rapid 25K | $6,386 | $9,385 | -$207 | +$11,397 | 1% / 86% | $4,231 |
| F2 50K + 2 Rapid 50K + 2 Rapid 25K | $8,591 | $13,377 | -$227 (-$121 capped) | +$14,014 | 1% / 89% | $4,757 |
| **F3 50K + 3 Rapid 50K + 1 Rapid 25K (target)** | **$10,332** | **$16,245** | **-$248 (-$116 capped)** | **+$15,848** | 2% / 89% | **$5,057** |
| F4 3 Rapid 50K + 2 Rapid 25K (no Builders) | $10,088 | $16,823 | -$257 | +$11,953 | 5% / 92% | $4,575 |
"capped" = each Rapid 50K slot stops after 2 re-buys. The live-move column caps each Rapid at $7,000 paid but lets the
other accounts keep trading, so it is still optimistic (a real live move puts every MFFU sim account to sleep).

**How many at once:** fill the 5 funded slots; more evals than that only wait for a slot. Order: keep the Builder 50K (re-buy
at $91.80 if it dies), keep the 2 Rapid 25Ks, and turn the two Builder 25K slots into Rapid 50Ks as they free up (death, or
closed after payout 4). Do not close a paying Builder 25K early just to swap: it already has its eval paid for.
**What the owner should be able to afford:** in a bad market the target fleet loses only fees: about $700-$1,500 in 6 months on
average, ~$2,400 in the worst 10% with the 2-re-buy caps. Keep ~$500 cash for fees at any time (3 Rapid 50K tries).

## The open Decide cards (recommendation only; the owner decides)
| Card | Recommendation | Why, in $ |
|---|---|---|
| plan-rapid50k-max2-rebuys | **YES, buy on Jan 6** (not over Christmas) | $2,604-$2,714/mo Jul-Oct-like, $4,372-$4,508 Jan-Jun-like; the 2-re-buy cap cuts the bad-market loss from -$410 to -$121 per 6 months (fees never above $495); 95% pass the 1st eval, median 22-24 sessions. ATLAS alone still makes $855/mo on it, so LIT's current slump does not sink it. The 12-02 fleet plan found Rapids bought before Christmas die ~1 in 3 over the holidays vs ~2% if bought Jan 6: wait for Jan 6. Risk: MFFU's risk team (~$1,000/mo if it moves the account live at $7k). Answers card rapid-eod-50k too. |
| rapid25-second-with-stop | **Mark done/superseded**: the 2nd Rapid 25K was already bought Dec 3 | The buy half is done. For the "$300 under its best" stop: with 5+ accounts, 2-3 normal eval fails trigger it; use the LIT tripwire (next row) instead. |
| alloc-lit-funded25 | **YES** (lean) | From today's funded state ($635): 6 months to you $1,700 -> $2,593 Jul-Oct-like (+$893), $1,967 -> $2,290 Jan-Jun-like (+$323), $186 -> $212 2021-25-like; chance of no payout 27% -> 15%; chance of losing the account the same (19.2% -> 18.9%; 29.7% -> 27.4%). Only worry: LIT's 10-trade alarm is red now (slump since Oct 17). |
| alloc-atlas-from-930 | **NO** | Builder 50K: ATLAS from 9:30 $882/mo vs today's half-size ATLAS $1,217 (Jul-Oct-like, -$335/mo), Jan-Jun-like +$40, real 2026 starts -$191/mo; 1st eval fails more in Jul-Oct (15% vs 12%). Same on the Builder 25K (-$116/mo). |
| stop-buying-tripwire | **YES** | It is a buy gate only (costs ~1% in a good market, cuts the bad-market loss ~70%, per the 11-26 test). Today it would say OK: LIT's last 40 trades are about +25R (seed +30.4R to Oct 14; the 10 slump trades since Oct 17 are about -4.6R; the cloud cannot see the PC's twin trades, so the PC's buy_gate is the source). With 3 Rapid 50Ks this gate matters more: it is what stops the -$116 to -$248/mo bad-market bleed. |

## Other findings (no card yet)
- Today the 25K #2 eval runs LIT only; the same account with both bots makes $509 vs $296 a month (Jul-Oct-like) and $520 vs $335
  (Jan-Jun-like), first payout 34 vs 49 sessions. Owner's call (live change), like the alloc-lit-funded25 card.
- Builder 50K: full ATLAS in the eval ($1,282) vs today's half ATLAS ($1,217): +$65/mo, but more first-eval fails in Jan-Jun
  (24% vs 12%). Keep today's half size.

## Honest limits
- Trades end 2026-10-16. LIT's slump since Oct 17 (-$1,382 in 10 trades) is not in the sample; ATLAS since then (+25.9R in 22
  trades) looks like 2026. Jul-Oct-like paths are resampled from only ~76 sessions.
- 2021-25 is LIT's bad market: every account loses there (pass 7-36%). All $ above assume 2026-like markets come back/continue.
- MFFU's risk team can move a Rapid live at any time (only the $10,000-in-one-day rule is automatic); the $7,000 column is a guess.
- No seasonal overlay here (the 12-02 fleet plan has one: Christmas is weak, which is why the buy date is Jan 6).
- Engine shortcuts as stated in research/kit/mc.py and research/plans/rank.py (stop = worst case of a trade, etc.).

## Files
`propspeed.py` (slots, 1,000 bootstrap paths per market + every real start date) -> `results.json`, `cum_paths.npz` (not committed, rebuilt in ~25 s);
`--maxev 3` -> `results_maxev3.json`; `--rteam 7000` -> `results_rteam7k.json`; `funded_now.py` -> `results_funded_now.json`;
`fleets.py [tag]` -> `fleets*.json`; `tables.py` -> `tables.md`. Run: `python -X utf8 research/night-1215/propspeed/propspeed.py`
(needs numba; ~25 s on 4 cores). Not added to research/registry (account mechanics, not a strategy change); the lead may add a row.
