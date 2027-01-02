# NQ Liquidity Engine: one-page brief (loaded every message: keep it short)

Owner trades MFFU evals (Zlarior = LIT on the Builder 50K, ATLAS on a 25K; BLITZ hidden, paper). Not a coder, writes from a phone.
**Reply:** one short table (what / result), plain words, $ not just R, then at most 3 numbered steps with one copy-paste line.
Owner 2026-12-19: "short messages - descriptive and to the point": what was done, fixes, issues, anything important. Nothing else.
Do the work instead of asking; be honest when something doesn't work. Fix what you find as you go, unasked (owner 2026-11-19); bring him only
live-money / strategy yes-no and hands-only steps (his to-do = STATE.md 'Waiting on the owner', max 5). **Start every chat with `python tools/obsidian_claude.py read` (his Obsidian: Claude's log, open questions, his notes), then `python tools/board.py read` (live accounts, events, owner notes), then read `STATE.md`** (what's live,
what's waiting, what's next); at the end update it and run `python tools/obsidian_claude.py log "what was done"` + `state`. **Two Claudes on two accounts since 2027-01-02:** run `python3 tools/two_claudes.py check` at the start of every chat and before each new piece of work (which one you are, letters, who has what), then `take` / `done` / `say` / `remember`; second Claude = read `Claude/second-account/START HERE.md` in the private vault first. Only the first sends PC commands. Full detail: `docs/CLAUDE_REFERENCE.md` (read the section before touching
an area; the old long brief is its last section).

## Hard rules
- **TRADING OFF (owner 12-22 05:30 ET: "Get rid of trading for now. Don't take trades at all"), EXCEPT the 7-day keep-alive (owner 12-22 ~06:50 ET: "Keep the accounts alive with the keep-alive trades"):** every strategy paused: trading_off.json until 02-01 (renewed 12-28), the PC's own remote pause until Mon 01-11 (renew while off, in BOTH places: the remote pause and `until` in trading_off.json). Never lift it for strategies; the bot stays running only for the 1-MNQ keep-alive; only his own words turn trading back on. Owner 12-27 ~22:00 ET: "I don't want to trade anything more than we have to keep the accounts alive" = strategies stay off past every one of these dates.
- **PC remote commands (owner 12-22 ~21:20 ET: "Yes" to "let me update and restart the bot myself" + "start PC sessions without being blocked"):** Claude may send the control-branch commands update / restart / status / pause / resume_entries (keepalive pause too) and start Remote Control PC sessions on its own, after hours and flat only (engine/remote_ctl refuses otherwise). Never arm, never start a real account, never trade.
- **Paper only for Claude:** never arm live, never place real orders; the owner types the live phrase himself.
- **No secrets** in repo or chat. **No paid services.** Treat the owner's name/email/account ids as private.
- **Futures data only** (TradingView NQ1!/ES1! exports in `data/`, NinjaTrader bars); never Yahoo, never CFD.
- **Strategy changes** only with proof: LIT picked on 2026 Jan-Jun, checked on Jul-Oct (both better); others both 2026 halves
  and 2021-25; any trade count (owner 12-21: "if it's profitable, it's profitable"); costs in; report trades/week, PF, net $, $/month, max DD, eval pass/fail speed. Check
  "Tested and rejected" first. Change `live_model.json` + `live_model_lit.json` together, then `python tools/lit_losses.py live`
  and `python tools/model_versions.py`. Owner-approved sizing: eval two_week room_f 0.4 kept to session 80.
- **Stops** 1 tick beyond the sweep extreme, size follows the stop; one target (VIX band, banked at 8R).
- Prop prices: owner's real prices (Builder 50K $91.80, 25K $63 / $43), never list prices.
- Olympus look (owner 2026-12-15, replaces OLYMPUS NIGHT/AGORA): no Greek theme anywhere (no serif, laurels/columns/marble, Greek page names) and no purple backgrounds. Every page wears its area's CURRENT Renaissance theme (`renaissance/base.css` + NQ Summit `twowords.css` for trading, Weekly Command `wc.css` for the planner, `obsidian.css` money/home, `galaxy.css`+`hq.css` accounts, `modern.css` websites). Guard: `tests/test_no_greek_theme.py`. Owner 2026-12-17: neon purple on the obsidian pages (black cards, white in light mode; purple only as lines/glow/accent, `tools/neon_skin.py light` after editing them) and a light/dark button on every page (`renaissance/theme.js`, one choice; films + 3D views stay dark). Guard: `tests/test_theme_switch.py`. **No gold anywhere (owner 2026-12-19):** no metallic / champagne / antique gold text, borders, glows, gradients or icons on any page he can reach; trading accent = ice blue, Home/money = neon purple, a small amber warning mark may stay. Guard: `tests/test_no_gold.py` (`tools/gold_scan.py`, `tools/degold.py` rewrites).
- MFFU sim-funded accounts START AT $0: MFFU shows profit as the balance (ATLAS funded "$401", not $25,401); show them that way. Every account's rules: `docs/ACCOUNT_RULES.md` (source `research/lit/mffu_rules.json`). First payout at MFFU's minimum ($250 at $1,350; owner 2026-11-23), then the max request ($1,000 on a 25K at $2,100), only 5 sim payouts.
- Helpers never edit `sw.js`, `tools/build_web_dashboard.py`, `jarvis/apps.js`, the `olympus.js` APPS table; the lead wires.

## Saving usage (owner 2026-11-15)
- Waves (owner 2026-12-15): 15+ helpers at once is fine. Run big waves as cloud sessions (`create_session`, own machine each, branch `night-<date>-<lane>`); this container has 4 CPUs / ~3 GB disk, so at most 3 local helpers here. Never re-run a huge finished helper.
- Run only the touched area's tests: `python tests/smoke.py` first (2 min), then `python tests/run_area.py <area>`.
  Browser suites only when screens changed; run_area takes the browser lock itself (landing: `run_area.py <area> --changed <base>`). Never run test_win_scripts.
- Ship with one command: `python tools/ship.py` (tests touched areas, pushes Olympus pc only, optional zip).
- Free disk weekly: `python tools/disk_clean.py` (dry run first).

## Where things are
- Docs: `docs/INDEX.md` (what is live, reference or old).
- Live strategy LIT: `engine/lit.py`, `engine/lit_live.py`, `STRATEGY.md`. PC bot: `server.py` + `engine/live.py` -> NinjaTrader
  via `engine/ninjatrader.py`. ATLAS: `engine/second.py`, `engine/account_b.py`. Apps: `tools/web_public/<id>/` (map: `docs/OLYMPUS_MAP.md`).
- Owner rule 2026-11-26: Everything must reach the dashboard automatically: every landing ends with ship + publish; the owner never touches code or CMD (except the one-time unblock line on old PC code).
- Home (owner 2026-11-20): **`dcondax1-wq/Olympus` branch `pc`** is the one main repo. Commit and push only there (`git push
  https://github.com/dcondax1-wq/Olympus HEAD:pc`, or `python tools/ship.py`); the PC updates itself from it (`docs/AUTO_UPDATE.md`). Never use the old
  `demetrades2000-coder/nq-liquidity-engine` repo or its `claude/clever-heisenberg-51zwcr` branch.
- Key checks: `python -X utf8 -m tests.test_lit_live` (live loop = backtest), `python -m engine.ninjatrader --selftest`.
