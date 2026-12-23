# s-prop RESULT (night 12-23): judged by PAYOUTS. Nothing pays on 5 years of data; ATLAS and LIT pay only if 2026 is the market we get. No December payout is realistic.

PREREG e349c6b6 (committed before any run). 42 variants (14 strategies x MAIN / RECENT pool / MAE -1 sensitivity). 4,000 block-
bootstrap paths each (mean block 5 days, seed 7), real daily trade lists, costs in, fixed $250 a trade on 25K accounts, $500 on the
50K. Simulator: `mffu_sim.py`, 62 checks (hand-computed cases + rules-file match) in `test_mffu_sim.py` (all ok, numbers tied to research/lit/mffu_rules.json).
Research only: nothing live touched.

## Plain verdict
1. **Over all years (2021-10..2026-12) no strategy reaches a first payout more than 16% of the time from a fresh eval; 72-89% blow
   the account first.** The positive "$ per account bought" comes from the few accounts that reach 4 payouts, i.e. a lottery ticket.
2. **On 2026 only**, ATLAS and LIT reach a first payout 58-64% of the time from a Builder eval (median ~30-37 trading days =
   6-7 weeks), and an already-funded Builder 25K pays 78-80% of the time (median ~21 trading days). That is the whole case for them,
   and it rests on 2026 being typical; on 2021-25 both were near flat (ATLAS PF 1.09, LIT 1.03).
3. The near-miss book and its members: **no account reaches 50%** in either pool. Not a payout engine. s-atlasx X1-X3: zero.
4. **Why funded accounts stall:** the Builder 50% best-day rule. ATLAS's big winners (6-8R, $1,500-2,000 on one day) make the best
   day so large that the cycle must double it first; that is exactly where the real ATLAS account sits now.
5. MAE sensitivity (every trade touches its stop): first-payout odds fall at most ~5 points (ACDA, S4-5m, BOOK); ATLAS and LIT
   unchanged (they have real MAE in their trade lists).

## December 23-31 (6 sessions: 23, 24 half day, 26, 29, 30, 31)
- **Trading is OFF until Tue Jan 5 (owner 12-22).** With it off, the December payout is **$0**. The keep-alive micro cannot build
  the profit needed.
- If ATLAS were turned back on Dec 23: its funded account ($1,946 MFFU profit on the board; the "$921 to payout" line means the
  best day in the cycle is about $1,434, so the cycle must reach about $2,867) requests a payout by Dec 31 in **20% of paths (all
  years) / 35% (2026 pool)**, mean $165 / $284 to the owner. Without the best-day block it would be 99%: the rule is the blocker.
- A fresh eval cannot pay in December: passing takes the 6 sessions at best (ATLAS B50 19%, B25 17%, Rapid 0% because of its
  4-day minimum + 30% rule), then 1 activation day and 3+ funded days to reach $1,350.
- The real Dec 23-31 of 2021-2025 for ATLAS at $250 a trade: -$252, +$314, -$1,200, +$362, -$1,040 (3 losing years of 5).

## The payout table (MAIN = all years / RECENT = 2026 only)
"owner $/month" = mean owner $ after the split over the 6-month funded life, per account bought (blown = $0). "$ per account bought"
= mean owner $ in 6 months minus the price (Builder 50K $91.80, 25K $63, Rapid $97.20; the funded row has no price).

