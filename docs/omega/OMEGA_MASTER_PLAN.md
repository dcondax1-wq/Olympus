# Project Omega: master plan

Written 2026-12-07 night. Owner's order: a permanent development program, an 8,000-hour plan, a backlog of at least 500 substantive objectives, and permanent project docs.
**Every hour figure in this file is a PLANNING ESTIMATE of work still to do. It is not completed work.** Nothing here claims a result; results live in the registry
([EXPERIMENT_HISTORY.md](EXPERIMENT_HISTORY.md), `research/registry/experiments.jsonl`).

## 1. Mission

Build the most honest, best-instrumented NQ futures research and operations system we can, on free data and the owner's prop accounts, and let it find, prove or
kill edges faster than we fool ourselves. In plain words:

1. **Find edge only where it survives costs and out-of-sample checks.** The record so far is sobering: 66 textbook ideas in the 12-07 quant round, 0 passed;
   60+ filters and ideas rejected on 11-24; every filter tested on LIT so far cost money. Omega's job is to keep testing new things properly, not to believe in them.
2. **Protect the money.** Owner trades MFFU evals and funded sim accounts (LIT/Zlarior on Builder 50K, ATLAS on Builder 25K, Rapid EOD). Paper only for Claude;
   the owner types the live phrase. Dollars, not R, in every owner-facing number.
3. **Make it visible and usable on a phone.** A new home, the NQ cockpit (Titan), account towers and painted worlds, with the real numbers drawn over the art.
4. **Never lose what we learned.** Registry, ledger, history, handoff docs: a new session continues in minutes, not hours.

## 2. The eight departments (planning estimates)

| # | Department | Planning hours | Backlog prefix | What it owns |
|---|---|---|---|---|
| 1 | Edge discovery | 1,800 | EDGE | Price-structure research programs, TIDAL / VECTOR / CHRONOS / HELIOS / SPECTRUM, LIT and ATLAS rule studies, new strategy families |
| 2 | Microstructure / order flow | 1,000 | MICRO | Tick recorder, POSEIDON order-flow strategies, execution and fill quality, L2 / MBO roadmap |
| 3 | AI / adaptive research | 1,200 | AI | Model infrastructure, HELIX, MORPHEUS, ECHO, PROMETHEUS, ORACLE, JANUS, SENTINEL, EVOLUTION |
| 4 | Graphics / HUD / interface | 1,200 | GFX | Design system, HUD kit, Titan cockpit, towers, ten art worlds, chart engine, city engine, mobile, perf budgets, development-center page |
| 5 | Data engineering | 700 | DATA | Catalog, rolls, DST, staleness, point-in-time, history extension, CITADEL ops resilience, security |
| 6 | Risk / capital / payouts / scaling | 600 | RISK | AEGIS, MIDAS, ODYSSEY, recovery curves, complementarity |
| 7 | Simulation / validation / criticism | 800 | SIM | Research integrity library, MULTIVERSE, NEMESIS, TRUTH, ARENA, AUTOPSY, GHOST, testing |
| 8 | Inventions | 700 | INV | GENESIS idea pipeline, QUANTUM math tools, new instruments and workflow ideas, each with a kill criterion |
| | **Total** | **8,000** | | |

How the backlog relates to the budget: `docs/omega/backlog_src.py` holds the objectives; `python tools/omega/backlog_build.py` prints per-department counts and hours.
The hours in each objective are build + run hours times a uniform 1.4 validation factor (independent validation, red-team review, registry and doc upkeep, which the
protocol requires on every objective). The objectives itemize the known work; the remainder of the 8,000 hours is a deliberate **reserve** for questions that the
protocol will generate (each finished study usually spawns one or two new ones) and for rework. The builder output is the source of truth for the exact numbers.

Department names are programs, not apps. Several share names with existing Olympus apps (Chronos, Helios, Prometheus, Nemesis, Oracle, Aegis, Arena, Poseidon);
see the note in [RESEARCH_REGISTRY.md](RESEARCH_REGISTRY.md).

## 3. Autonomous development protocol

Every session, human or AI, runs the same loop. The loop is deliberately boring: it exists so that no step (especially criticism and recording) gets skipped on a busy night.

