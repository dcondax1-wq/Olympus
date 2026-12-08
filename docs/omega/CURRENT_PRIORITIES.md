# Project Omega: current priorities

Snapshot written 2026-12-07 night from `STATE.md`, `research/findings/LEDGER.md` and the backlog. **`STATE.md` is the live copy**; if this file is older than STATE.md, STATE.md wins.
Priorities are ordered by dollars at stake, then by what unblocks other work.

## A. Owner's to-do (hands-only or yes/no; STATE.md "Waiting on the owner", max 5)

1. Confirm the 4 draft expenses ($300.40) on the Decide card `confirm-purchases`.
2. Decide: ATLAS first payout at $1,600 instead of $1,350 (estimated +$87-147 per 6 months; his call).
3. Decide: paper-run ATLAS on the 50K settings next to LIT (no live change).
4. After 16:00 ET and flat: `python -X utf8 -m engine.wsbrain setup`, then NinjaScript Editor F5 (order book + Wall Street pack, data only). This starts the first L2 depth recording (backlog MICRO l2_record).
5. Switch off the empty Rapid 50K #3 slot (NinjaTrader has no account behind it) or say it was bought.
6. Repo private steps (ASC-123): run `python tools/history_scan.py` first.

## B. Dated operations

| When | What | Where |
|---|---|---|
| Dec 9-10 | Keep-alive trades 1 micro on the 5 real accounts at 15:30-16:00 ET unless a bot trades first; ATLAS $483 to the first payout | engine/keepalive.py |
| Dec 10 | Contract roll (hands-free once LE_Feed verifies) | engine/roll_auto.py, tests/test_dec_roll.py |
| Dec 11 evening | Roll report | tools/roll_report.py |
| ~Dec 18 / Jan 5 | Possible Rapid EOD 50K buy (hold all 5 slots until then); multi-Rapid bot support must land first | docs/RAPID_EOD_SETUP.md; STATE "Next for Claude" |
| Weekends | PC off by owner's choice (12-05); bring it up Sunday before 18:00 ET with UPDATE.bat then START_BOT.bat | docs/PC_OFF_PLAN.md |

## C. Project Omega first wave (in progress tonight, landing about 05:00 ET)

Everything below is `in_progress` in the backlog with the page path as evidence; the lead flips each to `done` at landing where the file exists.
Shared kit `tools/web_public/omega/kit.css` + `kit.js` and the 22 artworks in `tools/web_public/omega/art/` (see [VISUAL_ASSET_LIBRARY.md](VISUAL_ASSET_LIBRARY.md)) are **done** (merged from branch `omega`).

| Screen | Page | Backlog key |
|---|---|---|
| New Immersive home | `tools/web_public/gate/index.html` | `world_home` |
| Gateway | `omega/gateway.html` | `world_gateway` |
| Development center | `omega/omega.html` | `devcenter` |
| NQ cockpit Titan | `omega/titan.html` | `titan_layout` |
| Account towers | `omega/capital.html` | `tower_geom` |
| Wall of numbers | `omega/wall.html` | `world_wall` |
| 3D brain | `omega/prometheus.html` | `world_prometheus` |
| Order flow | `omega/poseidon.html` | `world_poseidon` |
| Inventions | `omega/genesis.html` | `world_genesis` |
| Learning loop | `omega/reactor.html` | `world_reactor` |
| Money truth | `omega/midas.html` | `world_midas` |
| Research | `omega/athena.html` | `world_athena` |
| Equinox | `omega/equinox.html` | `world_equinox` |
| Briefing | `omega/briefing.html` | `world_briefing` |

Atomic edge research (sweep contribution, displacement, abstention, opportunity expiration) runs in `research/atomic/` on branch `night-omega-research`: backlog `atomic_sweep`, `atomic_displace`, `atomic_abstain`, `atomic_expire` (all `in_progress`).
Next after landing: GFX `ds_contrast`, `ds_modes`, `titan_data`, `tower_data`, `art_audit`, `gfx_budget`; EDGE `r10` sweep quality, `r20` structural failure exit, `r23` entry location with real fills, `r24` stop family, `r25` target family; SIM `sim_pbo`, `sim_bhfdr`, `sim_power`.

## D. Research and data priorities (ranked)

1. **Execution and cost realism** (MICRO `r37`, `r37b`, `tick_replay`, EDGE `atlas_fills`, `r23`): the ledger puts the ATLAS fill gap at roughly $30-60 per month and every backtest depends on the cost model.
2. **Tick days to 60+** (MICRO `tick_days`, `tick_side_qa`, `tick_history`): gates the whole order-flow program and the pre-registered 319-day test.
3. **Look-ahead and point-in-time** (DATA `data_pit`, `data_bar_timestamps`; AI `ml_leakage`): protects every later result.
4. **Exit and structure studies on LIT** (EDGE `r20`, `r28`, `r10`, `r14`): the 71%-never-+0.5R finding says exits are where the P&L leaks.
5. **Decay watch and stop-buying trigger** (RISK `risk_stop_buying`; EDGE `atlas_decay_watch`): LIT slump is thin but unusual; ~14-20 more such trades are needed to call it.
6. **L2 recording started** (MICRO `l2_record`): books only exist going forward.

## E. Known reds and open items (from STATE.md, do not rediscover)

- Data City 3 red (706k triangles > 700k, phone far view 68 calls vs < 60, LITE order dependence); objective GFX `city_budget`.
- `test_lit_oif` 117/120 (research 1m cleaner drops real windows on 2026-03-23 and 05-05; needs a strategy check).
- Perf budget has only 5 of 10 pages baselined (research/ops/perf_budget.json); re-run on a quiet machine (GFX `gfx_budget`).
- ES history starts 2025-04, 1m history 2025-12-28: limits R06, VECTOR and 2021-25 entry studies (DATA `data_es_history`, `data_nq1m`).
- Missed-trade ledger empty until day bundles carry `thoughts.jsonl.gz` (SIM `ghost_ledger`).