| strategy | hist PF 2021-25 / 2026 | account | first payout odds (all yrs / 2026) | median trading days to it | blown first | owner $/month | $ per account bought (6 mo, minus price) |
|---|---|---|---|---|---|---|---|
| ATLAS | 1.09 / 2.65 | Builder 50K eval->funded | 12% / 62% | 31 / 30 | 88% / 38% | $55 / $596 | $241 / $3485 |
|  |  | Builder 25K eval->funded | 10% / 64% | 34 / 34 | 89% / 35% | $23 / $293 | $75 / $1694 |
|  |  | Rapid EOD 25K eval->funded | 3% / 49% | 54 / 54 | 80% / 33% | $16 / $903 | $-1 / $5322 |
|  |  | Builder 25K funded (from $0) | 26% / 80% | 22 / 21 | 73% / 20% | $61 / $364 | $366 / $2186 |
| LIT | 1.03 / 3.09 | Builder 50K eval->funded | 14% / 58% | 60 / 34 | 81% / 42% | $61 / $522 | $274 / $3042 |
|  |  | Builder 25K eval->funded | 14% / 64% | 62 / 37 | 78% / 36% | $29 / $286 | $112 / $1651 |
|  |  | Rapid EOD 25K eval->funded | 3% / 44% | 81 / 54 | 60% / 34% | $14 / $754 | $-15 / $4427 |
|  |  | Builder 25K funded (from $0) | 34% / 78% | 39 / 22 | 63% / 22% | $69 / $350 | $415 / $2100 |
| ACDA | 1.22 / 1.08 | Builder 50K eval->funded | 15% / 8% | 52 / 68 | 81% / 82% | $63 / $23 | $288 / $44 |
|  |  | Builder 25K eval->funded | 14% / 8% | 54 / 68 | 82% / 83% | $30 / $11 | $117 / $2 |
|  |  | Rapid EOD 25K eval->funded | 7% / 3% | 74 / 89 | 75% / 76% | $27 / $8 | $63 / $-49 |
|  |  | Builder 25K funded (from $0) | 38% / 31% | 26 / 33 | 62% / 69% | $77 / $45 | $461 / $272 |
| ACDC | 1.26 / 1.51 | Builder 50K eval->funded | 2% / 1% | 115 / 123 | 15% / 4% | $3 / $2 | $-72 / $-80 |
|  |  | Builder 25K eval->funded | 2% / 1% | 119 / 122 | 15% / 4% | $2 / $1 | $-53 / $-57 |
|  |  | Rapid EOD 25K eval->funded | 0% / 0% | 147 / 123 | 12% / 3% | $0 / $0 | $-96 / $-97 |
|  |  | Builder 25K funded (from $0) | 20% / 26% | 75 / 83 | 36% / 18% | $16 / $18 | $96 / $109 |
| C1 | 1.38 / 0.83 | Builder 50K eval->funded | 0% / 0% | 161 / - | 6% / 14% | $0 / $0 | $-91 / $-92 |
|  |  | Builder 25K eval->funded | 0% / 0% | 158 / - | 6% / 14% | $0 / $0 | $-63 / $-63 |
|  |  | Rapid EOD 25K eval->funded | 0% / 0% | - / - | 6% / 14% | $0 / $0 | $-97 / $-97 |
|  |  | Builder 25K funded (from $0) | 15% / 3% | 87 / 93 | 23% / 48% | $8 / $1 | $49 / $9 |
| DUAL | 1.41 / 0.99 | Builder 50K eval->funded | 0% / 0% | - / - | 1% / 0% | $0 / $0 | $-92 / $-92 |
|  |  | Builder 25K eval->funded | 0% / 0% | - / - | 1% / 0% | $0 / $0 | $-63 / $-63 |
|  |  | Rapid EOD 25K eval->funded | 0% / 0% | - / - | 1% / 0% | $0 / $0 | $-97 / $-97 |
|  |  | Builder 25K funded (from $0) | 3% / 0% | 105 / 116 | 6% / 2% | $1 / $0 | $9 / $0 |
| S4-5m | 1.21 / 2.2 | Builder 50K eval->funded | 16% / 37% | 62 / 86 | 72% / 22% | $69 / $163 | $319 / $884 |
|  |  | Builder 25K eval->funded | 16% / 36% | 62 / 86 | 73% / 22% | $34 / $79 | $139 / $409 |
|  |  | Rapid EOD 25K eval->funded | 12% / 28% | 84 / 108 | 75% / 22% | $37 / $81 | $126 / $389 |
|  |  | Builder 25K funded (from $0) | 46% / 78% | 28 / 44 | 54% / 18% | $93 / $165 | $558 / $991 |
| auction-OD | 1.37 / 1.61 | Builder 50K eval->funded | 4% / 5% | 113 / 118 | 21% / 11% | $8 / $8 | $-45 / $-45 |
|  |  | Builder 25K eval->funded | 4% / 5% | 118 / 122 | 21% / 11% | $4 / $4 | $-42 / $-41 |
|  |  | Rapid EOD 25K eval->funded | 0% / 1% | 126 / 153 | 15% / 9% | $0 / $1 | $-95 / $-91 |
|  |  | Builder 25K funded (from $0) | 31% / 43% | 75 / 73 | 36% / 23% | $29 / $38 | $176 / $226 |
| auction-OTD | 1.26 / 0.5 | Builder 50K eval->funded | 2% / 0% | 115 / - | 32% / 66% | $3 / $0 | $-73 / $-92 |
|  |  | Builder 25K eval->funded | 2% / 0% | 115 / - | 32% / 66% | $1 / $0 | $-55 / $-63 |
|  |  | Rapid EOD 25K eval->funded | 0% / 0% | - / - | 26% / 64% | $0 / $0 | $-97 / $-97 |
|  |  | Builder 25K funded (from $0) | 14% / 1% | 73 / 64 | 57% / 94% | $14 / $1 | $82 / $8 |
| auction-POC | 1.65 / 1.32 | Builder 50K eval->funded | 1% / 0% | 103 / 108 | 9% / 3% | $1 / $0 | $-83 / $-89 |
|  |  | Builder 25K eval->funded | 1% / 0% | 102 / 108 | 9% / 3% | $1 / $0 | $-59 / $-62 |
|  |  | Rapid EOD 25K eval->funded | 0% / 0% | 147 / 98 | 6% / 2% | $0 / $0 | $-97 / $-97 |
|  |  | Builder 25K funded (from $0) | 8% / 4% | 84 / 86 | 24% / 14% | $6 / $5 | $34 / $29 |
| BOOK | 1.27 / 1.17 | Builder 50K eval->funded | 14% / 14% | 23 / 26 | 86% / 86% | $83 / $72 | $409 / $339 |
|  |  | Builder 25K eval->funded | 14% / 14% | 21 / 25 | 86% / 87% | $38 / $32 | $167 / $130 |
|  |  | Rapid EOD 25K eval->funded | 7% / 7% | 38 / 46 | 85% / 87% | $45 / $37 | $175 / $126 |
|  |  | Builder 25K funded (from $0) | 34% / 34% | 11 / 13 | 66% / 66% | $95 / $81 | $568 / $485 |
| X1 | 0.0 / 3.89 | Builder 50K eval->funded | 0% / 2% | - / 118 | 0% / 0% | $0 / $4 | $-92 / $-65 |
|  |  | Builder 25K eval->funded | 0% / 0% | - / 146 | 0% / 0% | $0 / $0 | $-63 / $-62 |
|  |  | Rapid EOD 25K eval->funded | 0% / 0% | - / - | 0% / 0% | $0 / $0 | $-97 / $-97 |
|  |  | Builder 25K funded (from $0) | 0% / 6% | 64 / 82 | 1% / 0% | $0 / $8 | $1 / $46 |
| X2 | 0.8 / 0.39 | Builder 50K eval->funded | 1% / 0% | 50 / 37 | 99% / 100% | $3 / $0 | $-72 / $-91 |
|  |  | Builder 25K eval->funded | 1% / 0% | 55 / 117 | 99% / 100% | $2 / $0 | $-52 / $-63 |
|  |  | Rapid EOD 25K eval->funded | 0% / 0% | 54 / - | 90% / 97% | $0 / $0 | $-95 / $-97 |
|  |  | Builder 25K funded (from $0) | 5% / 1% | 39 / 31 | 94% / 99% | $8 / $1 | $48 / $5 |
| X3 | 0.94 / 0.52 | Builder 50K eval->funded | 0% / 0% | 102 / - | 54% / 46% | $1 / $0 | $-84 / $-92 |
|  |  | Builder 25K eval->funded | 0% / 0% | 82 / 161 | 44% / 31% | $0 / $0 | $-62 / $-63 |
|  |  | Rapid EOD 25K eval->funded | 0% / 0% | - / - | 36% / 30% | $0 / $0 | $-97 / $-97 |
|  |  | Builder 25K funded (from $0) | 6% / 2% | 74 / 73 | 72% / 80% | $6 / $2 | $37 / $11 |