1. **Validate.** Re-run what the last session claimed (the registry check `research/registry/check.py`, `python tests/smoke.py`, the touched area's tests, `tools/numbers_audit.py`).
   A claim that does not reproduce is corrected in the registry first.
2. **Find weaknesses.** For anything new (a result, a screen, a model), run the NEMESIS checklist: costs +1 tick, one-bar delay, noise, period flip, placebo, look-ahead audit
   (`tools/lookahead_audit.py`), sample size and power. Write down the strongest argument against it before writing the argument for it. A second, independent reviewer pass
   (fresh session, different prompt) is required before a survivor reaches the owner.
3. **Ask new questions.** Each finished objective lists what it left open; add them to `backlog_src.py` with real file names, an acceptance rule and the evidence that would prove done.
   Check `docs/TESTED_AND_REJECTED.md` and the registry first: if it was tried, say what is new.
4. **Prioritize.** Rank open objectives by: (a) dollars at stake or risk removed, (b) probability the question is answerable with data we have, (c) cost in hours and in the owner's usage,
   (d) whether it unblocks other objectives (`deps`). Hands-only owner steps and live-money yes/no questions go to STATE.md "Waiting on the owner" (max 5), never into silent work.
5. **Next.** Do the top item to the end: spec first (pre-registered for research), then build, then tests, then report. At most 2-3 helpers at once, cheaper models for mechanical jobs.
6. **Record.** One registry row per study whatever the verdict; update `STATE.md` (what is live, what waits, what is next); append to `docs/omega/EXPERIMENT_HISTORY.md` by running
   `python tools/omega/history_build.py`; set the objective's `status` in `backlog_src.py` (`done` only with a repo path as evidence) and rebuild the backlog.

Stop conditions: a live-money or strategy yes/no decision, a hands-only step, a failing production check, or a result that would change a live file (which goes through the
LIT / ATLAS change protocol in CLAUDE.md). The loop never crosses those by itself.

## 4. Research integrity standard

The standard is binding on every research objective; the 40 programs in [RESEARCH_REGISTRY.md](RESEARCH_REGISTRY.md) inherit it.

- **Pre-registration.** Definitions, variants, splits, costs and failure criteria are written and committed before the first run. A failed design is logged, not re-tuned.
- **Splits.** LIT: picked on 2026 Jan-Jun, checked on Jul-Oct/Dec 4 (both better). Other ideas: both 2026 halves and 2021-25. Data after 2026-12-04 is a forward-only vault.
- **Costs in.** 1 tick on every fill and $1.90 per MNQ round turn (the kit's `research/kit/sim.py`); report trades/week, PF, net $, $/month, max DD and eval pass/fail speed.
- **Walk-forward with purging and embargo** for every fitted model: overlapping labels are purged, a one-session embargo follows each test fold.
- **Multiple-testing control.** Holm or Benjamini-Hochberg false-discovery control (Benjamini and Hochberg, 1995, Journal of the Royal Statistical Society B 57(1): 289-300) across the
  sub-questions of a program; a global variant counter so nothing is tested for free.
- **Block bootstrap** (5-day blocks, `research/kit/stats.py`) for every confidence interval, because trades and days are serially dependent.
- **Placebos.** Random-direction and random-time placebos at fixed seeds; a strategy that profits on a random-walk world has a bug (MULTIVERSE null worlds).
- **Overfitting measures.** The deflated Sharpe ratio: Bailey and Lopez de Prado, "The Deflated Sharpe Ratio" (https://papers.ssrn.com/sol3/papers.cfm?abstract_id=2460551).
  The probability of backtest overfitting: Bailey, Borwein, Lopez de Prado and Zhu, "The Probability of Backtest Overfitting" (https://escholarship.org/uc/item/4w1110bb).
  The kit already has the deflated Sharpe; PBO is objective SIM-006.
- **Survivor rule (12-07).** Net > 0 and PF >= 1.15 in every period, both placebos p < 0.05, deflated Sharpe >= 0.95 with the honest variant count. A survivor is a candidate, not a result:
  it still needs a forward record and the owner's yes before any live change.
- **Honesty rules.** No number from memory; every number cites its file and as-of time; sample sizes are stated, including when a test cannot be powered (about 100 trades per half).
  No invented citations: only sources that were read and exist are cited.

## 5. Production protection

Full text: [PRODUCTION_BOUNDARIES.md](PRODUCTION_BOUNDARIES.md). The short version:

- **Paper only for Claude.** Never arm live, never place real orders. The owner types the live phrase.
- **Module tags** (`tools/module_map.py`, `docs/ENGINE_MAP.md`): `live` modules (the import closure of `live.py`, `lit_live.py`, `ninjatrader.py`, `second.py`, `account_b.py`, `lit.py`) are changed only
  through the change protocol, after a red-team review, with `python -X utf8 -m tests.test_lit_live` and `python -m engine.ninjatrader --selftest` green. Research, display and site modules must never be imported by `live` modules.
- **Files helpers never edit:** `sw.js`, `tools/build_web_dashboard.py`, `jarvis/apps.js`, the `olympus.js` APPS table (the lead wires). Omega work is docs, tools, `research/` and `tools/web_public/omega/`.
- **Strategy changes** only with proof (CLAUDE.md): `live_model.json` and `live_model_lit.json` change together, then `python tools/lit_losses.py live` and `python tools/model_versions.py`.
- **Landing** is the lead's: update gate replay (SAME), smoke, area tests, `python tools/ship.py`. The PC updates itself from `dcondax1-wq/Olympus` branch `pc`.
- **Public data** (the phone site) is public-safe: no account ids or numbers, no owner name or email, no secrets, hidden paper strategies absent. The backlog builder enforces this for its public copy.

## 6. Phases

Phases are gates, not dates. A phase opens when its entry conditions hold; the hour figures per department stay planning estimates.

| Phase | Name | Entry | Content (backlog ids by prefix) | Exit |
|---|---|---|---|---|
| 0 | Foundation (exists) | now | Research kit, experiment registry, data catalog, freshness SLA, module map, risk register, compliance ledger, perf budget, Bayes and decay trackers | Docs index (this folder) and the backlog builder green |
| 1 | **First wave (tonight, lead builds)** | now | New home (Omega), NQ cockpit **Titan**, **account towers**, about ten painted art worlds, **atomic edge research** (single-variable studies, one hypothesis each). GFX: ds_*, hud_*, titan_*, tower_*, world_*, art_*, devcenter. EDGE: the first R-program studies that need only bars (R03, R04, R05, R08-R12, R14, R16-R25). | Titan and towers render from fixtures and live files under the perf budget; first batch of registry rows |
| 2 | Data and validation base | Phase 1 shipped | DATA: catalog v2, PIT layer, ES and 1m history, roll and DST audits; SIM: PBO, BH-FDR, power, null worlds, seed stability; MICRO: tick days to 60+, tick features library | Kit passes null-world and injected-edge tests; 60 tick days; PIT layer in use |
| 3 | Research waves | Phase 2 core done | EDGE and MICRO programs by readiness; TIDAL and CHRONOS maps; POSEIDON pre-registered tests (PC 319-day test, TRIDENT) | Every R-program has a registry verdict (survivor, rejected or blocked with reason) |
| 4 | Adaptive layer | Leakage guard, purged CV, feature store | AI: models for MAE/MFE/abstention/regimes, calibration, SENTINEL, EVOLUTION loop; INV: tools whose kill criteria passed | Calibrated, tested models in the model registry; none in the trade path without the change protocol |
| 5 | Scale and resilience | Edge health reviewed | RISK and DATA: ODYSSEY plan, AEGIS intraday model, CITADEL drills, security review | Owner-approved scaling plan; drills passed |
| 6 | Permanent operation | continuous | The autonomous protocol runs; the backlog is regenerated weekly; the reserve hours fund follow-ups | Never ends; reviewed monthly |

## 7. What this plan does not promise

- That any edge exists beyond LIT and ATLAS. The base rate from our own history is that new ideas fail; the value of the system is that failures are cheap and recorded.
- That order flow will add anything. We have partial ticks and no L2 or MBO history today; programs that need them are marked blocked or proxy-only in the registry.
- Any date. Estimates are hours; calendar time depends on owner steps (PC installs, exports, yes/no decisions) listed in `STATE.md`.

Index of all Omega documents: [README.md](README.md).
