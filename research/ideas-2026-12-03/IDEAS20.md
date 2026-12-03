# 15 new ideas, 2026-12-03 (owner: "find additionally 15 to 20 more things we haven't touched")

Research and planning only. Nothing here changes a live account, a live config or a strategy.
Every code claim was checked against `origin/pc` 176d42894 (file:line given). Before writing, these were read so nothing
repeats: research/findings/LEDGER.md, research/handoff/2026-11-20/TOP25_IDEAS.txt, research/handoff/2026-11-20/moneyideas/REPORT.md,
research/night-2026-11-30/scout/IDEAS.md, docs/TESTED_AND_REJECTED.md (all 557 lines), research/fleetplan-2026-12-02/RESULT.md, STATE.md, docs/FAILOVER.md.

**The honest headline.** New edge (entry filters, exits, new strategies) is nearly used up: more than 300 ideas have been tested and
rejected, and only 2 untested market studies are left below, both long shots. This round found its money in **costs, owner
behaviour and failure modes**: things nobody measured, small bugs in date tables, and safety gaps that 6 accounts make bigger.
About 30 more candidates were checked and dropped because they already exist (list at the end).

## Ranked by $ impact (expected value, plain reasoning in each card)

| # | Idea | Area | $ a month (estimate) | Effort | Owner yes/no? | Cloud helper tonight? |
|---|---|---|---|---|---|---|
| 1 | Hand-close scorecard: your closes vs the bot's own exit | money / phone | could be -$500 to +$500 (unknown sign) | S | no (just shows it) | **YES (build tonight)** |
| 2 | Send 10+ micros as 1 NQ mini (cheaper fees) | money / costs | +$40-150, sure-ish | M | **yes** (live change) | proof only tonight |
| 3 | Two-PC lock: an old PC that comes back can't trade the same accounts | risk | +$20-80 expected (stops a $1,000-3,000 loss per account) | M | no | branch + red team, not tonight |
| 4 | ntfy room with 6 accounts (2 Rapids tonight) | risk / ops | +$20-100 | S | no | measure after the 8 PM add |
| 5 | DOL map at the entry: skip setups whose target is unlikely to be hit | edge | +$15-45 expected (about 15% chance x $100-300) | M | yes if it passes | research yes |
| 6 | GitHub token expiry warning 30 / 7 days ahead | ops | +$10-50 | S | no | **YES (build tonight)** |
| 7 | Weekly backup restore test + "recovery code saved?" | risk | +$10-40 | S | one tap (confirm code saved) | branch yes |
| 8 | One holiday calendar for the whole bot (3 copies disagree; 2027 wrong) | risk / money dates | $0-30 direct, right payout dates | S | no | **YES (build tonight)** |
| 9 | Phone: "money at risk right now" across all open trades | phone | indirect (fewer panic closes, see #1) | S | no | **YES (build tonight)** |
| 10 | Tonight's Rapid checkout: same DLL version as Rapid #1 + a per-account DLL setting | money / ops | $0 if same version; protects the sizing model | S | **yes, at checkout** | doc line tonight |
| 11 | NinjaTrader version-change alarm + self-test | risk | +$5-30 | S | no | branch yes |
| 12 | Cloud helpers: sparse worktrees + prune (disk was 98% full tonight) | ops / usage | saves failed helper runs (usage $) | S | no | **YES (build tonight)** |
| 13 | Payout-to-bank truth: measure real days, replace the 4-day guess | money | $0-20 (right dates for buys / taxes) | S | no | after the first payout |
| 14 | Research books cache refreshed nightly (stale since Nov 20) | research ops | protects decisions (no direct $) | S | no | yes |
| 15 | Treasury auction afternoons (10y / 20y / 30y, 13:00 ET) for LIT / ATLAS | edge | about +$5 expected (about 10% chance x $0-100) | S-M | yes if it passes | research yes |

**Top 5 to build tonight (all SAFE: site, docs, research, tests, or read-only PC checks on a branch):** #1 hand-close scorecard,
#6 token expiry warning, #8 one holiday calendar, #9 money-at-risk card, #12 sparse helper worktrees.
The best bot-code idea (#3, two-PC lock) touches arming, so it goes to the next red-team wave, after hours, not tonight.

---

## 1. Hand-close scorecard: your closes vs what the bot would have done
- **What:** every trade you closed by hand (NinjaTrader's Close button, flatten, phone) gets a line: what you got, what the bot's own
  stop / target / 15:55 flat would have paid on the same bars, and the difference. A running total on the phone ("your hand
  closes so far: +$X vs the bot"). Uses futures bars only (data/ NQ 1m/5m, NinjaTrader bars from pc-data).
- **Why $:** you close often (11-30: all open trades, about +$900 / +$180 / +$180; 12-01: +$662 / +$333 / +$335, STATE.md). The research
  says LIT's money is in the 5-8R runners (learned-exit study 2026-12-01, far targets kept in 4 studies). If early closes cut those,
  it could cost hundreds a month; if your closes dodge reversals, they earn money. Nobody has measured either. The number decides the
  tp_alert question with facts, not feelings.
- **Checked:** no counterfactual for hand closes anywhere (`git grep` for hand-close + "would have" finds only tools/build_replay.py,
  which scores skipped *setups*, and tools/atlas_health.py). engine/hand_truth.py books the real $ of a hand close but not the alternative.
- **Effort:** S (one tool + one card). **Proof:** replay rules = the backtest's own exits (engine/lit.py / engine/second.py); show n and
  say "too few" under 10. **Owner yes/no:** none (it only shows). **Tonight:** yes, research tool + phone card; no bot change.

## 2. Send 10+ micros as one NQ mini (MFFU fee $4.68 vs $19.00 for 10 MNQ)
- **What:** the NinjaTrader adapter already supports `nt_contract: "auto"` (10 or more micros go as NQ minis), but the default is
  `"micro"` (engine/ninjatrader.py:946-947) and **no live config sets it** (`git grep nt_contract`: only the two Sim practice lanes,
  both "micro"). Every live account pays $1.90 per micro, so 10 micros cost $19.00 a round trip vs $4.68 for 1 NQ
  (research/lit/mffu_rules.json limits comm_rt_mini 4.68).
- **Why $ (measured on research/anatomy trades, LIT size):** trades of 10+ micros save $14.32 per 10 micros. LIT: 14 of 80 trades in
  2026 H1 (+$53 a month), 3 of 40 in Jul-Nov (+$17), 139 of 511 in 2021-25 (+$55). ATLAS: +$9-39 a month. Fleet of 6-7 lanes: about
  **+$40-150 a month**, pure cost, no strategy change. Bigger when LIT sizes up on the 50K.
- **Stale doc:** ninjatrader/SETUP.md:415 says auto routing is "as the backtest's commission model does"; the backtests now charge
  $1.90 a micro (engine/sizing.py:40 LIVE_COMM, engine/firms.py:51), so live = backtest today and the switch is a pure saving.
- **Risk / proof:** two instruments per trade (two brackets). Every guard that reads positions (hand close, nt_money, hedge guard,
  roll, flatten) must handle NQ + MNQ together. Proof = `python -m engine.ninjatrader --selftest` (it has an auto case, line 4306),
  a Sim101 drill with 12 micros (entry, both brackets, modify, flatten), then red team. Check the real NQ mini fee on one statement.
- **Effort:** M. **Owner yes/no:** YES (live order path). **Tonight:** proof script + Sim plan only.

## 3. Two-PC lock: an old PC that wakes up can never trade the same accounts
- **What:** before arming or sending an entry, the bot reads the `heartbeat` branch; if another computer (heartbeat "host",
  engine/heartbeat.py:819) reported "running" in the last 20 minutes, it refuses to arm and posts one line.
- **Why $:** the only order lock is a file on the PC's own disk (engine/ninjatrader.py:1049 `_acquire_lock`; docs/FAILOVER.md point 3:
  "A second PC never sees it"). MOVE_BOT.bat retires the old PC by procedure, but RESTORE_NEW_PC.bat (dead-PC case) does not, and the
  "dead" PC has auto-resume ON: if it boots later, both PCs trade every account. Double size or one bot's stop closing the other's
  position can end an eval ($1,000-3,000 each, up to 6 accounts). Rare, so about +$20-80 a month expected.
- **Effort:** M. **Proof:** fake heartbeat tests + red team (it touches arming). **Owner yes/no:** no. **Tonight:** no (next red-team wave).

## 4. ntfy room with 6 accounts
- **What:** after tonight's 2 Rapid adds, count the PC's ntfy posts per UTC day and bytes per status post for 2 sessions; if posts pass
  ~200 a day or the core post splits, move the chart/bars posts to the git heartbeat (which already carries bars).
- **Why $:** the free cap is 250 a day and "the status posts use ~210" (tools/pc_report.py:1411); the status post must stay under 3,800 B
  (line 69). Six accounts mean more money events and a bigger post. A capped day = false "PC SILENT", stale board, lost alarms (11-20: cap hit at
  09:45 ET; 11-27: answer channel silent, cause not proven). About +$20-100 a month in alarms kept.
- **Effort:** S (measure), S-M (move). **Owner yes/no:** no. **Tonight:** measure after the 8 PM add, from the PC post counters.

## 5. DOL map at the entry (research)
- **What:** at each LIT / ATLAS entry, ask the walk-forward draw model (engine/dol_map.py, OOS AUC 0.83) "chance the TARGET price is
  touched before the stop". Skip, or halve, the lowest band.
- **Why $:** the DOL engine was tested for exits (60 variants) and targets (50 variants), both NO. It was never tested as an entry filter
  (TESTED_AND_REJECTED lines 32-34 cover exits / targets only). Honest prior: about 15%, because meta-label filters failed before
  (edge hunt lane D). If it works, +$100-300 a month, mostly fewer eval deaths.
- **Proof:** the strategy-test protocol: pick on 2026 Jan-Jun, check Jul-Oct, 2021-25 not worse, 2-4 trades a week, costs in, placebo.
  Read research/edge-context-2026-12-02/DESIGN.md first so no rule there is repeated. **Owner yes/no:** only if it passes. **Tonight:** research yes.

## 6. GitHub token expiry warning
- **What:** once a week the PC asks GitHub when its saved token expires (GitHub's API answers with the expiry date) and puts "token ends
  in N days" on the Updates spot at 30 and 7 days; a refused token = a red line at once.
- **Why $:** the repo is going private; the PC's hourly update and the phone remote then depend on that token (engine/gh_auth.py) or a
  Git Credential Manager sign-in. docs/GO_PRIVATE.md:39 only says "put a reminder in your calendar". If both expire, updates stop
  silently; a held-back update already kept fixes off the PC for days once (STATE: blocked from Nov 24). +$10-50 a month expected.
- **Checked:** no expiry tracking in engine/gh_auth.py or engine/autoupdate.py (only refuse-and-retry, gh_auth.py:17).
- **Effort:** S. **Owner yes/no:** no. **Tonight:** yes (read-only check, branch, never prints the token).

## 7. Weekly backup restore test
- **What:** after the weekly encrypted backup (engine/pc_backup.py `make`, line 204), restore it into a temp folder with the PC's own key,
  check every SHA-256, delete the temp folder, report "backup OK, restorable". Ask the owner once: "recovery code saved? yes".
- **Why $:** the backup has never been test-restored by itself (pc_backup has make / list / show-key / restore only). Without the code the
  backup is useless (the module says so). A dead SSD without a working backup = days offline and floors / anchors rebuilt by hand.
  +$10-40 a month expected. **Effort:** S. **Owner yes/no:** one tap. **Tonight:** branch yes (temp folder only, sandbox test).

## 8. One holiday calendar for the whole bot
- **What:** engine/cme_calendar.py is the proven calendar, but 3 other modules keep their own lists and they are wrong:
  - engine/payout_plan.py:40 `CLOSED` counts 2027-01-18 (MLK), 02-15, 05-31, 06-18, 07-05, 09-06 and 11-25 as full closures; they are
    13:00 early closes (cme_calendar.py:29). It lists Good Friday 2027 as **04-02**; Easter 2027 is Mar 28, so Good Friday is **Mar 26**.
    It also has Thanksgiving 2026-11-26 as closed (it traded to 13:00).
  - engine/payout_engine.py:31 `CME_CLOSED` also has 2026-11-26 as closed and ends at 2027-03-26.
  - engine/tickrec.py:756 misses 2027-03-26, so the tick-gap counter will call Good Friday "missing data".
- **Why $:** payout dates, pass dates and "add_trading_days" are off by up to 7 sessions in 2027; those dates feed buy timing and tax
  timing. $0-30 direct, but wrong dates on the phone. Fix: all three call `cme_calendar.full_closure()`.
- Also: cme_calendar.py:32 says Dec 31 full day / Jan 1 closed are "not yet CME-confirmed"; re-check around Dec 15 (CME posts hours ~2
  weeks ahead). **Effort:** S. **Owner yes/no:** no. **Tonight:** yes (no order path; add a test that the 3 lists equal cme_calendar).

## 9. Phone: "money at risk right now"
- **What:** one line on the NQ home: the sum of $ to the stop of every open trade across all accounts, next to the combined room
  ("$1,240 at risk now, 21% of today's room").
- **Why $:** per-trade risk is shown (tools/web_public/brain.js:59), but no fleet total was found. With 6 accounts taking the same signal,
  the real stake is 4-6 times one card. Seeing the full number calmly is the antidote to the panic closes measured in #1.
- **Effort:** S (data is in the status post / board). **Owner yes/no:** no. **Tonight:** yes (site only; not the files helpers may not edit).

## 10. Tonight's Rapid checkout: DLL version
- **What:** buy the same "with daily loss limit" version as Rapid #1. Later: a per-account `mffu_dll` value instead of one plan constant.
- **Why:** engine/rapid.py:95 sets `mffu_dll: 500` for the whole Rapid plan ("owner bought WITH MFFU's daily loss limit $500"). A
  no-DLL Rapid would still be sized as if MFFU pauses the day at -$500 (safe, but the model and pass dates would be off).
- **Effort:** S. **Owner yes/no:** YES at checkout (pick the DLL version). **Tonight:** one line in the add-account steps.

## 11. NinjaTrader version-change alarm
- **What:** record NinjaTrader's version in the PC post; when it changes (NT updates itself), run `python -m engine.ninjatrader --selftest`
  on Sim before the next arm and show one line.
- **Why $:** the bot talks to NinjaTrader through files (ATI); an NT update can change behaviour with no code change on our side. No
  version tracking exists (`git grep` finds none). +$5-30 a month expected. **Effort:** S. **Owner yes/no:** no. **Tonight:** branch yes.

## 12. Cloud helpers: sparse worktrees and pruning
- **What:** helpers create their worktree with `--no-checkout` + sparse checkout of only the folders they touch, and the lead prunes
  finished worktrees. Put it in the helper brief.
- **Why $:** tonight this helper's normal worktree failed: "No space left on device" (disk 98% full, 923 MB free, each full worktree
  ~1.3 GB, 7 worktrees live). Failed helpers waste usage and leave half-written branches. **Effort:** S. **Tonight:** yes (docs / skill).

## 13. Payout-to-bank truth
- **What:** record each real payout (request time, approved, money in the bank, method Rise / ACH, fee) and replace the guess
  `BANK_DAYS = 4  # ESTIMATE` (engine/payout_plan.py:39) with the measured median.
- **Why $:** payout dates drive the next eval buy (fleet plan K) and the December-vs-January tax choice. $0-20 a month. The first real
  payout (ATLAS funded, ~Dec 21-28) gives the first number. **Effort:** S. **Owner yes/no:** no (one "money landed" tap at most).

## 14. Research books cache refreshed nightly
- **What:** run `python tools/factory/books.py` in the nightly job so factory tests use current strategy books.
- **Why:** research/factory/_books.json ends 2026-11-20 (checked: newest date in the file) and nothing rebuilds it (`git grep` in
  tools/learn_night.py finds no books step). Every new factory test misses the newest 2 weeks of the Jul-Nov check half.
  **Effort:** S (needs numba). **Tonight:** yes.

## 15. Treasury auction afternoons (research, long shot)
- **What:** tag LIT / ATLAS trades open across a 10y / 20y / 30y Treasury auction (13:00 ET) and compare.
- **Why $:** not in TESTED_AND_REJECTED (0 mentions); OPEX, month-end, FOMC, CPI, jobs are all done. Few trades are open at 13:00, so
  expect "too few" or NO (about 10%). tools/news_hub.py:12 already fetches upcoming auctions from TreasuryDirect (free); past dates for the test come from the same source.
  **Proof:** the usual protocol. **Effort:** S-M. **Tonight:** research yes.

---

## Checked and dropped (already built or tested; do not re-propose)
- Yahoo as a live fallback: off by default (`no_yahoo`, engine/live.py:415 / 653-671); VIX band comes from CBOE (engine/pcbars.py:16).
- Runaway entries: hard cap 8 entries a day per account (engine/ninjatrader.py:107, 1718). Stale order files: swept (line 1453).
- Accounts entering one by one: extra accounts already run in parallel threads (engine/multi_account.py:1682).
- Status over git when ntfy fails: the `heartbeat` branch already carries status + bars (engine/heartbeat.py).
- Rapid live-move (~$7,000 paid / $10,000 day): guarded (engine/fleet_mgr.py:47, engine/payout_autopilot.py:48).
- Different strategy per Rapid to cut correlation: tested (research/writeups/rapid-levers-2026-11-16.md, lever 1).
- Swept level age / touches: already features (research/anatomy s_lvl_age_h, s_lvl_touches). OPEX / month-end / holidays: tested.
- Tier-1 news windows on Rapid funded: built (engine/news_official.py, engine/multi_account.py:444).
- Windows Update / reboot / auto-sign-in: covered (docs/HANDS_FREE.md, engine/ops_checks.py:552).
- Taxes (QBI, Solo 401k, HSA, estimates, home office): covered in tools/money and docs (29-700 file hits each).
- Daily "results" message on a no-trade day: it already says "No trades today" (engine/alert_bus.py:264), so a quiet Telegram is still a heartbeat.

## Still unbuilt from TOP25 (2026-11-20), for the lead, not counted above
#22 overfit audit / sealed lockbox (no tools/research/overfit_audit.py, no LOCK_DATE), #15 earnings calendar (no earnings_cal.py),
#13 NinjaTrader keeper (no engine/nt_keeper.py; self_heal.fix_nt only opens NT), #17 reboot_ready() (not in engine/ops_checks.py).
