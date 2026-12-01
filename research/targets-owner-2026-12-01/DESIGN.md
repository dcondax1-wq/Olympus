# Owner targets: fixed full exits + two owner-style locks (LIT + the 3 ATLAS members)
PRE-REGISTERED 2026-12-01, committed BEFORE any variant number was computed. Research only, paper. Nothing live changes.

## Why
Owner, 2 days in a row ("you need to get your targets right"):
- 11-30 ATLAS MACD short 02:10 at 27,127, stop 27,166.75, ran ~+6R, came back to the full stop.
- 12-01 ATLAS long 03:00 at 27,176.25, stop 27,112.50, target 27,456.50 (4.4R); he closed ~+2.6R ~06:00, then it reversed.
Both days are after the last bar in data/ (NQ1! 5m/1m end 2026-11-27 13:10 ET): they are described from the owner's numbers,
not simulated.

## Checked first (docs/TESTED_AND_REJECTED.md) - NOT repeated
- ATLAS MACD BE+1.25 at +1/+1.5/+2/+3R, lock +1R once +3R, BE on a 5m close through EMA20 after +2R (macd-be-2026-11-30).
- ATLAS EMA/SR: half off at +2R + runner, 60-min time stop, prior-day / session-pool / 0.3 ATR targets, giveback +4R -> +1.5R
  (night-2026-11-30/exits-atlas). ATLAS funded half off at 0.75/1/1.5R (2026-10-31). ATLAS structure trails (2026-10-29).
- LIT: partials, time stops, ADR/VWAP/noon exits, afternoon 3R cap (WATCH), locks/trails/givebacks, BE variants, bank 3-12R
  (a CAP on the VIX target, 2026-10-30), tighter stops x 2R/3R (2026-11-24).
New here: a FIXED full exit at exactly X R (replaces the live target in both directions: nearer when the VIX band is far,
farther when it is near), never run on the live stops for any member on 2026-11 data; a +1.5R lock at +3R (EMA E6 was
+4R -> +1.5R, MACD was +1R at +3R); a full EXIT (not BE) on the first 5m close back through the 5m EMA20 after +2.5R.
The LIT 3R/4R fixed exits overlap the old bank 3R/4R cap on trades whose VIX band is farther; they are run again because the
owner asked and Jul-Nov 2026 has 7 trades the old test did not see. Counted in Holm like the rest.

## Trades (entries never change)
- ema_lon_vix: tools/second_ema candidates + simulate (live config in second_model.json); research copy with a rule hook.
- macd_sweep: tools/second_md md_cands + sim_x (live config) + greedy; research copy (as macd-be-2026-11-30) with a rule hook.
- sr_nyreclaim: tools/second_sr.run_key + _walk (live combo: 2R, no BE, 15-min check); research copy with a rule hook.
- LIT: tools/lit_final live run, re-walked after the fill by a copy of tools/lit_edge.manage (as night exits-lit).
Identity check before any variant: the copy with no rule must equal the live simulator on every trade (reported).
Bars: NQ1! 5m (ATLAS EMA / SR; LIT 2021-25), 1m (MACD exec; LIT 2026). Same-bar: stop first (as live). A stop move decided
in a bar applies from the next bar. All live management stays (EMA BE at +1R to +1.25 pts, LIT BE at +1R, LIT / MACD /
SR 15-minute check, flat times, LIT weekly stop).

## Variants (per bot; ATLAS members and LIT)
- T2 / T25 / T3 / T4: one full target at exactly entry +/- 2 / 2.5 / 3 / 4 R (limit). S/R's live target IS 2R, so S/R T2 =
  live and is not counted.
- L3: once the bar high (long) has reached +3R, the stop goes to entry + 1.5R (stays there; target unchanged).
- X25: once +2.5R has been reached, exit at the next bar's open after the first 5m bar that CLOSES below the 5m EMA20
  (long; above for short). EMA20 = span-20 EWM of NQ1! 5m closes over the continuous series (tools/second_md.ema).
  For 1m-executed trades the check runs on the 1m bar that closes a 5m bar.
- ATLAS-all: the same rule on all three members at once (T2 / T25 / T3 / T4 / L3 / X25; S/R stays 2R under T2).
Count: EMA 6 + MACD 6 + S/R 5 + LIT 6 + ATLAS-all 6 = 29 variants -> Holm over 29.

## Costs (engine/costs.py)
ATLAS: $1.90 a micro, entry 12 ticks worse than the model (sims book 1), stop / lock / EMA20 / cut / flat exits 10 ticks
worse; targets are limits. LIT: $1.90, +1 tick entry, +1 tick on every non-target exit (as night exits-lit).
Stress: +1 more tick entry and +1 on every exit.

## Spans
PICK = 2026-01-01..06-30. CHECK = 2026-07-01..11-27 and 2021-11..2025-12 (LIT history from 2021-11-08, 5m-managed).

## Numbers per variant and span
1. Member at a fixed size (ATLAS $500 risk a trade, integer micros; LIT the live lit.qty_for size + weekly stop):
   trades/week, win %, PF, net $, $/month, max DD $; same under stress.
2. ATLAS combined on the Builder 25K (tools/atlas.score: account_b need sizing, max 2 a day, soft daily loss, funded safe
   rule, LIT no-hedge from the cached live LIT units): 2-week pass / fail+stuck %, median sessions to pass, eval-path
   $/month; FUNDED 25K: % paid within 63 sessions, median sessions to the first payout (first payout needs $1,350 profit:
   $1,100 buffer + $250 minimum), $ paid in 3 months.
3. LIT on the Zlarior Builder 50K at the owner's sizing (two_week room_f 0.4 kept to session 80, then safe_eval;
   tools/lit_edge.eval_path): eval-path net $, 2-week pass / fail %, median sessions to pass (2026 only).

## Live-era evidence (descriptive, no test)
Every LIT / EMA / MACD / S/R backtest-twin trade from 2026-09-01 to the last bar: MFE in R before the exit, exit kind, R.
Counts that reached +2 / +2.5 / +3 / +4R and ended at the stop or <= +0.5R; what those gave back (R and $ at $500 / LIT size)
vs what the trades that ran past that level to the far target added above it. Same table for all of 2026 and 2021-25.
(data/lit_journal.jsonl holds only backtest rows; no live fill log with MFE exists in the repo, so the twin is the record.)

## Statistics
Per variant: daily $ difference vs live (fixed size), sessions of both CHECK spans pooled, one-sided paired sign-flip
permutation (10,000, seed 7); Holm over the 29.

## Pick and PASS rule (fixed now)
Per bot (EMA, MACD, S/R, LIT, ATLAS-all) the PICK = the variant with the highest Jan-Jun net $ that beats live in Jan-Jun.
Only a pick can PASS. PASS needs ALL:
- fixed-size net $ above live in Jan-Jun AND Jul-Nov 2026, and 2021-25 not below live; the same under stress;
- Holm p < 0.05;
- ATLAS (member or all): combined 25K 2-week pass not down > 2 points and fail+stuck not up > 2 points in either 2026 half;
- LIT: 50K eval-path net above live in both 2026 halves and 2-week fail % not up;
- trades/week unchanged (2-4 rule as live).
Gates met but Holm >= 0.05 -> WATCH. Otherwise NO. A PASS gives the owner a yes/no card (bot, rule, $/month change, payout
speed change); nothing goes live without his yes.
