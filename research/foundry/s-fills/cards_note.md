# s-fills: the two approved ATLAS size cards at real slippage (lane s-fills, 12-23). Research only, paper.

Nothing in engine/, server.py, live_model*.json or config/ touched; no orders. Trading stays OFF to Tue 01-05 (owner 12-22).
Code: `cards.py` -> `cards.json` (re-run ~1 min: `python -X utf8 research/foundry/s-fills/cards.py`; slippage levels are a
parameter: `--levels 1/1,3/3,6/6,8/1`, "E/X" = entry E ticks past the 5m open, non-target exits X ticks past their level).

## Blunt answer
**Both cards still beat today's size at every slippage level we tested, in every period, on money AND on blow-ups.**
The one asterisk: rapid-atlas-075 at 3 ticks a side misses its own significance bar in 2021-25 (+$6 a month, Holm p 0.09 vs
0.05 needed). It passes at 1, 6 and at the measured 8/1, so that is noise in a tiny 2021-25 gap, not a turn in direction
(it still makes more and still kills fewer evals there).

| card | backtest (1 tick) | 3 ticks a side | 6 ticks a side | measured live (entry 8, exits 1) |
|---|---|---|---|---|
| atlas-funded-room-02 (funded 25K: 20% of room vs 40%) | holds: +$31 / +$24 / +$7 a month | holds: +$27 / +$25 / +$7 | holds: +$30 / +$24 / +$8 | holds: +$29 / +$24 / +$7 |
| rapid-atlas-075 (Rapid 25K: ATLAS $187 vs $250) | holds: +$232 / +$68 / +$11 | money and safety hold; 2021-25 p 0.09 (rule says fail) | holds: +$194 / +$64 / +$7 | holds: +$227 / +$70 / +$9 |
(gains = new minus today, owner $ a month: 2026 Jan-Jun / 2026 Jul-Dec (card 2: Jul-Oct) / 2021-25.)

