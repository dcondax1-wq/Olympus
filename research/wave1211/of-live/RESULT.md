VERDICT: FIX (order flow is live-ready on Sim; the eval lane is built, OFF, and NOT recommended yet).
1. Why the Sim lane never traded: its on-switch file was never written (nobody sent /oflane on), and "no file" = OFF. Fixed: Friday's PC update switches it ON once, by itself, for a SIMULATION account only (Sim102, or a free Sim101). An owner OFF is never overridden.
2. From Monday it also practises POSEIDON's eval rules on that Sim account: HC (first-hour flow, 10:30) and DF (sweep flip), 1 a day. $0 real money.
3. POSEIDON eval lane for Zlarior 25K #2: built, OFF, armed only by the owner's typed phrase. Every MFFU guard is in (one position with LIT/ATLAS, no hedging, quiet days, news, 15:55, kill, PLAN.md stop rule).
4. Money truth: HC = ~$156/month and 1.8 trades/week per micro (PF 1.22). Its stops are wide ($115-$390 a micro), so at PLAN.md's $100 a trade it NEVER trades. At $400 (1 micro) a simulated 25K eval passes 17% / fails 21% within 10 days. It cannot pass an eval in 7-10 days.
5. Faster graduation (G10): 10 Sim trades with good fills instead of 30, so about Jan 11-15 instead of Feb 1-15. It is an owner risk call, not proof (the bar was written after seeing PF 1.22).

Lane `of-live`, WAVE 1211, 2026-12-11. Paper / Sim only. Pre-registration: `DESIGN.md` (commit b6d716754, before any result).

## (1) Why the Sim practice lane never traded (ck.og on=0 n=0 since Nov 28)

Code path read end to end: switch `data/of_lane.json` -> `engine/ops_checks.of_lane_kick` (5-min ops task, 09:20 ET) -> runner
`engine/of_lane loop` -> `tick`. `of_lane_kick` returns "off" when `data/of_lane.json` has no `"on": true`, and `load_cfg` treats a
missing file as OFF. The file is only written by `/oflane on` (Telegram) or `--sim on` on the PC. Neither was ever sent (the
Nov 27 card "oflane-sim" asked for it). Every other part of the lane was tested and ready. Nothing was broken; it was never
switched on.

