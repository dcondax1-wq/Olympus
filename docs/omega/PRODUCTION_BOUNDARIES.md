# Project Omega: production boundaries

What Omega work may and may not touch. The goal: research and display can grow fast while the trading path stays exactly as proven. Rules come from CLAUDE.md
and [../CLAUDE_REFERENCE.md](../CLAUDE_REFERENCE.md); this page only applies them to Omega. If this page and CLAUDE.md ever disagree, CLAUDE.md wins.

## 1. The trading path (never touched by Omega work)

| What | Files | Rule |
|---|---|---|
| Live strategy config | `live_model.json`, `live_model_lit.json` (change together), `second_model.json`, `live_model_engine.json` | Only through the LIT / ATLAS change protocol: proof (LIT picked on 2026 Jan-Jun, checked on Jul-Oct; others both 2026 halves and 2021-25; any trade count, owner 12-21; costs in), the owner's yes, then `python tools/lit_losses.py live` and `python tools/model_versions.py`. Owner-approved sizing: eval `two_week` room_f 0.4 kept to session 80. |
| Live engine | modules tagged `live` in `tools/module_tags.json` (currently 69; the import closure of `live.py`, `lit_live.py`, `ninjatrader.py`, `second.py`, `account_b.py`, `lit.py`) | Red-team review and `python -X utf8 -m tests.test_lit_live` plus `python -m engine.ninjatrader --selftest` before any landing. |
| Orders | `engine/ninjatrader.py` (order lines to NinjaTrader), `server.py` | Claude never arms live and never places real orders. The owner types the live phrase himself. |
| Accounts and rules | `docs/ACCOUNT_RULES.md`, `research/lit/mffu_rules.json` | Change only after a re-read of MFFU's pages (`tools/rules_watch.py` reports changes; nothing changes automatically). |
| Control channel | `control/` | Not edited by Omega work. |

Stops stay 1 tick beyond the sweep extreme, size follows the stop, one target (VIX band, banked at 8R).

## 2. Files only the lead edits

`sw.js`, `tools/build_web_dashboard.py`, `jarvis/apps.js`, the `olympus.js` APPS table. Helpers list the wiring they need (a line for each) in their report; the lead wires and bumps caches.
New Omega pages are wired by the lead into the navigation (`olympus/gate-nav.js`, `gate-catalog.js`).

## 3. Where Omega work lives (free to change)

| Area | Path |
|---|---|
| Plan and docs | `docs/omega/` |
| Builders | `tools/omega/` |
| Research code and kit | `research/kit/`, `research/registry/`, `research/omega/` (new), per-study folders under `research/handoff/<date>/` |
| Omega pages and public data | `tools/web_public/omega/` (public-safe data only in `tools/web_public/omega/data/`) |

## 4. Isolation rules for new code

1. **Research and display never get imported by live modules.** The module map is the check (`python tools/module_map.py --check`); an objective (PROMETHEUS safety contract) adds a test that fails if a `live` module imports a brain or research module.
2. **A model cannot change an order.** Output of any model is a file read by a display or a human. The only route to the trade path is the change protocol.
3. **Tick and depth recorders are read-only** (`engine/tickrec.py`, `engine/depthrec.py`): they never write to NinjaTrader's `incoming\` folder and import nothing that can trade. Off unless enabled.
4. **Nightly jobs stay out of session hours.** Order-flow scoring and learning are quiet 9:25-16:10 ET and must not load the PC while a bot is working (CPU budget objective).
5. **Gates a loop may not cross:** live money, strategy yes/no, hands-only steps (PC installs, exports, repo visibility). They go to STATE.md "Waiting on the owner" (max 5).

## 5. Privacy and public data

- No secrets in the repo or in chat. No account numbers or ids anywhere public; the owner's name and email are private.
- Public JSON from Omega (`tools/web_public/omega/data/backlog.json`) holds only id, department, title, value, hours estimate, status, next and acceptance text, plus per-department totals. The builder fails if a forbidden word, an email, a long digit run or a size over 400 KB appears.
- Hidden paper strategies are never named on public pages.
- The repo is meant to be private (`dcondax1-wq/Olympus` branch `pc`); visibility steps are the owner's (ASC-123).

## 6. Data rules

Futures data only (TradingView NQ1!/ES1! exports in `data/`, NinjaTrader bars); never Yahoo, never CFD. No paid services (this rules out purchased L2/MBO feeds).
Prop prices are the owner's real prices (Builder 50K $91.80, 25K $63 / $43, Rapid EOD 25K $97.20), never list prices.

## 7. Landing checklist for the lead

1. `python tools/omega/backlog_build.py` green, `python tests/smoke.py` green, touched-area tests via `python tests/run_area.py <area>`.
2. For anything near the bot: update-gate replay SAME, red-team pass, `lit_live` and NinjaTrader self-tests.
3. `python tools/ship.py` (pushes Olympus `pc` only). Never use the old `demetrades2000-coder/nq-liquidity-engine` repo or its `claude/clever-heisenberg-51zwcr` branch.
4. Update `STATE.md` and fill [TEST_RESULTS.md](TEST_RESULTS.md).
