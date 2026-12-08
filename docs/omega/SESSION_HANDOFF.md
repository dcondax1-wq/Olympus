# Project Omega: session handoff (how a new session continues)

Read this when you start a chat on the Olympus repo and the owner says "continue Omega". It is written for a session with no memory.

## 1. First ten minutes

1. `python tools/board.py read` (live accounts, newest events, owner notes not yet answered). Answer notes with `python tools/board.py note "..." --answers all`.
2. Read `STATE.md` (what is live, what waits, what is next), then [CURRENT_PRIORITIES.md](CURRENT_PRIORITIES.md) and this folder's [README.md](README.md).
3. `python tools/omega/backlog_build.py --check` (validates the backlog; prints per-department counts and hours).
4. `python tests/smoke.py` (about 2 minutes). Then only the touched area: `python tests/run_area.py <area>`. Browser suites only when screens changed. Never run `test_win_scripts`.
5. Check the working branch: Olympus `pc` is the one home (`dcondax1-wq/Olympus`). Never use the old `demetrades2000-coder/nq-liquidity-engine` repo.

## 2. Rules you carry (from CLAUDE.md, not optional)

- Paper only for Claude: never arm live, never place real orders; the owner types the live phrase.
- No secrets in repo or chat; no paid services; owner's name, email and account ids are private.
- Futures data only (TradingView NQ1!/ES1! exports, NinjaTrader bars). Never Yahoo, never CFD.
- Strategy changes only with proof (see [PRODUCTION_BOUNDARIES.md](PRODUCTION_BOUNDARIES.md)). Check `docs/TESTED_AND_REJECTED.md` and the registry first.
- Owner replies: one short table (what / result), plain words, dollars not only R, at most 3 numbered steps with one copy-paste line. He writes from a phone and is not a coder.
- Do the work instead of asking; be honest when something does not work; fix what you find as you go. Bring him only live-money / strategy yes/no and hands-only steps (STATE.md "Waiting on the owner", max 5).
- At most 2-3 helpers, cheaper models for mechanical jobs. Helpers never edit `sw.js`, `tools/build_web_dashboard.py`, `jarvis/apps.js`, the `olympus.js` APPS table.

## 3. The Omega loop in one page

Validate, find weaknesses, ask new questions, prioritize, do the next item, record. Full text: [OMEGA_MASTER_PLAN.md](OMEGA_MASTER_PLAN.md) section 3.

**Pick work:** `docs/omega/backlog.json` is generated; filter items with `status` todo whose `deps` are all `done`, highest `value`, then lowest `effort_h`. Items marked `blocked: ...` name what they wait for.
**Do work:** write the spec first (research), then run through the kit (`research/kit/README.md`), then the report.
**Record work:**
1. A row in `research/registry/experiments.jsonl` (schema `research/registry/SCHEMA.md`, check `python research/registry/check.py`).
2. Edit the objective in `docs/omega/backlog_src.py`: `status` done only with an existing repo path in `evidence`; add any new questions as new objectives.
3. `python tools/omega/backlog_build.py` (also rewrites `tools/web_public/omega/data/backlog.json`, the public-safe copy), `python tools/omega/registry_build.py`, `python tools/omega/history_build.py`.
4. `STATE.md`: what changed, what waits (keep it short).
5. Commit on your own branch (`night-*` / `day-*`); the lead lands it (skill `land-helper`). Do not push unless told.

## 4. Checklists

**Anti-self-deception (before you call anything a result):** (a) what is the strongest argument that this is noise? (b) how many things were tried to find it (global variant count)? (c) does it survive +1 tick of cost and a one-bar delay? (d) does it hold in both 2026 halves and, if data exist, 2021-25? (e) did a placebo beat it? (f) would I still believe it if it had lost money? Write the answers in the report.

**Red-team (before anything near a bot lands):** list what could place or change an order; replay vs update gate SAME; `python -X utf8 -m tests.test_lit_live`; `python -m engine.ninjatrader --selftest`; OFF means identical to before; no new import from a `live`-tagged module into research or display code.

**Reviewer pass (research):** a fresh session with a different prompt tries to break the survivor (look-ahead, costs, sample size, multiple testing) and writes its findings into the registry row.

**Hindsight guard (autopsies):** any "this would have saved the trade" claim must be tested out of sample; otherwise it is a story, not a finding.

**AI-session guardrails:** no number from memory; cite the file; use the kit for fills and stats; pre-register; record every verdict, including nulls; say plainly when a data set is missing (we have no L2 or MBO history today, partial ticks, ES only since 2025-04).

## 5. Where things are

| Need | Look at |
|---|---|
| Live strategy and rules | `STRATEGY.md`, `engine/lit.py`, [STRATEGY_REGISTRY.md](STRATEGY_REGISTRY.md) |
| Account rules and prices | `docs/ACCOUNT_RULES.md`, CLAUDE.md |
| What was tried | [EXPERIMENT_HISTORY.md](EXPERIMENT_HISTORY.md), `docs/TESTED_AND_REJECTED.md`, `research/findings/LEDGER.md` |
| Research kit | `research/kit/README.md` |
| 40 research programs | [RESEARCH_REGISTRY.md](RESEARCH_REGISTRY.md) |
| Models | [MODEL_REGISTRY.md](MODEL_REGISTRY.md) |
| Data | `docs/data_catalog.json` (`python tools/data_catalog.py`), `tools/freshness.py`, `docs/ENGINE_MAP.md` (`python tools/module_map.py`) |
| Risks | `docs/RISK_REGISTER.md` (`python tools/risk_register.py --write`), `tools/compliance_audit.py` |
| Performance | `research/ops/perf_budget.json`, `tools/perf_budgets.json`, `tools/perf_sweep.py`, `tools/phone_budget.py` |
| Site map | `docs/OLYMPUS_MAP.md` |
| Incidents | [INCIDENT_HISTORY.md](INCIDENT_HISTORY.md) |
| Design and art | [DESIGN_SYSTEM.md](DESIGN_SYSTEM.md), [VISUAL_ASSET_LIBRARY.md](VISUAL_ASSET_LIBRARY.md) |

## 6. Shipping

`python tools/ship.py` tests touched areas and pushes Olympus `pc` only. Free disk weekly with `python tools/disk_clean.py` (dry run first); the cloud box is near 87% disk, so use sparse worktrees (`git sparse-checkout`) and exclude `data/` and `research/handoff/` unless needed.