**Fix** (`engine/ops_checks.of_lane_seed`, called by the scheduled ops tick right before the runner kick): when
`data/of_lane.json` does NOT exist and the lane was never seeded, it writes ONE switch-on: `on: true`, account Sim102 (the
runner's morning re-pick uses Sim101 when Sim102 is not in NinjaTrader and nothing else uses Sim101), $200 lane A risk,
`hd_on: true` (HC/DF practice, $410 = 1 micro fits every HC stop). Marker `data/of_lane_seed.json` means it never runs twice. An
existing switch file is never changed, so an owner `/oflane off` stays OFF. `LE_OFLANE_SEED=0` or `data/of_lane_seed_off` turns it off.
Simulation accounts only (the lane refuses any other account in 3 places, unchanged).

What happens on the PC: the update lands in the 16:00-17:30 ET window. The ops tick (every 5 min) seeds the switch, so the PC's
status post already shows `og.on = 1` Friday evening. The runner starts Monday 09:20 ET.
**If `og.on` is still 0 on Saturday's post**, the file already existed with OFF (someone typed off once). Then only the owner
can switch it on: `/oflane on` in Telegram.

## (2) POSEIDON live

### The rule live = the backtest, bar for bar
`engine/of_hc.py` decides HC / DF after every 5m bar close from the live tick file's summary. It mirrors
`engine/of_candidates.signal` (FROZEN, the PC's full-year test). `tests/test_of_hc.py` proves parity:
- REAL 53 tick days (2026-09-27..11-26): `first_event + trade == signal` on 44 sessions, live levels (PDH/PDL/ONH/ONL) identical,
  and the bar-by-bar live replay gives the same 27 trades (day, side, entry, stop, exit, $).
- 120 synthetic days: the same, 107 trades.

One trade a day across both rules: the first event to come trades, and HC wins a tie at the same bar. The DESIGN said "HC first,
DF only if HC did not trade". This implementation reads it as: a DF before 10:30 takes the day, and HC that day is then skipped
with the reason logged. Stated here because it is an interpretation.

### On the Sim practice lane (from Monday, after the seed)
`engine/of_lane.hd_step`: same switch, same Sim account, same guards (one position per account, news, kill, pause, hedge, firm
rules). Market at the open of the next bar, stop = the rule's, 2R from the fill, flat 15:55. It has its own one-a-day count:
lane A's tested day cap and first-signal rank never see these rows. Closes carry `rule`, so the old lane A graduation counts only
lane A (`of_grad.lane_sim`). The new gate counts the HC/DF rows (`of_grad.hd_sim`, `g10_gate`). `hd_on` defaults to false for
every existing switch file (byte-for-byte as before); only the seed (or `--hd on`) turns it on.
`tests/test_of_lane_hd.py` drives the REAL lane tick on 8 synthetic tick days with a fake NinjaTrader. Every HC/DF row matched
`of_hc` on the same ticks, at most 1 entry a day, 6 filled and closed by stop / target / 15:55, 1 refused (lane A held the
account). 11/11.

### The eval lane (`engine/poseidon_eval.py`): BUILT, OFF
- **Switch:** `data/poseidon_eval.json`, written only by `python -X utf8 -m engine.poseidon_eval --on --account "<Name>" [--risk N]`
  after the owner types `I ACCEPT LIVE RISK`. Claude never writes it. With no file, no lane object exists: the hook in
  `live.py` is one `os.path.exists` a poll.
- **Signal:** the Sim lane's runner (its own BELOW_NORMAL process) writes `data/poseidon_signal.json`. The server only reads
  that tiny file and never summarizes ticks. A signal older than 75 s after its bar close, from another day, or already seen is
  never traded. If the Sim lane is OFF, there is no runner and so no signal.
- **Runs inside the bot server** on the account's existing NinjaTrader adapter config, with its own order tag `<id>p_` and its
  own state files. A separate process cannot work here: NinjaTrader allows one process per account lock.
- **Guards** (`tests/test_poseidon_eval.py` checks each, 30/30):
  - one position: POSEIDON, LIT, the ATLAS combo, any NinjaTrader position or working bracket on the account, or a LIT entry
    pending that poll
  - quiet days: no entry once LIT or ATLAS has traded the account that day (PLAN.md)
  - 1 a day, 3 a week
  - no hedging: refused if any account holds the opposite side; unreadable positions = refused
  - news (the account's own window), the 15:55 / early-close entry cut, kill, the owner's pause
  - PLAN.md stop rule: own sum <= -$300, 10 trades with <= 2 won, or room < $400
  - size = min($ risk, 40% of the room) / 1 micro's stop-out, max 3 micros
- **Exits:** the OCO bracket and the adapter's 15:55 close. The kill / phone FLATTEN close it (`live.py` kill list).
- **Shared book:** its closes join the account's book through `multi_account.Account.sharers`: one balance, one trailing floor,
  one day $, and LIT sees it as the other strategy on the account.
- **Default `risk_usd` $100** (PLAN.md step 2, pre-registered). Honest: at $100 HC never trades (0 of 16 in-sample HC trades
  fit), and only 3 of 11 DF trades do. `--risk 400` = 1 micro on every HC stop.

## (3) Faster graduation: G10 (pre-registered in DESIGN.md before any HC/DF Sim trade existed)

Sim proves EXECUTION; the PC's year proves EDGE. Thirty Sim trades cannot tell PF 1.22 from PF 1.0, so the 30 only cost time.

| gate | what it waits for | sessions from Mon Dec 14 | earliest ask |
|---|---|---|---|
| old (DESIGN_graduation, lane A) | 30 lane A Sim trades + the lane A year check (never run: the PC has not pushed its year) | 33-43 | Feb 1-15, 2027 (and still blocked on the year check) |
| **G10 (proposal)** | 10 HC/DF Sim trades with fills <= 2 ticks worse than the model, 0 order errors, net > -3 x risk; year HC >= 60 trades, PF >= 1.15, both 2026 halves >= 0 (met today: 96 / 1.22 / ++); ladder not stopped | 19-23 | **Jan 11-15, 2027** |

Coded as `engine/of_grad.g10_gate` (counts only, never acts). **Honest flag:** the G10 year bar (PF 1.15) was written AFTER
seeing HC's PF 1.22, and HC FAILED its own frozen bar (PF 1.30). A G10 pass therefore means "the owner may choose", not "proven".

## Money: every number

Per micro, costs in ($2.90 a trade), PC full year (~265 sessions, ~219 outside the cloud's 53-day sample):

| rule | trades/week | win % | PF | net $ | $/month | max DD | 2026 halves | its own frozen bar |
|---|---|---|---|---|---|---|---|---|
| HC | 1.81 | ~38 (from PF at 2R) | 1.22 | +1,973 | +156 | not in the PC's tiny block | + / + | FAIL (PF < 1.30) |
| DF | 1.30 | ~43 (from PF at 2R) | 1.44 | +1,650 | +131 | not in the PC's tiny block | + / - | FAIL (a negative half) |

The 53 cloud days are in-sample (HC 16 trades PF 2.93), so they are not evidence. Out-of-sample = the PC's year only. 2021-25:
impossible (no order-flow data before the PC's tick year).

Eval speed (`eval_speed.py`, `eval_speed.json`: 5,000 paths, 60 trading days, win odds matched to the year PF at the 53-day stop
sizes, EOD trailing with open losses counted, max 3 micros). Pass % / fail % within 10 / 30 / 60 trading days:

| rule | account | $ a trade | trades that fit | median days to pass | 10 d | 30 d | 60 d |
|---|---|---|---|---|---|---|---|
| HC | 25K | $100 | 0% | - | 0 / 0 | 0 / 0 | 0 / 0 |
| HC | 25K | $400 | 100% | 19 | 7.7 / 13.3 | 30.8 / 49.1 | 39.5 / 58.9 |
| DF | 25K | $200 | 100% | 45 | 0 / 0 | 2.7 / 2.0 | 17.3 / 10.1 |
| DF | 25K | $400 | 100% | 27 | 4.5 / 3.5 | 27.4 / 28.5 | 46.8 / 44.3 |
| HC+DF | 25K | $100 | 11% | - | 0 / 0 | 0 / 0 | 0 / 0 |
| HC+DF | 25K | $200 | 56% | 44 | 0 / 0 | 2.5 / 2.1 | 13.5 / 11.6 |
| HC+DF | 25K | $400 | 100% | 13 | 16.7 / 21.4 | 42.6 / 51.1 | 45.9 / 54.0 |
| HC+DF | 50K | $400 | 100% | 33 | 1.0 / 0.7 | 17.0 / 18.0 | 38.9 / 36.3 |

(Full 18 rows in `eval_speed.json`: 2 rules + the mix x 3 sizes x 2 accounts. Reporting only: nothing was picked from them, so
no multiple-testing correction applies.) Read: no size passes a 25K in 7-10 days with better odds than it fails. On its own,
order flow is a slow, thin edge for evals. Its value is as an extra 1-2 trades a week on quiet days, not as the eval engine.

Disclosure: before writing DESIGN.md I looked at the 53 days' HC/DF stop sizes vs $100/$200/$300/$400 (a size feature, no
outcome chosen from it).

## Files
`engine/of_hc.py` (new), `engine/poseidon_eval.py` (new), `engine/of_lane.py` (hd_step, set_hd, --hd), `engine/ops_checks.py`
(of_lane_seed), `engine/of_grad.py` (lane A gate skips rule rows; hd_sim, g10_gate), `engine/live.py` (hook, lock release,
kill), `engine/multi_account.py` (sharers). Tests: `tests/test_of_hc.py` 9/9, `tests/test_of_lane_hd.py` 11/11,
`tests/test_poseidon_eval.py` 30/30, registered in run_area (pc + nq). Decide card: `DECIDE_CARD.json` (the lead adds it).

## Rehearsal through the real live bot (`tests/test_poseidon_live.py`, 5/5, ~7 min)
The real LiveBot ran 8 replayed 2026 days: the 50K on LIT, plus the 25K #2 with its LIT lane and POSEIDON switched on (harness
block, $400), on a fake NinjaTrader with a planted HC-shaped signal at 10:25.
- 2 trades routed and closed at 15:55: +$364 and -$140.
- 6 refused, each with a plain reason: 5 x "quiet days only: LIT already traded", 1 x "size 0: $342 > 40% of a $523 room".
- LIT and POSEIDON never held the 25K at the same time. POSEIDON never held the opposite side of the 50K's LIT. Both closes
  were booked in the 25K's shared book. No poll errors.

The rehearsal also caught a bug, now fixed and tested: a signal could be read BEFORE its bar closed (01:52 on a replayed day).

## Red team notes for the lead
- **Priority LIT > ATLAS > POSEIDON.** A self red-team found a real bug: without `yield_to_lit`, a LIT entry on the 25K #2 would
  have waited on POSEIDON's position until LIT's deadline and then been skipped. Fixed and tested. POSEIDON is now closed at
  market FIRST in four cases:
  - LIT enters its account (`multi_account.sharers` -> `yield_to_lit`, any side)
  - LIT enters the other side on any account (`live._hedge_clear`)
  - ATLAS enters (`account_b._c_yield`: its own account any side, another account the other side)
  - `multi_account.others_opposite` lists it as a holder (`prov`)

  Not wired: BLITZ and fleet followers (both off today). POSEIDON's own entry already refuses when any account holds the
  other side.
- POSEIDON gets its signal from the Sim lane's runner. Sim lane OFF (or `hd_on` false) = no signal = the eval lane never trades.
- `live.py` is touched in 3 places, all no-ops while OFF: the tick hook is gated on `self.poseidon` or the switch file existing;
  the lock-release list and the kill loop iterate an empty dict.
- `multi_account.sharers` appends POSEIDON only when `bot.poseidon` has this account's id.
- POSEIDON on a real account needs the account's own arming (it reuses that account's adapter config), the switch file with
  the typed phrase, and `NINJATRADER_LIVE=1`, exactly like LIT on that account.
- Not done: no end-to-end replay through the real LiveBot with a POSEIDON trade (the combo_25k-style harness). The lane is
  tested on fakes. Recommend the lead runs `tests.test_combo_25k` (nq) once as a regression check before landing.

## Test counts (this branch)
- New suites: test_of_hc 9/9, test_of_lane_hd 11/11, test_poseidon_eval 36/36, test_poseidon_live 5/5 (real LiveBot, 8 days).
- Existing suites, all green: smoke 11/11, of_lane 45/45, of_lane_ready 30/30, of_lane_ready_rt 34/34, of_daycap, oflane_kill 9/9,
  of_grad 66/66, ops, ops2 44/44, ops2_rt, multi_account, hedge_unconfirmed_close, combo25_rt, rapid 61/61, lit25 28/28,
  account_b_local.
- Already red on base `pc` (the same result on an untouched checkout of pc; not from this branch):
  - combo_50k 54/56 (ATLAS qty 3 vs 2 at 02:30 / 11:20, segment 2026-09-02)
  - module_map (8 untagged engine modules from other work)
- Installed `fastapi` in this container: it is in requirements.txt, and multi_account and ops need it.
