# s-book: a book of wave-1 near-misses (Strategy Foundry wave 2, lane s-book, branch night-1222-s-book)

Written 2026-12-22 BEFORE any book run. Committed alone; its commit hash is the proof. Paper research only.
Briefs: research/foundry/WAVE_BRIEF.md + WAVE2_BRIEF.md (wave 2 wins where they differ).

## Idea and source
Diversification across weakly-related edges (Markowitz 1952; the "many small edges" CTA practice, e.g. Clenow "Following the
Trend" ch. 3; Carver "Systematic Trading" ch. 4 equal-risk handcrafting). Several wave-1 setups made money over 2021-25 alone
but failed the single-strategy gauntlet. Question: does an EQUAL-RISK book of them, chosen only on 2021-25, hold up in 2026?

Already tested and different: 2026-11-24 "walk-forward portfolio of every stored run" (picked on 2021-24 + 2026 H1, greedy
Sharpe, rejected) and 2026-11-22 "one-account combined book" (LIT/ATLAS/BLITZ sizing). This book uses only the wave-1 foundry
setups (named public sources, non-tuned) and picks on 2021-25 ONLY, no optimiser, no weights.

## Honesty note
The author could see research/foundry/leaderboard.json (every period of every miss) while writing this. To leave no room for
picking, rule M below only copies the gauntlet's own thresholds onto the 2021-25 columns; the one extra number (>= 50 trades) is a
sample floor. No 2026 column is read by the rule. The member list is produced by code (select.py) from the file as committed on
pc at c793f91e and printed in RESULT.md.

## Universe
`research/foundry/leaderboard.json` key `misses` (69 entries, pc c793f91e).

## Rule M (member selection, 2021-10..2025-12 numbers ONLY)
A miss is a member iff ALL hold:
1. its period row "2021-10..2025-12" exists with trades >= 50 (so 1m-only versions with no 2021-25 data are out);
2. 2021-25 net $ > 0;
3. 2021-25 PF >= 1.15 (the gauntlet's PF);
4. every neighbour the lane reported has 2021-25 net > 0 (its `net_2021_25`, else its first period row's net); a miss with
   no neighbour rows reported is NOT excluded by this line;
5. its lane's code under research/foundry/<lane>/ regenerates its trades (re-run here, so every trade is real). If it cannot,
   the member is dropped and named in RESULT.md (not replaced).
No other screen: no correlation screen, no weights, no cap per family.

## Sizing: equal risk per member
Every member trade counts at $250 risk: book $ = R_net x $250, R_net = the trade's net $ from the lane's own simulator (costs in:
$1.90 per micro round trip + 1 tick every fill) / its $ at risk (|entry fill - stop| x $ per point x qty). Shown too as a check
row: the lanes' native sizes (some lanes trade 1 micro, so they are not equal risk).
All member trades are taken (positions may overlap; the max number open at once and the max combined open risk are reported).

## Main parameters (ONE set) and neighbours (sensitivity only)
- Main: rule M as written (PF floor 1.15).
- Neighbours: the PF floor in M.3 one step down / up: 1.10 and 1.20. Reported, never chosen.
- Book + live ATLAS: the main book plus ATLAS's daily $ ($250 a trade, research/anatomy/trades_atlas.json 2021-10-19..2026-10-13,
  then the replay of engine/second.py via tools/refresh_backtests.py atlas, written into this folder, through the newest bar).
  Reported, not a separate verdict.
- Variants counted: 4 (main + 2 neighbours + book+ATLAS).

## How the book is judged (WAVE2_BRIEF tiers, periods = H.PERIODS)
Periods: 2021-10..2025-12 (in-sample for the selection, shown, not proof), 2026 H1, 2026 Jul1-Oct16, FRESH Oct17-Dec17.
Per period: trades, trades/week, PF (on trade $), net $, $/month, max DD $ (closed-trade, H.stats), win %.
- Placebo (book): for each member, 200 lane-style null draws (random side at the same entry; random time = same time of day on a
  random other day +-20 calendar days), the lane's own simulator, equal-risk $; the book null = the sum over members draw by draw.
  p = (1 + #null >= actual) / 201, on 2021-10..2026-12-17 net.
- Deflated Sharpe on the book's daily $ (H.deflated_sharpe), n_variants = 4.
- ES: every member's ES run (lane code, same params), equal risk, summed; net > 0 over the ES 2021-25 window (ES 5m starts
  2025-04-14).
- Neighbours net > 0 in 2021-25; no month > 40% of total profit (whole span).
- Prop: max DD, 50K (target $3,000, trailing $2,000) / 25K ($1,500 / $1,000) eval pass odds + median days (start every 5th trading
  day, 40-session horizon, as the ORB lane), prices Builder 50K $91.80, 25K $63 / $43, Rapid 25K $97.20; correlation of daily $
  with LIT / ATLAS (H.corr_with_current). prop_note from docs/ACCOUNT_RULES.md (a member that holds overnight is named).
- STRONG = every WAVE_BRIEF gauntlet line minus trade count; WATCH = net > 0 every period, PF >= 1.10 over 2021-25 and over 2026
  combined, raw placebo p < 0.10 (side or time), both neighbours net > 0; else FAIL.
Because selection used 2021-25, the honest test is 2026 H1, 2026 Jul-Oct and FRESH; RESULT.md says this first.

## Files
select.py (rule M), book.py (re-run members from the lane code, sizing, stats, placebo, eval, ATLAS), results.json (schema of
WAVE_BRIEF), RESULT.md, RERUN.txt. Never touches engine/, server.py, live_model*.json, sizing or arming.
