# Project Omega: index

Project Omega is the permanent development program for the NQ liquidity engine and the Olympus phone app: an **8,000-hour plan (planning estimates, not completed hours)**,
a backlog of **512 objectives** across 8 departments, and the permanent project documents below. Start here.
Written 2026-12-07 night on branch `night-omega-docs`. Paper only; nothing in this folder changes live trading.

## Numbers (from `python tools/omega/backlog_build.py`)

| Dept | Objectives | Estimated hours | Planning budget |
|---|---|---|---|
| EDGE edge discovery | 117 | 1,744 | 1,800 |
| MICRO microstructure / order flow | 60 | 787 | 1,000 |
| AI adaptive research | 75 | 946 | 1,200 |
| GFX graphics / HUD / interface | 78 | 757 | 1,200 |
| DATA data engineering (+ CITADEL ops, security) | 48 | 452 | 700 |
| RISK risk / capital / payouts / scaling | 40 | 356 | 600 |
| SIM simulation / validation / criticism (+ testing) | 57 | 517 | 800 |
| INV inventions | 37 | 466 | 700 |
| **Total** | **512** | **6,025** | **8,000** |

The gap to 8,000 is a deliberate reserve for follow-up questions the autonomous protocol will create. 12 objectives are `done` (each cites its repo path), 35 `in_progress`, 23 `blocked` with the reason stated; the rest are `todo`.
Re-run the builder for current numbers: this table is a snapshot.

## Omega documents (this folder)

| Document | What it is |
|---|---|
| [OMEGA_MASTER_PLAN.md](OMEGA_MASTER_PLAN.md) | Mission, 8 departments and hours, the autonomous development protocol, research integrity standard, production protection, phases |
| [DEVELOPMENT_BACKLOG.md](DEVELOPMENT_BACKLOG.md) | All objectives, generated (id, dept, purpose, plan, deps, value, hours, acceptance, evidence, status, next) |
| `backlog_src.py` + `polish/*.py` | **Source of truth** for the backlog (edit these; `polish/` holds the final plan, acceptance and next-step wording, merges and drops) |
| `backlog.json` | Generated full backlog (private copy) |
| `research_src.py` | Source for the 40 research programs and the 26 named projects |
| [RESEARCH_REGISTRY.md](RESEARCH_REGISTRY.md) | The 40 falsifiable programs: hypothesis, required data and whether we have it (OHLCV yes / ticks partial / bid-ask partial / L2 no / MBO no), baseline, experiment, failure criteria, validation, sub-questions |
| [EXPERIMENT_HISTORY.md](EXPERIMENT_HISTORY.md) | Index of real past experiments (registry, tested-and-rejected, ledger, handoff reports) |
| [STRATEGY_REGISTRY.md](STRATEGY_REGISTRY.md) | LIT / Zlarior, ATLAS, Rapid EOD, paper and hidden strategies (BLITZ marked hidden / paper), rejected ideas |
| [MODEL_REGISTRY.md](MODEL_REGISTRY.md) | Models and learners, status, model card template |
| [DESIGN_SYSTEM.md](DESIGN_SYSTEM.md) | Omega palette, materials, Immersive and Terminal modes, mobile-first rules |
| [VISUAL_ASSET_LIBRARY.md](VISUAL_ASSET_LIBRARY.md) | The 22 artworks in `tools/web_public/omega/art/` (sizes, use, rules) and the shared kit |
| [PRODUCTION_BOUNDARIES.md](PRODUCTION_BOUNDARIES.md) | What Omega work may and may not touch |
| [INCIDENT_HISTORY.md](INCIDENT_HISTORY.md) | Real incidents and what now prevents them |
| [CURRENT_PRIORITIES.md](CURRENT_PRIORITIES.md) | What matters now (STATE.md is the live copy) |
| [SESSION_HANDOFF.md](SESSION_HANDOFF.md) | How a new session continues |
| [TEST_RESULTS.md](TEST_RESULTS.md) | Header, filled by the lead at landing |

Tools (in `tools/omega/`): `backlog_build.py` (validates and writes `backlog.json`, `DEVELOPMENT_BACKLOG.md`, and the public-safe `tools/web_public/omega/data/backlog.json`),
`registry_build.py` (writes RESEARCH_REGISTRY.md), `history_build.py` (writes EXPERIMENT_HISTORY.md).
Public-safe copy for the development-center page: `tools/web_public/omega/data/backlog.json` (id, dept, title, value, effort_h, status, next, accept; per-department totals; no accounts, no owner details, hidden paper strategies dropped; under 400 KB).

## Existing documents Omega reuses (linked, not rewritten)

| Topic | Existing document or tool |
|---|---|
| Project brief, rules | `CLAUDE.md`, `docs/CLAUDE_REFERENCE.md`, `STATE.md`, `docs/STATE_HISTORY.md` |
| Live strategy | `STRATEGY.md`, `docs/ACCOUNT_RULES.md`, `docs/TESTED_AND_REJECTED.md` |
| Research kit and registry | `research/kit/README.md`, `research/registry/SCHEMA.md`, `research/registry/experiments.jsonl` |
| Findings ledger | `research/findings/LEDGER.md`, `research/findings/STRATEGY_HUNT_2026-12-04.md` |
| Order-flow program | `research/orderflow/PREREG_ticks.md`, `research/orderflow/LITERATURE.md`, `engine/tickrec.py`, `engine/depthrec.py`, `TICKS_HOWTO.md` |
| Data catalog | `docs/data_catalog.json` (`python tools/data_catalog.py`), `docs/DATA_PIPE.md` |
| Freshness SLA | `tools/freshness.py` (`tools/web_public/olympus/sla.json`) |
| Module map | `docs/ENGINE_MAP.md` (`python tools/module_map.py`) |
| Risk register | `docs/RISK_REGISTER.md` (`python tools/risk_register.py --write`, source `research/ops/risks.json`) |
| Compliance ledger | `tools/compliance_audit.py` (output `research/lab/compliance/`) |
| Performance budget | `research/ops/perf_budget.json`, `tools/perf_budgets.json`, `docs/OLYMPUS_PERF.md`, `docs/PC_PERFORMANCE.md` |
| Olympus design | `docs/DESIGN_SYSTEM.md`, `docs/OLYMPUS_DESIGN.md`, `docs/OLYMPUS_A11Y.md`, `docs/OLYMPUS_FX.md`, `docs/OLYMPUS_SAFARI.md`, `docs/OLYMPUS_MAP.md` |
| Failure and recovery | `docs/FAILURE_MODES.md`, `docs/FAILOVER.md`, `docs/DISASTER_RECOVERY.md`, `docs/SELF_HEAL.md` |
| Art licenses | `docs/ASSETS_LICENSES.md` |

## Rebuild commands

```
python tools/omega/backlog_build.py      # validate (>= 500 objectives, no duplicate ids, no dangling deps) and write 3 outputs
python tools/omega/registry_build.py     # RESEARCH_REGISTRY.md
python tools/omega/history_build.py      # EXPERIMENT_HISTORY.md
```
