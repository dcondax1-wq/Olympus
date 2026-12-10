# AEGIS fleet (night 2026-12-10): pre-registered design, committed BEFORE any scored run

PAPER RESEARCH ONLY. Nothing live changes: no live_model*.json, no engine/ file, no sizing, no orders. Branch night-aegis-fleet.
Question (owner's AEGIS doc): one ATLAS signal now risks about $760-1,100 across all 5 accounts at once (Dec 9: -$764 + -$330).
Which FLEET policy turns the same signals into the most real CASH (payouts to the owner, net of eval fees) without blowing up
several accounts on one bad day? And: ATLAS first payout at $1,350 (ask MFFU's $250 minimum) or $1,600 (ask $500)?

Already tested and rejected (docs/TESTED_AND_REJECTED.md, not re-run): a fleet DAILY loss cap (2026-12-02: NO), fleet drawdown x0.5,
bad-day cool-down x0.5, eval profit lock, payout-line lock (empire sizing 2026-11-30: 0 of 6), alternate full/half size per LIT signal
on the two Zlarior evals (lit_two_eval_stagger: -$80 / -$49 a month). NEW here: caps and account selection PER SIGNAL across the
whole fleet, and the payout threshold.

## Engine (new, research/aegis/fleet/fleet_sim.py)
Same trade streams as every money study since 2026-11-22: tools/money/stack_one_account.data() after
tools/account4_sim.apply_costs() + tools/atlas_risk.rapid_patch(T_costs()) (LIT: the stored live-rule trades, 1m entries in 2026,
5m in 2021-25; ATLAS: tools/atlas.account_units, costs from engine/costs.py; $1.90 a micro round trip). Sessions 2021-11-01 ..
2026-10-16. NEW: the 5 accounts are stepped TRADE BY TRADE together (not session by session), so a fleet rule can see every
account's size for the same signal before any of them books it.
Sizing (the live rules, from the same code the bot calls):
- LIT on an eval: engine/sizing.lit_qty, live_model.json two_week (room_f 0.4, kept to session 80) on the plan's numbers
  (tools/account4_sim.ecfg; the bot's soft day $1,000 50K / $500 25K).
- ATLAS on a Builder eval (combo50k / combo25 live): the same lit_qty need size x 0.5 (atlas_size_factor eval 0.5), min 1 micro,
  then engine/account_b.dll_guard (one full stop-out <= the soft day left).
- ATLAS on a Builder funded account (account B, FUNDED_ON live): engine/sizing.funded_qty on the 25K preset with pct 0.4,
  streak_shrink 2 (1 micro after 2 losers in a row until a winner), dll_guard.
- LIT on a Builder funded account: engine/sizing.funded_qty on tools/uprisk.UP25 / UP50 (60% of the room, $50-750 / $100-1,500).
- Rapid EOD (eval + funded): LIT as above; ATLAS lane $250 / 30% of the room (stack_q); eval best-day guard 30% x $1,500 x 0.95;
  funded Tier-1 news rule (flat 2 min before to 2 min after; stack_one_account.news_rule).
- One position per account (first_in: a signal arriving while that account holds a trade is skipped there). ATLAS never opens
  against an open LIT position on any account (no hedging). Not modelled: LIT entering against an open ATLAS closing it first.
Account rules (research/lit/mffu_rules.json via engine/copy_accounts, numbers in docs/ACCOUNT_RULES.md): EOD trailing floor
(moves at the close, open losses count intraday via each trade's worst excursion), lock at +$100, soft daily loss (a trade that
would cross it is cut there), stuck line ($200 50K / $100 25K room = dead), target + min days + Rapid 30% best day, pass -> funded
2 sessions later ($0 activation). Funded payouts: Builder 25K buffer $1,100, Builder 50K $2,100; Builder cycle >= 2 traded days,
best day <= 50% of the cycle's profit, >= $250 / $500 made since the last payout; Builder bot plan: after the first payout wait for
the max request ($1,000 at $2,100 / $2,000 at $4,100); 80% split; Builder closed after payout #4 (never #5 = live move, every sim
sleeps) and re-bought. Rapid funded: daily, $500 minimum, above $1,100 buffer + the bot's $500 keep, >= $250 since the last, 90%.
A dead eval / lost funded account / Builder closed after #4 is re-bought the next session at the OWNER's price (Builder 50K
$91.80, Builder 25K $63, Rapid EOD 25K $97.20) and runs the same book. MFFU caps (5 sim funded, 1 x 50K + 2 x 25K Builder,
3 Rapid) never bind with these 5 slots.

## Start state (Dec 10 2026, the lead's brief + LEDGER 12-09; profit vs the account start)
| slot | account | stage | profit | floor | book |
|---|---|---|---|---|---|
| Z50 | Builder 50K | eval | +$1,565 | +$79 (brief) | LIT + ATLAS x0.5 |
| A25 | Builder 25K "ATLAS" | funded, 0 payouts | +$635 | -$117 (room $752, LEDGER 12-09) | ATLAS only |
| Z25 | Builder 25K #2 | eval | +$454 | -$118 (ASSUMED: peak = the Dec 2 board's +$882) | LIT + ATLAS x0.5 |
| R1 | Rapid EOD 25K | eval | +$256 | -$631 (ASSUMED: peak = Dec 2's +$369), best day $304 assumed, 4+ days | LIT + ATLAS (Rapid) |
| R2 | Rapid EOD 25K #2 | eval | -$108 | -$1,000 (ASSUMED: bought Dec 3, peak $0), 3 days | LIT + ATLAS (Rapid) |
A25's open cycle: best day $304 assumed (no record in the cloud).

## Paths
1,000 paths x 126 sessions (6 months) per market, 5-session week blocks (tools/uprisk.mc_paths, seed 23): H1 = 2026 Jan-Jun,
H2 = 2026 Jul-Oct 16 (the honest base case), REF = 2021-11..2025 (5m LIT entries: the bad market). Every policy runs on the SAME
paths. No Christmas overlay (stated: Dec 15 - Jan 5 was weak in past years, so the first month here is optimistic).

## Policies (pre-registered, 11 counted + today)
| id | rule |
|---|---|
| P0 | today: every account takes every signal of its book at its own size |
| CA300 / CA500 | fleet $ risk cap per ATLAS signal: if the sum over accounts of q x full stop-out (stop + 1 tick, $1.90) > cap, every account's q is scaled by cap / sum, rounded down (a 0 = skipped there) |
| CX300 / CX500 | the same cap on EVERY signal (LIT too) |
| N1 / N2 / N3 | at most N accounts take one ATLAS signal; order: funded accounts first (ATLAS's home A25 first), then evals by room, most first |
| STAG | ATLAS staggered: A25 (funded home) takes every ATLAS signal; the other 4 alternate by signal in two pairs (Z50 + R1, Z25 + R2) |
| H500 / H800 | an EVAL account with room < $500 / $800 trades half size (q -> max(1, floor(q / 2))), LIT and ATLAS |
Payout variants (policy P0, A25 and every later Builder 25K funded): FP1350 (today: first at >= $1,350 profit, ask what MFFU allows,
>= $250), FP1600 (first at >= $1,600, ask >= $500), FP2100 (info only: skip the small first, wait for the $1,000 max at $2,100).
12-month horizon also run for the payout variants (the 4-payout limit makes the small first payout use up a slot).

## Reported per policy x market
Per eval (Z50, Z25, R1, R2 as they stand today): pass % within 21 / 42 sessions (~30 / 60 calendar days), fail % within 21 / 42,
median sessions to pass. Fleet: blow-ups (eval fail / stuck, funded lost) mean per 6 months, P(any within 42 sessions), P(3+
within any 10 sessions); cash to the owner per month (after split), new eval fees per month, NET $/month (cash - fees) over 6
months, net p10; cash in the first 2 months; worst fleet day (p5 over paths of each path's worst day, and the worst seen); worst
single-signal fleet loss; first cash session (median). Payout variants: A25 first payout % within 21 / 42 sessions, median
session, P(A25 lost before its first payout), A25 slot cash 6 / 12 months, fleet net.

## Decision rules (fixed now)
Fleet policy -> a YES proposal to the owner only if: (a) NET $/month >= P0 in H1 AND H2 AND REF; or (b) NET $/month >= 95% of P0
in H1 and H2, REF net >= P0's, AND P(any blow-up within 42 sessions) at least 5 points lower than P0 in all three markets.
Otherwise NO (and a dated line for docs/TESTED_AND_REJECTED.md in the write-up). 11 policies x 3 markets: a one-market win is noise.
Payout: $1,600 -> YES only if the 6-month A25 slot cash AND fleet net are higher in BOTH 2026 halves AND P(A25 lost before its
first payout) rises by < 5 points in both halves; otherwise keep $1,350 (NO). REF reported, not deciding (the 2021-25 LIT is a
different strategy resolution).

## Addendum A (lead request 23:20 ET, written BEFORE these runs): STRESS "ATLAS performs like 2021-25 from tomorrow"
The regime lane found every ATLAS member lost money over 2021-25 (combined -$1,514/mo) while 2026 H1 / H2 PF is 2.58 / 1.98.
- STRESS market: each simulated session = LIT's trades of a Jul-Oct 2026 session (the honest base, the same H2 paths, seed 23)
  + ATLAS's trades of an independently drawn 2021-25 session (5-session blocks, seed 29), shifted to the LIT session's date with the
  same ET clock time (the Rapid funded news rule uses the ATLAS trade's own historical day). Same start state, same rules.
- Policies run in STRESS: P0, CA300, CA500, CX500, N1, N2, STAG, H800, plus two added for this question: AF = ATLAS only on FUNDED
  accounts (evals take LIT only), A0 = ATLAS off everywhere (reference). Also AF and A0 in H1 / H2 / REF so the cost of the
  insurance in a good market is shown. Reported with the same metrics. These are scenario runs, not decided by the rules above:
  they price the insurance; the owner decides.
- Early-warning line (rule fixed now): over the last N completed ATLAS trades (N = 20 and N = 40), the sum of net R per trade
  (R = (points x $2 - $1.90) / ((stop + 1 tick) x $2 + $1.90), size-free). ALARM when that sum falls below the 5th percentile of the
  same rolling sum on 2026 H1 block-bootstrap paths (1,000 paths x 126 sessions, seed 31; threshold picked on H1 only). Reported:
  false-alarm % within 6 months on Jul-Oct 2026 paths (2026 world), alarm % and median ATLAS trades / sessions to the alarm on
  2021-25 paths (the bad world), and the line in $ at today's sizes (the ATLAS 25K ~ 40% of its room a trade, and the fleet's
  mean $ at risk per ATLAS signal).

## Addendum B (lead round 2, 00:20 ET Dec 10, written BEFORE these runs)
Owner rule stands: ATLAS's first payout stays at MFFU's minimum ($250 at $1,350). Nothing below changes a threshold of addendum A.

B1. Real start state (replaces the estimates; same engine, same paths, same seeds, same policies, same decision rules). Source: the
PC status feed (ntfy kind le-live / le-live-ext, posts of Dec 9-10 ET). NinjaTrader gives balance + floor for the 50K and the ATLAS
25K; for 25K #2 and the two Rapids it gives the balance and the PC's day-by-day P&L (block mf, last 8 traded days), so their peak
= the highest end-of-day balance in that record and floor = peak - $1,000 (EOD trailing). Values (profit vs start):
| slot | balance | peak | floor | best day | traded days | sessions |
| Z50 | 1,564.94 | 2,079.10 | 79.10 (NT) | 1,014 | 22 | 39 |
| A25 | 635.32 | 882.96 | -117.04 (NT) | cycle: best 676, 7 days (PC payout tracker) | 7 | 18 |
| Z25 | 454.20 | 914 | -86 | 338 | 6 | 15 |
| R1 | 255.96 | 376 | -624 | 338 | 6 | 13 |
| R2 | -108.26 | 12 | -988 | 20 | 2 | 4 |
Runs: the full grid (11 policies + CP500 post-hoc, payout variants), the STRESS set and W20 / W40, n = 1,000, as before; files
results_pc.json / results_stress_pc.json / results_warn_pc.json. Round-1 files are kept to show what changed. The policy and
payout decisions are re-read with the same rules on the new numbers. Added metric (no decision uses it): cash minus fees in the
first 21 sessions (month 1).

B2. Holiday overlay on the first month (P0, H1 / H2 / REF; no decision rule, it corrects the estimate). The path's sessions get
real dates from Thu Dec 10 2026 on (weekdays), with the bot's own CME calendar (engine/cme_calendar, read only): a closed date
(Fri Dec 25, Fri Jan 1) is skipped (no session); an early close (Thu Dec 24, halt 13:15 ET) keeps only trades entered before
13:00 ET (the bot's entry cut) and a trade still open at 13:10 ET (the bot's flat time) is booked at 0 points (costs paid; the
real exit price is unknown). Two variants:
 HOL-A = calendar only. HOL-B = calendar + every session dated Dec 15 - Jan 5 takes its trades from a random past session dated
 Dec 15 - Jan 5 in the 2021-25 data (seed 41; the only holiday-window sample there is: ATLAS PF 0.51, LIT -$16 a trade there).
Metric: cash minus fees in the first month = sessions dated Dec 10 - Jan 8 (20 sessions with the calendar) vs the base's first
21 sessions; plus the 6-month net $/month.

B3. Out-of-sample check of the ATLAS early-warning line (W40: the last 40 completed ATLAS trades sum below -1.58R; also W20 shown).
 Series T1 (primary): ATLAS's trades Oct 17 - Dec 3 2026 (bars end Dec 3) re-made by its members' own research code
 (tools/atlas_members, default keys = the research trades; EMA span widened to the last bar as the litbase lane did), combined by
 ATLAS's rules (one position, max 2 a day, order EMA, MACD, S/R on a tie), net R per trade by the same formula as addendum A,
 appended to the sim's own 2026 ATLAS stream to Oct 16 (so the 40-trade window is full from the first new trade).
 Series T2 (secondary, no verdict alone): T1 + the PC-reported ATLAS trades Dec 4 - Dec 9 (R as the PC reports it); plus every
 live ATLAS fill the cloud can see Oct 17 - Dec 9 listed beside its T1 twin (agreement check).
 Classification of the window (fixed now): "bad world" if the window's ATLAS PF < 1.0, else "good world". Outcome: fires + bad =
 hit, fires + good = false alarm, quiet + good = correct quiet, quiet + bad = miss. Reported: trades in the window, PF, mean R,
 lowest 40-trade sum, distance to the line in R and in $ (ATLAS 25K ~$300 a trade).
 $ impact of "ATLAS to 1 account when it fires": the R of every window trade after the alarm x the $ per R of the accounts it
 switches off (today's mean fleet $ at risk per ATLAS signal from the B1 P0 H2 run, minus the ATLAS 25K's ~$300); $0 if it never
 fires. Also shown, not judged: the same $ if ATLAS had been on 1 account for the whole window (the price of switching early).
