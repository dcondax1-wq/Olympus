# wave1211 botland: red team + integration (4 bot branches on pc)

Branch `day-w1211-botland` = origin/pc (50f3c9b7) + day-w1211-bot-errors (8b1cc276) + day-w1211-shield-shadow (808cc383)
+ day-w1211-of-edge (175f6aa6) + day-w1211-of-live (998df11a). One conflict: `docs/ENGINE_MAP.md` (generated), rebuilt with
`python tools/module_map.py --write`. bot-errors' site commits d4de63d2 / 8b1cc276 merged as no-ops (already on pc).

**Verdict: see `summary.json` (LAND unless a red below says otherwise).**

## Findings

| # | Sev | Where (file:line) | What could go wrong (money) | Fix commit | Test |
|---|---|---|---|---|---|
| 1 | MED | engine/ninjatrader.py:1911-1933 `_never_listed` | A REAL eval/funded account that LE_BarFeed's "Accounts to write" leaves out (a typed subset is a documented setup, ninjatrader/SETUP.md:200) was refused after 24 h: LIT/ATLAS would silently stop trading that account (alert only). | 3c22cbb5: `_ever_traded()` (ninjatrader.py:1935): a fill this adapter saw, or NinjaTrader's own `*_<account>_position.txt` in outgoing = the account exists, never refused. A never-bought slot has neither. | tests/test_exec_failures e9 (fails without the fix, checked), e4-e8 now model the phantom as never filling; 60/60 |
| 2 | MED | .gitignore (no rule for data/poseidon_eval.json) | POSEIDON's owner switch (an account Name) was trackable: a copy committed by any `git add` would reach the PC through the auto-update and ARM a live lane without the typed phrase, and publish the Name in the PUBLIC repo. Same for its signal / book and the Sim seed marker. | c0c191bd: gitignored data/poseidon_eval.json, poseidon_signal.json*, poseidon_state_*.json*, of_lane_seed.json* | tests/test_poseidon_eval g (git check-ignore) |
| 3 | MED | engine/poseidon_eval.py:255 `_harness_on`, :484 sync_and_tick | The start cfg's `"poseidon"` block (meant for test harnesses) armed POSEIDON on ANY bot whose state_path is not the real file, including a tool's bot in the PC's own data/ folder: a cfg key could arm it without the phrase. | d6f912cc: `harness_ok()` (poseidon_eval.py:520): the block counts only for a bot whose state lives outside ROOT/data (temp dirs) | tests/test_poseidon_eval a (fails without the guard, checked: lane z25b created) |
| 4 | LOW | engine/atlas_shield.py:81 | `json.load(open(p))` in the shadow thread: on Windows a held handle makes the bot's own state replace wait (fsutil retries, so no lost save, but needless). | c0c191bd: `with open(...)` | test_atlas_shield (all) |
| 5 | LOW | tests/run_area.py | test_atlas_shield and test_exec_failures were in NO area: the lead's `run_area pc` would never run them. | 89466014: registered (pc, nq) | run_area pc --list |
| 6 | LOW | engine/of_lane.py:394 | HC / DF late refusal said "max 120 s" while the HC / DF limit is 60 s (words only). | 89466014 | of_lane_hd |
| 7 | LOW (design, owner info) | engine/multi_account.py:1211-1232, engine/live.py:3706 | POSEIDON ON: LIT waits for POSEIDON's market close to be CONFIRMED; if NinjaTrader never confirms it within LIT_MAX_LATE_S (90 s, live.py:175) the LIT entry is skipped (HEDGE BLOCKED). Same rule ATLAS / BLITZ already live under; POSEIDON trades only quiet days (no LIT/ATLAS entry yet that day), so the overlap window is small. | not changed (design) | test_poseidon_live c/d |
| 8 | LOW | engine/atlas_shield.py:1654-1661 (account_b) | The shadow also tags an entry that was dropped as never placed (paper log only, no $ effect). | not changed | - |

Added: tests/test_w1211_combo.py (all four branches' report blocks in ONE post: ab.sw + yd + ofl with POSEIDON rows + ofe; every
post <= 3,800 B, core keeps ab.sw + yd, ofe never in the core) 6/6, registered in pc.

## The money questions

**a. Can of_lane_seed switch on / route to a real MFFU account? Can it override an owner OFF?** No.
- It writes only `"account": "Sim102"` (engine/ops_checks.py:1580) and only when BOTH data/of_lane.json and the marker are absent
  (ops_checks.py:1576): an owner OFF (`/oflane off` writes on:false) means the file exists, so it never overrides; a corrupt file also
  exists = never seeded; the marker = never twice; LE_OFLANE_SEED=0 / data/of_lane_seed_off = never.
- The account can later change only through `pick_account` (of_lane.py:206), which returns "Sim102" or FALLBACK "Sim101" (:215), never
  a listed real Name. A missing / stale accounts list = "Sim102" + a note, still Sim.