## December table
| strategy | ATLAS funded today: payout request by Dec 31 (all yrs / 2026) | mean owner $ | fresh eval passes in the 6 sessions (B50 / B25 / R25) | real Dec 23-31 P&L 2021 / 22 / 23 / 24 / 25 ($250 a trade) |
|---|---|---|---|---|
| ATLAS | 20% / 35% | $165 / $284 | 19% / 17% / 0% | -252 / +314 / -1200 / +362 / -1040 |
| LIT | 13% / 38% | $104 / $309 | 6% / 5% / 0% | -253 / -82 / +0 / +1570 / -832 |
| ACDA | 6% / 2% | $50 / $17 | 1% / 1% / 0% | -19 / +93 / -86 / -645 / -16 |
| ACDC | 1% / 0% | $8 / $1 | 0% / 0% / 0% | +0 / +0 / +0 / +65 / +0 |
| C1 | 0% / 0% | $0 / $0 | 0% / 0% / 0% | +0 / +0 / +0 / +0 / +0 |
| DUAL | 0% / 0% | $0 / $0 | 0% / 0% / 0% | +0 / +0 / -24 / +0 / +67 |
| S4-5m | 9% / 5% | $69 / $40 | 0% / 0% / 0% | +1189 / +0 / -36 / -253 / -1022 |
| auction-OD | 1% / 0% | $8 / $1 | 0% / 0% / 0% | +328 / +5 / +13 / -224 / +0 |
| auction-OTD | 1% / 0% | $7 / $1 | 0% / 0% / 0% | +269 / +0 / +0 / +0 / -127 |
| auction-POC | 1% / 3% | $5 / $23 | 1% / 1% / 0% | -270 / +0 / +0 / -255 / +0 |
| BOOK | 28% / 22% | $229 / $179 | 13% / 12% / 0% | +1498 / +99 / -133 / -1313 / -1098 |
| X1 | 0% / 2% | $4 / $20 | 0% / 0% / 0% | +0 / +0 / +0 / +0 / +0 |
| X2 | 8% / 4% | $62 / $36 | 10% / 9% / 0% | -115 / -775 / -287 / -260 / +1892 |
| X3 | 2% / 0% | $19 / $0 | 0% / 0% / 0% | +493 / -97 / +270 / +0 / -386 |

## Labels (PREREG section 5)
PAYS (>= 50% first payout on one account AND positive $ per account, all years): **none**. MAYBE (only on 2026): **ATLAS, LIT**.
NO: the book, its 8 members, X1-X3.

## Not modelled
Rapid funded news ban, the 7-day rule (keep-alive), overlapping trades applied in entry order, the live bot's room-based sizing
(this lane used fixed $ risk by PREREG; the live bot sizes smaller near the floor, which lowers blow-ups and slows payouts).
Leaderboard misses without a saved trade list were not simulated (only the 8 s-book members have trade lists).

Re-run: `python -X utf8 research/foundry/s-prop/run.py` (~25 s); tests: `python -X utf8 research/foundry/s-prop/test_mffu_sim.py`.
