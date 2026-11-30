# Empire sizing levers (2026-11-30): pre-registered design, committed BEFORE any scored run

PAPER RESEARCH ONLY. Nothing live changes, no live_model*.json edit, no orders. Branch empire-sizing (never pc).
Question (lead): are there BIG sizing / timing levers that are NOT per-trade grading (grades, bigger LIT room_f, per-account
hole sizing, member pause, dead hours, x1.25 single hours, eval DP sizers are already rejected: docs/TESTED_AND_REJECTED.md)?
Four families: (1) account-level risk budgeting, (2) profit lock near the eval target / the payout line, (3) a FLEET rule so one
bad day cannot fail several accounts at once, (4) time-of-day size where each strategy's edge is proven.

## Engine (reused, not rebuilt)
research/onebook/book.py (= research/plans/rank.py real fills: ATLAS at 10 ticks a side, LIT two_week eval sizing room_f 0.4,
ATLAS lane, the MFFU funded presets, every MFFU rule: Rapid 30% eval best day, Builder 50% funded best day, soft DLL, EOD
trailing floors + lock, buffers, min / max payouts, splits, stuck line, re-buy after a fail / loss at the owner's price).
NEW: research/empire/sizing/fleet_sizing.py steps ALL FOUR accounts session by session on the SAME market path (same signals,
same days), so fleet-level rules and same-day joint failures are real. Start = today's state (board 2026-11-30 08:42 ET):

| id | account | stage | bal vs start | room | today's book |
|---|---|---|---|---|---|
| Z50 | Zlarior Builder 50K | eval | -$523 | $1,309 | B08 LIT + ATLAS x0.5 in the eval (combo50k live) |
| Z25 | Zlarior 25K #2, Builder 25K | eval | +$19 | $996 | B08 (combo25 live) |
| R25 | Rapid EOD 25K | eval, fresh-ish | -$5 | $995 | B03 LIT + ATLAS |
| A25 | ATLAS Builder 25K | FUNDED, 0 payouts | +$401 | $1,000 | B02 ATLAS only |

Paths: 1,000 x 126 sessions (6 months), 5-session week blocks, seed 23 (rank.py). Markets: H1 = 2026 Jan-Jun, H2 = 2026 Jul-Oct 16,
Y25 = 2025 (the "2025-like" bad market), REF = 2021-11..2025 (reported + a not-worse check).

## Size hook (one place, all variants)
Every quantity from the real sizers (eval LIT two_week, eval ATLAS lane, funded LIT preset, funded ATLAS lane) is multiplied by
m = m_account(session) x m_trade(trade). m < 1: q' = max(1, floor(q x m)) when q >= 1 (a cut, never a skip: as engine/combo50k).
m > 1: q' = floor(q x m), then capped so q' x loss1 < room and q' x loss1 <= soft day left, q' <= max micros (loss1 =
(stop + 1 tick) x $2 + $1.90). Nothing else in the engine changes.

## Variants (pre-registered, 6 counted + today)
| id | family | rule |
|---|---|---|
| V0 | today | m = 1 everywhere |
| A1 | (1) fleet drawdown-scaled | fleet equity = sum of all 4 accounts' closed P&L since the start (fees not counted). When it is >= $1,500 under its high-water mark, every account x0.5 from the next session; back to x1.0 once it is within $500 of the high-water mark |
| A2 | (1) inverse-volatility per strategy | per strategy (LIT, ATLAS), m = clip(sd_ref / sd_20, 0.5, 1.0): sd_20 = st. dev. of the net R of that strategy's last 20 SIGNALS on the path (taken or not), sd_ref = the median 20-signal sd on 2026 H1 (fixed from H1 before the run, printed). Down-only (equal-risk = today = V0) |
| B1 | (2) eval profit lock | an EVAL account whose need (rank's Ev.need()) is <= 20% of its target: x0.5 (protect the pass) |
| B2 | (2) payout-line lock | a FUNDED account within $300 of its payout line (balance >= buffer + request - $300, not yet paid this cycle): x0.5 |
| C1 | (3) fleet bad-day cool-down | after a session where >= 2 accounts closed red, every account x0.5 for the next session |
| D1 | (4) time-of-day size | per strategy, window W in {London = before 09:30 ET, NY = from 09:30}: x1.25 in the window whose net R per trade is higher in BOTH 2021-11..2024-12 AND 2026 H1 (the pick periods, decided by the script before the scored run, printed); none if they disagree. 2025 and Jul-Oct are never used to pick |

## Reported per variant x market
Per account: first-eval pass % / fail % within 126 sessions (eval accounts), median sessions to pass, first payout median
session + % paid in 6 months, owner $ / fees / net 6 months, lost %. Fleet: net $ 6 months (mean, p10), median session of the
first payout on ANY account, % of paths with >= 2 accounts failing / lost on the SAME session (the correlation), % with >= 2
within 5 sessions. Also today's (V0) pairwise same-day P&L correlation of the 4 accounts.

## Pass rule (fixed now)
A variant PASSES only if in EACH of H1, H2 and Y25: (a) the mean first-eval pass % over the 3 eval accounts is >= V0's + 1 point,
(b) the mean first-eval fail % is <= V0's, (c) the fleet's median first-payout session is <= V0's, (d) fleet net 6 months
>= V0's - $100; and REF fleet net >= V0's - $100. 6 variants x 3 markets: a one-market win is noise. Pass -> owner yes/no card
(live-money change = his call). Fail -> a dated line in docs/TESTED_AND_REJECTED.md. D1's ATLAS / LIT windows are judged only
on markets it did not pick on (H2, Y25), H1 shown.
