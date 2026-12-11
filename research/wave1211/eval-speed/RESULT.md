# eval-speed (WAVE 1211): can the evals pass in 7-10 trading days, and which plan makes the most $ per eval fee?
**Verdict: PARTIAL. Today's sizing stays. Most of the speed comes from the combined stack, not from risking more on each trade.**
LIT + ATLAS on one Builder 50K passes within 10 trading days **64% (Jan-Jun) / 32% (Jul-Oct) / 22% (2021-25)** at today's size, $711 / $572 / -$36 a month per slot.
Bigger eval sizes (55-90% of the room, fixed $400-800, sprint, fail-fast rebuy) make 2026 passes faster but fail far more in 2021-25. The best-in-Jan-Jun plan beat today's sizing on every account in 0 of 9 cases.
One plan survives the pre-registered test: **E7 anti-martingale on LIT's 50K** (30% of the room, x2 after a winner, back after a loser). It passes within 10 days 36->49% / 17->28%, +$12 / +$20 a month, but 2021-25 30-day fails rise 2->8%. It is the owner's yes/no, not a change.
Rapid EOD 25K pays the most per $ of fee in 2026 ($2,684 / $1,101 a month for LIT+ATLAS) but can NEVER pass in 7-10 days (30% best-day rule + 4 days: about 2% by day 10, median 30 days). Every plan loses money in 2021-25.

Pre-registered: `DESIGN.md` (commit 38a585d0) BEFORE any result was seen. Code: `evalspeed.py` (27 s on 4 cores). Numbers: `results.json`.
Data: the shared kit's golden 12-07 trades (LIT 631 + ATLAS 1,288 backtest trades, 2021-10-19..2026-10-14, costs in: 1 tick every
fill + $1.90/micro round trip; MNQ $2/pt, 1 NQ = 10 micros). 2,000 block-bootstrap paths per cell, the same paths for every plan.
The engine reproduces the 12-07 / 12-08 baselines (LIT 50K 60-session pass 88.6 / 81.3 / 18.8% vs 95.7 / 88.2 / 23.0% at 120 sessions).

## 1. The strategies (stream at 1 MNQ, before account rules)
| strategy | Jan-Jun 2026: trades/wk / win / PF / net / $/mo / max DD | Jul-Oct 14 2026 | 2021-25 |
|---|---|---|---|
| LIT | 3.12 / 22% / PF 2.72 / $4,754 / $780 / -$781 | 2.56 / 35% / PF 2.49 / $2,838 / $764 / -$537 | 2.36 / 16% / PF 1.01 / $154 / $3 / -$3,229 |
| ATLAS | 4.38 / 38% / PF 2.83 / $8,161 / $1,339 / -$714 | 3.27 / 37% / PF 3.14 / $3,546 / $955 / -$539 | 5.2 / 20% / PF 1.17 / $6,993 / $136 / -$2,843 |
| LIT+ATLAS | 7.5 / 31% / PF 2.79 / $12,914 / $2,119 / -$903 | 5.83 / 36% / PF 2.79 / $6,384 / $1,719 / -$717 | 7.57 / 19% / PF 1.12 / $7,147 / $139 / -$4,902 |
At the bots' base size, LIT+ATLAS = $11,885 / $4,248 / $260 a month.

## 2. The honest 7-10 day odds at TODAY's sizing (E0: 40% of the room, one-winner size-down, stop at the target)
Pass % within 7 / 10 / 30 sessions, fail % within 10, median sessions to pass, and 6-month net $/month per slot (payouts after the split minus every eval fee, rebuy on a fail)
| account | Jan-Jun 2026 | Jul-Oct 2026 | 2021-25 |
|---|---|---|---|
| LIT on 50K | 27/36/75% fail10 0% med 13d $337/mo | 12/17/56% fail10 0% med 21d $241/mo | 2/2/10% fail10 0% med 30d -$23/mo |
| LIT on 25K | 33/43/75% fail10 0% med 11d $170/mo | 19/31/66% fail10 0% med 13d $121/mo | 4/5/15% fail10 0% med 23d -$15/mo |
| ATLAS on 25K | 40/49/77% fail10 0% med 8d $207/mo | 16/25/63% fail10 0% med 16d $110/mo | 16/19/25% fail10 14% med 5d -$24/mo |
| ATLAS on 50K | 32/44/78% fail10 0% med 11d $473/mo | 5/9/49% fail10 0% med 25d $211/mo | 15/18/26% fail10 4% med 7d -$36/mo |
| **LIT+ATLAS on 50K** | **52/64/88%** fail10 0% med **7d** **$711/mo** | **20/32/80%** fail10 0% med 14d **$572/mo** | 18/22/29% fail10 9% med 6d -$36/mo |
| LIT+ATLAS on 25K | 53/63/84% fail10 2% med 5d $334/mo | 38/53/80% fail10 0% med 8d $249/mo | 20/23/27% fail10 23% med 4d -$22/mo |
| LIT on Rapid 25K | 0/0/17% med 39d $1,091/mo | 0/1/22% med 36d $594/mo | 0/0/0% -$23/mo |
| ATLAS on Rapid 25K | 0/1/32% med 32d $1,211/mo | 0/1/17% med 37d $298/mo | 0/0/2% -$49/mo |
| LIT+ATLAS on Rapid 25K | 0/2/38% med 30d $2,684/mo | 1/2/39% med 29d $1,101/mo | 0/0/1% -$61/mo |
$ back per $1 of fees (6 months): LIT+ATLAS 50K $27 / $24 / $0.25; LIT+ATLAS Rapid $142 / $58 / $0.25; LIT 50K $20 / $16 / $0.09.