- Every route re-checks `sim_problem` (of_lane.py:126, :592, :246, :1083) = `is_sim` = `^(Sim|Playback)\d+$`, case-sensitive and
  anchored (ninjatrader.py:85, :501): "MFFU-Sim1", "sim102", "Sim102x" are refused. The runner kick refuses a non-Sim name again
  (ops_checks.py:1631), and the lane's adapter cfg never carries the arming keys, so its own live gate refuses a real account a
  third time. A real broker account cannot be renamed "SimNNN" in NinjaTrader (the Name comes from the connection).
- Seeded on the PC at its first ops tick after the update (ops_checks.py:1795): Sim lane A + HC/DF practice ON, simulation money.

**b. POSEIDON OFF = old behaviour? ON = ever two positions / blocks LIT? Armed by anything but the phrase?**
- OFF (no data/poseidon_eval.json): `bot.poseidon` never exists. live.py:3292 adds one `os.path.exists` per poll; every other touched
  spot iterates `(getattr(self, "poseidon", None) or {})` = empty (live.py:796, :897, :3706; account_b.py:1708; multi_account.py:614,
  :1507). Order flow identical: update_gate (below) and test_lit_live --quick (120/120 identical) confirm.
- ON, one position: POSEIDON enters only when the account is idle (poseidon_eval.py:318 account_busy: its own trade / legs, LIT's
  open_t and NinjaTrader legs, every sharer, a pending LIT entry this poll), only on quiet days (:387), and LIT / ATLAS entering
  close it first (multi_account sharers -> yield_to_lit any side; account_b._c_yield; live._hedge_clear for the opposite side on any
  account). LIT's own "in case" flatten never fires on a shared account (multi_account.py:1284 `_shared_holds`). Rehearsal
  test_poseidon_live: never both held, never hedged (c, d).
- Blocks LIT: only as finding 7 (a close NinjaTrader never confirms within 90 s), the same rule ATLAS / BLITZ have.
- Arming: only `set_on` with the typed phrase (poseidon_eval.py:82-85, input() at :543) writes the switch; read_switch needs on:true
  + a Name (:77). data/poseidon_signal.json is a signal only (read_signal :114: today, 0-75 s after its bar, never arms). Config
  defaults have no switch. Fixed: a start-cfg block (finding 3) and a git-delivered switch file (finding 2). POSEIDON's adapter also
  needs that account's own live arming (the LIT lane's confirm + allowlist + LE_LIVE env) to send anything real.

**c. bot-errors `_never_listed`: can it block a REAL listed account?**
- List read mid-write / unreadable / stale / missing: broker_balance.read not ok -> None (ninjatrader.py:1891); an empty or Sim-only
  list -> `real` empty -> None (:1921-1923). Listed once -> clock cleared (:1896).
- Clock jump back: `now - since` negative -> never blocks; forward: only starts / ends the 24 h grace. State-file reset: the clock
  restarts (more lenient, never stricter).
- The real risk was finding 1 (a real account LE_BarFeed omits): FIXED.
- Alert text: `_push_account()` (ninjatrader.py:1146) = the account label / "...last4", never the full Name (test e6 checks).

**d. shield-shadow can never change an order.** The hook runs AFTER `route(act)` and its result handling (account_b.py:1654-1661,
combo25.py:520-527), wrapped in try/except; `hook` itself catches everything (atlas_shield.py:313-332), copies ~70 bars and tags in a
daemon thread; `tag` catches everything (:309) including a full disk / missing logs dir (makedirs inside the try); the log is trimmed
past 2 MB. Nothing the bot reads comes back. Zero trades: `switch([])` -> line None, n 0 (:108-125); `trade_r` refuses qty < 1 or
risk <= 0 (None, skipped). Garbage input -> None (test_atlas_shield d).

**e. of-edge.** The hook is in `tickrec.autopilot` (tickrec.py:672-677), a DETACHED process started by the 15-minute report
(pc_report.py:2788-2807), not the recorder: tick recording is never slowed. try/except around it; pc_nightly never raises,
LE_OFEDGE=0 = off, trading hours = skipped, bounded (KICK_S 150 s, NIGHT_S 360 s a night, of_edge_night.py:33, :189). Report: "ofe"
<= 90 B (tiny/fit), keys filtered + 120 B cap in full() (pc_report.py:1175-1178), EXT_TAIL (after EXT_LAST): ntfy_budget,
pc_report_sign green; test_w1211_combo c.

**f. All four together.** account_b.py: the shield hook (entry) and POSEIDON in `_c_yield` are separate functions; merged cleanly,
both suites green. pc_report: ab.sw (core) + yd (core) + ofl with HC/DF rows + ofe at once: test_w1211_combo a/b (biggest post
3,766 B <= 3,800). POSEIDON's state files are `poseidon_state_*.json`, not `live_state_*`, so the shield's 40-trade R never mixes
them in. Nothing found that breaks only when combined.

## Checks on the merged head
See summary.json "suites" (counts) and "update_gate".

## Web files changed vs pc (need ?v= bumps by the lead)
- tools/web_public/nq/pchealth_core.js (shield-shadow: one PC-health line for ab.sw)
