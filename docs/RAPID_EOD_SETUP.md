# Rapid EOD 25K / 50K: 3 steps

Zlarior (LIT) and ATLAS trade the Rapid together, one trade at a time. Nothing trades until step 2.
Three Rapid slots (engine/rapid.py SLOTS; today two are used, both 25K): a Rapid bought now lands in the first free slot by itself
and the window says which one, e.g. `(Rapid #3)`. All three full = remove one first. Phone version: research/handoff/2026-11-28/rapid50/STEPS.md.
Checked end to end on a test PC 2026-11-20 (night-rapidready); re-read against today's code 2026-11-28.

## 1. Add it (1 minute)

Copy the account Name from NinjaTrader (Accounts tab). Double-click **ADD_ACCOUNT.bat**, type **3** (Rapid EOD 50K) or **5** (Rapid EOD 25K), paste the Name. Easiest: on the PC open **http://localhost:8766/add-account/**, pick the Rapid EOD plan, type or tap the Name, type I ACCEPT LIVE RISK, press **Add + start trading** (one press: adds it, waits for flat, re-arms, trades). Works the same on the phone over your Tailscale link + `/add-account/`.

Good, 50K (the one to buy): the window says
`[OK] Rapid EOD 50K (Rapid #2) = <Name> (LIT + ATLAS), eval from <date>, NOT armed.` and
`Rapid EOD 50K: target +$3,000, floor $2,000 below the best close, max 30 micros, a winning day <= $855 (30% rule), ATLAS <= $500 a trade`.
Good, 25K: `[OK] Rapid EOD 25K = <Name> ... NOT armed` and `target +$1,500, floor $1,000 ..., max 20 micros, a winning day <= $427, ATLAS <= $250`.

Stop and tell Claude if the size is not the one you bought, or it says **[NOT ADDED]**, **all 3 Rapid slots are taken** or
**CHECK THE NAME** (then copy the Name again). Nothing changed.

(No .bat? PowerShell in the bot folder: `python -X utf8 -m engine.accounts add --plan rapideod --name "PASTE-NAME"` = 50K;
`--plan rapideod25` = 25K.)

## 2. START BOT

Bot running? Wait until it is flat, then STOP BOT. Double-click START BOT.

At **3/4 Real money** it lists every account the phrase arms. Check this line is there:
`Zlarior + ATLAS ->  Rapid EOD 25K  <Name>`. Then type `I ACCEPT LIVE RISK` yourself.

It then says `Rapid EOD 50K (LIT + ATLAS): armed <Name>` (the 25K line stays too), and the launch checklist at the end shows
`[OK] Rapid EOD 50K (LIT + ATLAS): ... both lanes running, armed`. A `..` on that line: send Claude a photo.
The same phrase also turns the 7-day keep-alive ON for every account it arms (one line "Keep-alive ON for: ..."; engine/keepalive.py
start_consent), unless you ran tools/bat/KEEPALIVE_OFF.bat (TRADE_HOME.bat, menu k) before. No separate KEEPALIVE_ON step for the new account.

## 3. Check it

```
python -X utf8 -m engine.rapid --status
```

Good: `Rapid EOD 50K eval <Name>: balance $50,000 (target $53,000), 0 of 4 days, best day $0; ARMED`
(25K: `$25,000 (target $26,500)`). Two Rapids armed: it prints both.

## MFFU's rules vs the bot (25K; MFFU help center + plan page, read 2026-11-19)

| Rule | MFFU Rapid EOD 25K | The bot |
|---|---|---|
| Price | $162, **$97.20** with CLUB | - |
| Pass | +$1,500, at least 4 trading days | stops new trades at +$1,500 |
| Best day | no day over 30% of the profit ($450) | keeps a winning day under $427 (LIT + ATLAS together) |
| Max loss | $1,000 below the best end-of-day balance, stops at $25,100 | sizes every trade to fit the room |
| Size | 2 minis / 20 micros | max 20 micros, never 2 trades at once |
| Daily loss | none | stops for the day at -$500 |
| Flat | by 4:10 PM ET | flat 3:55 PM ET; 5 min before a holiday halt |
| News | allowed in the eval; funded: none 2 min before / after CPI, jobs, Fed | funded: flat 3 min before, back 2.5 min after |
| Inactivity | 7 days without a filled trade: MFFU can close it (a breach; funded: profits lost) | warns you on the phone the session before the last safe day and on it; the keep-alive trade (engine/keepalive.py) places 1 MNQ itself, ON for every account the START phrase arms (OFF only if you ran tools/bat/KEEPALIVE_OFF.bat) |
| Other accounts | no long + short at the same time | never opposite your 50K / 25K accounts |
| Payout (funded) | after $1,100 profit, $500 min, $250 profit between payouts, 90% | tells you when: what is above $26,600, from $500 |

ATLAS on the 25K risks at most $187.50 a trade in the eval since Dec 23 (your yes; $250 before, and still $250 once funded).
50K: $3,000 / $2,000 floor / 3 minis (30 micros) / day under $855 / ATLAS <= $500 / payouts above $53,100; price $165 (CLUB).
(Bot sizes to 30 micros, so the 50K's MFFU limit of 3 minis is never hit.)

Missed-trade alarms: if LIT or ATLAS has a signal on a Rapid and no order goes out, the PC pushes a "MISSED" line to the phone that
names the hold reason (tools/trade_watch.py + engine/account_b.py held reasons, landed 2026-11-27); a silent PC shows STALE on the Board.

Expected (Eval economics page nq/roi.html, 6 months, a Rapid EOD 50K at $165, not a promise):
2026 Jul-Oct-like: eval passes 91% in about 23 sessions, first payout about 2.2 months, +$13,100 after fees (about $54 per $1 of fees);
2026 Jan-Jun-like: +$29,035; 2021-25 mix: -$607; 2025-like: -$303 (passes only 14%, 75% blow). Buy only while LIT trades like 2026.

## If something looks wrong

- MFFU shows the target reached but no pass (a day was over 30%): tell Claude (the bot stops at the target).
- The Board shows "Rapid EOD 25K | planned": the PC has not reported it yet (it does every 15 min after START BOT).

## Later

- Passed: MFFU gives a funded Name. Paste
  `python -X utf8 -m engine.rapid --to-funded --account "FUNDED-NAME" --start YYYY-MM-DD`, then START BOT + the phrase
  (it keeps that plan's rules; the 2nd Rapid: add `--slot 2`).
- After MFFU pays you: `python -X utf8 -m engine.rapid --payout YYYY-MM-DD=AMOUNT`
- Turn it off: `python -X utf8 -m engine.rapid --off`

Details for Claude: `engine/rapid.py` (PLANS: the 25K and 50K numbers), `engine/multi_account.py` presets
`mffu_rapid_eod_25k` / `_50k`, tests `python -X utf8 -m tests.test_rapid` and `python -X utf8 -m tests.test_rapid25`,
replay `python -X utf8 tools/rehearse_day.py --rapid` (any `--days`, the newest bars too) and `tools/money/rapid_replay.py`.