## 3. The 10 sizing plans vs today (decision rule fixed in DESIGN.md)
The pre-registered candidate is the plan with the best Jan-Jun $/month. It must beat E0 in Jul-Oct (and in 2021-25 for ATLAS / stack) with paired p < 0.05/90, and Jul-Oct 30-day fails no more than 5 points worse.
**0 of 9 candidates pass** (each one was E6 fixed $800/$400, E10 sprint + fail-fast, E9 or E5; all lose 2021-25 or raise fails 10-20 points).
What the bigger plans do (LIT+ATLAS 50K, Jul-Oct): E3 70% of the room passes within 10 days 32 -> 64%, but 30-day fails 3 -> 21% (2021-25 60 -> 73%), +$59/mo.
E6 fixed $800 is about the same: 65%, fails 24%. "Sprint" E8 (70% for 10 sessions, then 40%): 64%, fails 14%. Fail-fast resets (E9/E10) cost the most fees and never pay.
**Speed pick (pre-registered: the fastest plan that passes the rule):** LIT 50K **E7 anti-martingale** (Bonferroni p 0.0002 / <0.0001):
Jan-Jun 36 -> 49%, Jul-Oct 17 -> 28% within 10 days, 30-day fails 0.1 -> 1.3% / 0 -> 0.6%, $337 -> $349 and $241 -> $262 a month.
Not required for LIT but shown: 2021-25 pass 2.5 -> 4.5%, 30-day fails 2 -> 8%, -$23 -> -$25 a month. LIT on Rapid passes the rule with E2/E3, but it passes ~0% within 10 days, so it does not matter.
Every other account: speed pick = E0 (today).

## 4. Order flow HC added to the stack (SENSITIVITY ONLY: synthetic trades from the PC's summary, PF 1.22, 0.36 trades a session)
LIT+ATLAS+HC on 50K at E0: within 10 days 64 / 45 / 24% (vs 64 / 32 / 22%), 30-day fails 11 / 6 / 64% (vs 4.5 / 2.6 / 60%), $713 / $679 / -$31 a month.
More trades buy speed in Jul-Oct, but also fails. The per-trade HC list is on the PC only, so nothing is decided from this.

## In plain words (the owner's ask: pass in 7-10 days, then payouts)
- **7-10 days is a coin flip at best, and only with both bots on ONE account.** LIT alone: about 1 in 3 (Jan-Jun) and 1 in 6 (Jul-Oct). LIT+ATLAS together: 2 in 3 and 1 in 3.
  With 2-4 trades a week per bot, a pass needs 1-2 big winners. The calendar decides when they come, not the size.
- **Risking more does not buy speed for free.** Any plan that roughly doubles the 7-10 day odds also turns 1 in 5 to 1 in 4 evals into a fail in 2026, and 3 in 4 in a 2021-25-like market.
  At a $43-92 eval that is cheap in money ($30-60 a month), but it costs about 2 weeks of time per fail. The $/month gain (+$20-60) is inside the noise of 2026's few hundred trades.
- **The money is in funded payouts, not eval speed.** A 50K funded with LIT+ATLAS pays ~$570-710 a month per slot (2026). Rapid EOD pays ~2x per slot (no $ cap per payout, no 50% best-day rule) but takes ~30 days to pass.
- **2021-25 says the edge may not last:** every account loses ~$15-60 a month (fees > payouts) in a 2021-25-like market.

## Honest limits
- The MC resamples the same ~300 2026 trades: path p-values overstate certainty; the split agreement is the real test.
- Not modelled: Rapid funded news ban, MFFU's 7-day inactivity rule, the one-Builder-funded conflict (ACCOUNT_RULES), intraday open-loss path (stop = worst case), slippage beyond the kit's 1 tick.
- E0's one-winner size-down uses each bot's Jan-Jun median winner (3.6R LIT, ~2R ATLAS) because the cloud has no per-trade target. Live uses each trade's own target.
- The Builder funded model applies the 50% best-day rule per cycle and the owner's payout plan (minimum first, then the max, close after #4).
  That is why the Builder $/month is lower than the 12-07 MC's (which left the rule out).
