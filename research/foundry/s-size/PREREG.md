# s-size PREREG (Foundry wave 4, BACKLOG_W4 row 14; night 12-23). Written and committed BEFORE any variant is run.

Question: is the live risk per trade (eval two_week room_f 0.4 = 40% of the trailing room) too big for MFFU payouts?
d-pros habit #3 (pros risk 0.25-1%, we risk 40-50% of the room), #4 (size x (1 - DD/limit)), #14 (fixed $ vs "need" sizing),
d-review leak 2 (one signal copied to N accounts = one bet). RESEARCH ONLY: nothing in engine/, live_model*.json, server.py, sw.js,
build_web_dashboard.py, jarvis/apps.js touched; no orders, no arming. Live sizing (owner-approved room_f 0.4) changes only with
the owner's yes: the output is at most a yes/no card.

## 0. Base (inputs copied unchanged into inputs/, sha256 prefix)
- Trades: d-risk `trades.csv.gz` (night-1223-d-risk @ 7e23fccb, 5aab91abd8af): live LIT twin 656 trades (live_model.json,
  2021-10-19 .. 2026-12-21) + ATLAS golden 1,288 (+28 twin), costs in (LIT pts x $2 - $1.90 a micro; ATLAS net R x stop x $2).
  Sessions = d-risk build.json (ef5241563f61). ATLAS 2026-10-14..10-25 left out (as d-risk).
- Engine: d-risk run.py (10f3a902295d) LIVE rule = live sizing: eval min(cap, 0.4 x room x m / su, daily left, room-1, base qty),
  one-winner target clamp, ATLAS x0.5 in the Builder evals, Rapid ATLAS lane min($250, 30% room, daily left), LIT weekly stop
  [2, 0.5]; funded = evalspeed Funded (f_room 0.4 on 25K / 0.6 on 50K, today's payout rules: first at MFFU's minimum, then the
  max request, best day <= 50% of the cycle, Builders close after payout 4); slot = eval -> 5 sessions -> funded -> payouts /
  lost -> rebuy at the owner's price (B50 $91.80; B25 $63 first, $43 rebuy; R25 $97.20).
- **s-funded correction applied (open losses count):** s-funded (night-1223-s-funded @ 697d789b) found s-prop never counted ATLAS's
  open loss. d-risk did not model open loss at all. Here every trade's worst open loss is checked against the floor before the
  trade's P&L is booked: mae $ per micro = -(mae_pts x $2) - $1.90 from research/anatomy/trades_{lit,atlas}.json (mae_pts is a
  positive size; sign fixed as s-funded), joined on (bot, entry_t). Unmatched trades: mae = min(realized, -0.5 x stop $) (s-funded
  default). Breach while open = account lost at the floor (eval "fail", funded "lost"). LIVE is re-run with this fix (it is the
  comparison base; d-risk's numbers without it are printed as a reproduction check only).
- Monte Carlo: 5-session moving blocks (kit.stats.block_indices), 2,000 paths, seed 23, the SAME index paths for every variant
  (common random numbers). Eval horizon 60 sessions, slot 126 sessions.

## 1. Accounts
- B50 = Builder 50K eval -> funded (LIT + ATLAS combo, as d-risk).  B25 = Builder 25K eval -> funded (combo).
- R25 = Rapid EOD 25K eval -> funded (LIT + ATLAS lane).
- F25 = Builder 25K funded from $0, ATLAS only (the live ATLAS funded account); after a loss / close the slot rebuys a B25 eval
  (ATLAS only, $43) and goes on.
## 2. Periods
2026H1 = Jan 1-Jun 30 | 2026H2 = Jul 1-Dec 22 | 2021-25 = Oct 18 2021-Dec 31 2025 (each its own bootstrap pool).

## 3. Variants (each alone vs LIVE; every multiplier still bound by the caps: micros, daily left, room-1; q < 1 = skip)
| id | rule |
|---|---|
| LIVE | as above (eval room_f 0.4; funded f_room 0.4 / 0.6) |
| A10 / A20 / A30 | eval room_f = 0.10 / 0.20 / 0.30; funded f_room scaled the same (x f/0.4: 25K 0.1/0.2/0.3, 50K 0.15/0.3/0.45); Rapid ATLAS lane $250 x f/0.4 and 30% room x f/0.4. (A40 = LIVE) |
| B | live size x max(0, 1 - DD/limit), DD = peak balance - balance at the trade (inside the day, realized), limit = the account's MLL ($2,000 / $1,000); eval and funded |
| C1 | fixed $ risk: q = floor(R$ / su), R$ = $500 on 50K, $250 on 25K (s-prop's fixed sizing), no room fraction; still capped by micros, daily left, room-1 (and base qty) |
| C2 | fixed $ = 40% of the starting room held fixed: $800 on 50K, $400 on 25K; same caps |
| D500 / D1000 / D1500 | FLEET cap: total $ at risk (q x su summed over the accounts) on one signal (same bot, same trade) across the fleet <= X = $500 / $1,000 / $1,500; when over, every account's micros scale down by X / total (floor, accounts that drop below 1 micro skip). Fleet = today's 5 slots run on the same day path: B50, B25, R25, R25, F25 (ATLAS only). Reported at fleet level vs LIVE-fleet (no cap) |

## 4. Reported per variant x account x period
pass odds in 60 sessions, median sessions to pass, blow-up odds (first eval fails / stuck in 60), first-payout odds in the slot +
median sessions to it, funded accounts lost per slot, payouts per $ of fees (slot gross owner $ / slot fees), owner $/month (slot,
after split and every fee). Fleet (D): fleet owner $/month, fleet blow-ups per slot, payouts per $ of fees.
**January from today's balances (18 sessions, Jan 5-29):** pools 2026 (H1+H2) and 2021-25, LIVE and every A/B/C variant:
- Zlarior B50 eval: profit +$1,238, floor +$79 (room $1,159), target $3,000.  Zlarior 25K #2 (B25 eval): +$155, floor -$118.
- Rapid EOD 25K: +$238, floor -$614. Rapid EOD 25K #2: -$114, floor -$980 (Rapid best day so far unknown: set = max(profit, 0)).
- ATLAS funded (F25, ATLAS only): +$429, floor -$117, peak $883, cycle best day $676, cycle P&L $429, 20 cycle days, no payout yet.
Evals: P(pass in Jan), P(blown in Jan). Funded: P(first payout in Jan), P(blown in Jan), mean owner $ in Jan.

## 5. Decision rule (fixed now)
A variant x account is a card only if owner $/month > LIVE in 2026H1 AND 2026H2 AND 2021-25 (paired path difference, one-sided;
the cell's p = max p over the 3 periods; Holm over ALL variant x account tests: 7 per-account variants x 4 accounts + 3 fleet
variants = 31 tests, Holm p < 0.05) AND blow-up odds not higher than LIVE in any period (eval blow % <= LIVE + 0.5 point MC
tolerance; F25: funded lost per slot <= LIVE + 0.02). Otherwise NO. A card is the owner's yes/no; nothing changes live from here.
Also reported (not a gate): the eval pass odds change, and 2026-only vs 2021-25 split of the result.

## 6. Not modelled (stated)
News bans; 7-day inactivity (keep-alive covers it); the pause to Jan 5 (rows assume both bots trade); queue/partial fills;
the fleet's actual bot map (fleet uses the sim's account mix); MAE timing vs the other open trade (trades are sequential).