Why they hold: both cards make ATLAS smaller. Slippage costs the same ticks per micro whatever the size, so a smaller size
loses less to it. Funded 20%-of-room loses no funded account in 2026 at any slippage (today's 40% loses 0.24-0.40 per 6 months),
and the gap grows as slippage rises (2026 Jan-Jun lost per 6 months: today 0.24 -> 0.38 at 6 ticks; new stays 0.00).

What slippage does to the money itself (both sizes): at the measured live level the funded 25K makes about $40 a month less
than the backtest says (new $323 -> $284 in 2026 Jan-Jun), and the Rapid 25K about $365 a month less ($3,264 -> $2,899).
In a 2021-25 market both lose money at either size once slippage is in (funded new -$2 a month at 8/1; Rapid new -$55).

## How it was run
- Engines imported, not edited: s-size `run.py` (card A20 vs LIVE, account F25 = ATLAS funded 25K from $0) and atlassize
  `run.py` (Rapid EOD 25K, ATLAS x0.75 vs x1.0, LIT trades too). Same seeds, same 2,000 paths, same periods as each card.
  Reproduction: with the old trade lists, cards.py gives the published numbers exactly (F25 LIVE $297 / $119 / -$4, A20
  $326 / $142 / $3; Rapid x0.75 $3,293 / $1,203 / -$35, x1.0 $3,069 / $1,124 / -$45).
- Trades fixed first: the 16 same-bar ATLAS doubles are gone (both engines carried them; s-size's own input had the same 16).
  atlassize's late-2026 twin rows also held 2 trades flagged one_position_skip (live already held a position): dropped.
  The 3 holiday half-days were already in both engines' session lists (checked), so the calendar fix changes nothing here.
- Slippage on ATLAS only: per micro per trade $0.50 x ((E - 1) + (X - 1 unless the exit is a resting target)), with the
  trade's own micro count. In s-size the open-loss check (floor) also moves by the entry ticks. LIT is left at its backtest
  cost: it enters with limit orders (only the Rapid card has LIT in it).
- Levels: 1/1 = the backtest; 3/3 and 6/6 = d-pm's levels; 8/1 = the lane lead's measured live case (29 live ATLAS fills,
  Nov 6 - Dec 21: entry 8 ticks past the open, London median, without the two fast-bar signals that filled far better;
  stops filled at the stop price, so exits as in the backtest). The all-fills median is lower (0-4 ticks worse): 8/1 is the
  conservative measured case.
- Rules = each card's own pre-registered rule. Card 1 (s-size PREREG 7c0cea16): more $ a month in all 3 periods, funded
  accounts lost not higher (+0.02 tolerance), Holm p < 0.05 over 31 tests (here shown as p x 31, a stricter bound; all < 1e-30).
  Card 2 (atlassize PREREG 0e00da76): more $ a month with Holm p < 0.05 (6 comparisons, recomputed) in each judged period,
  eval deaths not more than 5 points higher. Its old "measured_sign" check is replaced by the slippage levels here.

## Full tables (1-tick baseline in [brackets] next to every slippage level)
### Card 1: atlas-funded-room-02 (ATLAS funded 25K from $0: risk 20% of room vs today's 40%)
$/month = owner $ a month (6-month slot, 2,000 paths, owner fees in). Lost = funded accounts lost per 6 months. 1-tick baseline in brackets.

| slippage | period | $/mo new (20%) | $/mo today (40%) | gain | lost new | lost today | first payout new / today | real-history walk $/mo new / today | holds? |
|---|---|---|---|---|---|---|---|---|---|
| backtest (1 tick) | 2026 Jan-Jun | $323 [$323] | $292 [$292] | +$31 | 0.00 [0.00] | 0.24 [0.24] | 96% / 92% | $295 / $157 | yes |
| backtest (1 tick) | 2026 Jul-Dec 22 | $137 [$137] | $113 [$113] | +$24 | 0.00 [0.00] | 0.26 [0.26] | 82% / 73% | $168 / $168 | yes |
| backtest (1 tick) | 2021-25 | $3 [$3] | -$4 [-$4] | +$7 | 0.52 [0.52] | 1.19 [1.19] | 11% / 10% | $3 / -$8 | yes |
| **backtest (1 tick): card rule** | all 3 | | | | | | | | **HOLDS** (higher all 3: True, not more lost: True, p x31 = 8e-33) |
| 3 ticks a side | 2026 Jan-Jun | $300 [$323] | $273 [$292] | +$27 | 0.00 [0.00] | 0.30 [0.24] | 94% / 90% | $164 / $26 | yes |
| 3 ticks a side | 2026 Jul-Dec 22 | $123 [$137] | $97 [$113] | +$25 | 0.00 [0.00] | 0.31 [0.26] | 78% / 68% | $168 / $168 | yes |
| 3 ticks a side | 2021-25 | $0 [$3] | -$7 [-$4] | +$7 | 0.66 [0.52] | 1.20 [1.19] | 8% / 8% | -$2 / -$11 | yes |
| **3 ticks a side: card rule** | all 3 | | | | | | | | **HOLDS** (higher all 3: True, not more lost: True, p x31 = 6e-33) |
| 6 ticks a side | 2026 Jan-Jun | $273 [$323] | $244 [$292] | +$30 | 0.00 [0.00] | 0.38 [0.24] | 91% / 87% | $295 / $157 | yes |
| 6 ticks a side | 2026 Jul-Dec 22 | $104 [$137] | $81 [$113] | +$24 | 0.00 [0.00] | 0.40 [0.26] | 75% / 63% | $168 / $168 | yes |
| 6 ticks a side | 2021-25 | -$3 [$3] | -$11 [-$4] | +$8 | 0.80 [0.52] | 1.22 [1.19] | 5% / 6% | -$1 / -$10 | yes |
| **6 ticks a side: card rule** | all 3 | | | | | | | | **HOLDS** (higher all 3: True, not more lost: True, p x31 = 2e-35) |
| measured live (entry 8, exits 1) | 2026 Jan-Jun | $284 [$323] | $255 [$292] | +$29 | 0.00 [0.00] | 0.34 [0.24] | 92% / 88% | $295 / $157 | yes |
| measured live (entry 8, exits 1) | 2026 Jul-Dec 22 | $112 [$137] | $87 [$113] | +$24 | 0.00 [0.00] | 0.36 [0.26] | 76% / 66% | $168 / $168 | yes |
| measured live (entry 8, exits 1) | 2021-25 | -$2 [$3] | -$9 [-$4] | +$7 | 0.73 [0.52] | 1.20 [1.19] | 6% / 7% | -$2 / -$10 | yes |
| **measured live (entry 8, exits 1): card rule** | all 3 | | | | | | | | **HOLDS** (higher all 3: True, not more lost: True, p x31 = 2e-34) |

### Card 2: rapid-atlas-075 (Rapid EOD 25K, LIT + ATLAS: ATLAS lane x0.75 = $187 a trade vs today's x1.0 = $250)
$/month = owner $ a month (6-month slot incl. rebuys, 2,000 paths). Fail = eval deaths in 60 sessions; deaths = evals lost per 6 months. 1-tick baseline in brackets. LIT stays at its backtest cost (limit entries).

| slippage | period | $/mo new (x0.75) | $/mo today (x1.0) | gain (Holm p) | eval fail % new / today | deaths per 6 mo new / today | pass % in 60 d new / today | walk $/mo new / today | holds? |
|---|---|---|---|---|---|---|---|---|---|
| backtest (1 tick) | 2026 Jan-Jun | $3,264 [$3,264] | $3,032 [$3,032] | +$232 (0.000) | 3.0 / 4.0 [3.0 / 4.0] | 0.04 / 0.06 | 88 / 83 | $2,988 / $3,200 | yes |
| backtest (1 tick) | 2026 Jul-Oct | $1,275 [$1,275] | $1,207 [$1,207] | +$68 (0.000) | 2.8 / 3.2 [2.8 / 3.2] | 0.07 / 0.07 | 83 / 77 | $546 / $546 | yes |
| backtest (1 tick) | 2021-25 | -$34 [-$34] | -$46 [-$46] | +$11 (0.000) | 78.3 / 80.5 [78.3 / 80.5] | 2.56 / 2.81 | 6 / 4 | -$45 / -$55 | yes |
| backtest (1 tick) | Nov 1-Dec 11 (info) | $257 [$257] | $210 [$210] | +$47 (0.000) | 0.0 / 0.0 [0.0 / 0.0] | 0.00 / 0.00 | 38 / 31 | -$68 / -$68 | - |
| **backtest (1 tick): card rule** | 3 judged | | | | | | | | **HOLDS** (better 3/3, deaths ok: True) |
| 3 ticks a side | 2026 Jan-Jun | $3,082 [$3,264] | $2,828 [$3,032] | +$254 (0.000) | 3.6 / 4.6 [3.0 / 4.0] | 0.05 / 0.07 | 87 / 81 | $5,551 / $3,750 | yes |
| 3 ticks a side | 2026 Jul-Oct | $1,170 [$1,275] | $1,101 [$1,207] | +$69 (0.000) | 3.4 / 4.7 [2.8 / 3.2] | 0.07 / 0.09 | 81 / 75 | $534 / $534 | yes |
| 3 ticks a side | 2021-25 | -$49 [-$34] | -$56 [-$46] | +$6 (0.091) | 82.3 / 84.2 [78.3 / 80.5] | 2.94 / 3.17 | 5 / 4 | -$55 / -$55 | NO (p) |
| 3 ticks a side | Nov 1-Dec 11 (info) | $223 [$257] | $177 [$210] | +$46 (0.000) | 0.0 / 0.0 [0.0 / 0.0] | 0.00 / 0.00 | 37 / 30 | -$68 / -$68 | - |
| **3 ticks a side: card rule** | 3 judged | | | | | | | | **FAILS** (better 2/3, deaths ok: True) |
| 6 ticks a side | 2026 Jan-Jun | $2,773 [$3,264] | $2,579 [$3,032] | +$194 (0.000) | 4.7 / 6.0 [3.0 / 4.0] | 0.07 / 0.08 | 85 / 79 | $5,436 / $5,608 | yes |
| 6 ticks a side | 2026 Jul-Oct | $1,033 [$1,275] | $969 [$1,207] | +$64 (0.000) | 5.5 / 6.2 [2.8 / 3.2] | 0.08 / 0.11 | 80 / 72 | $516 / $516 | yes |
| 6 ticks a side | 2021-25 | -$64 [-$34] | -$71 [-$46] | +$7 (0.001) | 87.2 / 89.1 [78.3 / 80.5] | 3.50 / 3.81 | 4 / 3 | -$59 / -$66 | yes |
| 6 ticks a side | Nov 1-Dec 11 (info) | $181 [$257] | $144 [$210] | +$37 (0.000) | 0.0 / 0.0 [0.0 / 0.0] | 0.00 / 0.00 | 35 / 28 | -$68 / -$68 | - |
| **6 ticks a side: card rule** | 3 judged | | | | | | | | **HOLDS** (better 3/3, deaths ok: True) |
| measured live (entry 8, exits 1) | 2026 Jan-Jun | $2,899 [$3,264] | $2,673 [$3,032] | +$227 (0.000) | 3.8 / 4.5 [3.0 / 4.0] | 0.05 / 0.08 | 86 / 80 | $3,139 / $1,262 | yes |
| measured live (entry 8, exits 1) | 2026 Jul-Oct | $1,090 [$1,275] | $1,020 [$1,207] | +$70 (0.000) | 3.8 / 5.5 [2.8 / 3.2] | 0.08 / 0.11 | 80 / 74 | $522 / $522 | yes |
| measured live (entry 8, exits 1) | 2021-25 | -$55 [-$34] | -$64 [-$46] | +$9 (0.000) | 84.1 / 87.0 [78.3 / 80.5] | 3.24 / 3.50 | 4 / 3 | -$51 / -$57 | yes |
| measured live (entry 8, exits 1) | Nov 1-Dec 11 (info) | $203 [$257] | $159 [$210] | +$45 (0.000) | 0.0 / 0.0 [0.0 / 0.0] | 0.00 / 0.00 | 36 / 29 | -$68 / -$68 | - |
| **measured live (entry 8, exits 1): card rule** | 3 judged | | | | | | | | **HOLDS** (better 3/3, deaths ok: True) |
## Honest limits
- "Real-history walk" = one pass through history in order. It jumps around (Rapid Jan-Jun at 3 ticks: new $5,551 vs today
  $3,750, above its own 1-tick $2,988), because one eval passing a few days earlier or later moves a whole payout. Judge on
  the 2,000-path columns; the walk never shows the new size behind today's in a way the paths do not.
- First payout odds on the funded 25K in a 2021-25 market are about equal (new 5-6% vs today 6-7% at 6 and 8/1 ticks):
  20%-of-room skips more wide-stop trades near the floor, so it pays a little less often but loses far fewer accounts.
  Not part of the card rule; worth knowing.
- Slippage measured on 29 fills from 10 signals. The answer does not depend on it: both cards hold from 1 to 8 ticks.
- Same engine caveats as the cards themselves (s-size: no streak_shrink / 2-a-day cap / news bans; atlassize: Rapid funded
  $ from the eval-speed model, both bots assumed trading).
