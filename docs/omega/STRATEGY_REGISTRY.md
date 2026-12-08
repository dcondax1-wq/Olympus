# Project Omega: strategy registry

One table of every strategy we run, paper-trade or have tried seriously, with its state and where its rules live. Facts come from `STATE.md`, `STRATEGY.md`,
`docs/CLAUDE_REFERENCE.md`, `research/findings/LEDGER.md` and the registry; each row names its source. Account ids and numbers are deliberately absent.
**State dates matter**: balances and gaps change daily; read `python tools/board.py read` for today.
Paper only for Claude. A strategy change needs the proof protocol in CLAUDE.md and the owner's yes; this file records, it does not authorize.

## 1. Live and approved

| Strategy | Where it trades | Rules and code | State (as of source date) | Source |
|---|---|---|---|---|
| **LIT** (Liquidity Inducement), shown as **Zlarior** | MFFU Builder 50K eval and Builder 25K #2 eval, MNQ micros via NinjaTrader | `STRATEGY.md`, `engine/lit.py`, `engine/lit_live.py`, `live_model.json` = `live_model_lit.json` | Live and armed. Locked 2026-10-18; rule 10 (Monday rule + weekly stop), rule 11 (15-minute check + breakeven, since 2026-10-20), eval `two_week` sizing with room cap 80% to session 80 (owner-approved), funded sizing 60% of room. Scale-in built but OFF until the owner's Sim101 roundtrip. 2026-12-07: edge chip AMBER, a thin slump (10 trades in 37 sessions, worst 4-7% per trade) with no SPRT/CUSUM alarm yet. | STRATEGY.md; STATE.md 12-07; research/handoff/2026-12-07/fresh/DECAY.md |
| **ATLAS** (3 members: London EMA pullback, MACD at a sweep, NY level reclaim) | MFFU Builder 25K funded (account B) | `engine/second.py`, `engine/account_b.py`, `engine/atlas_exec.py`, `second_model.json` | Live. Edge chip GREEN on 2026-12-07; about $483 from the first payout; the first-payout level ($1,350 or $1,600) is an owner decision. Only change that ever helped: the zombie-eval rule (+$60/month). ATLAS v2 (pullback limits) rejected 2026-11-26. | STATE.md 12-07; research/writeups |
| **Rapid EOD** (LIT + ATLAS on one account) | MFFU Rapid EOD slots (25K bought 2026-11; 50K path) | `engine/rapid.py`, `docs/RAPID_EOD_SETUP.md`, `docs/ADD_RAPID_25K.md` | Built and tested; the bot runs ONE Rapid only (multi-Rapid needs a bot change, spec in research/handoff/2026-11-20/rapid/LEAD_WIRES.md R2-1..R2-5). Funded news ban (-2/+2 min Tier-1) applies. A Rapid 50K #3 slot is armed but NinjaTrader shows no account behind it (owner asked 2026-12-07). | STATE.md; docs/ACCOUNT_RULES.md |

Account rules for all of them: `docs/ACCOUNT_RULES.md` (46 watched rules, re-checked 2026-12-02). MFFU only. 5 sim-funded accounts in all; the fifth sim payout moves an account to live (risk R06).

## 2. Built, not live

| Strategy | What it is | State | Source |
|---|---|---|---|
| One-account combo (ATLAS on Zlarior's 50K) | `engine/combo50k.py`, lock built OFF | Research final; advice: add only after the 50K passes | STATE.md |
| LIT Asia slot (`lit_asia`) | LIT + Asia slot, cloud-only shadow | REJECTED twice (2026-11-26: 2021-25 -$21.7k at +2 ticks) | LEDGER.md 11-26 |
| Stop-hunt candidates `sh_asia`, `sh_trend` | paper candidates, never routed | Candidates only | docs/CLAUDE_REFERENCE.md |
| Previous Liquidity Engine | `live_model_engine.json`, shadow paper ledger in the cloud monitor | Shadow for comparison | STRATEGY.md |

## 3. Paper, hidden or pre-registered

| Strategy | State | Verdict word | Source |
|---|---|---|---|
| Drive-T (opening-drive ORB) | Paper shadow; honest re-pick PF 1.22-1.67 Jul-Nov, thin (DSR below 0.95 at a realistic trial spread) | PAPER-SHADOW | research/handoff/2026-12-07/orb/REPORT.md |
| POSEIDON order-flow candidates (nightly scoring, paper) | 7 textbook OF strategies on 44-53 days: 4 dead, 3 pre-registered for the PC's 319-day test (DF, LF, HC vs HP); OF as a LIT/ATLAS filter rejected twice | LEAD / PRE-REGISTERED | research/handoff/2026-12-07/of2/REPORT.md; engine/of_*.py |
| TRIDENT (sweep + delta flip, VIX-band target) | Pre-registered, rules frozen; the PC's nightly test decides | PRE-REGISTERED | of2/REPORT.md |
| POSEIDON drive-stack (Drive-T gated by stacked imbalance) | Needs the 319-day test; all 9 trades sit inside the days the lead was found on | NOT-YET | research/handoff/2026-12-07/of/REPORT.md |
| Market Brain labels (rates, dollar, risk-off, small caps, thin book, pulled level) | Pre-registered, waits for data from the wsbrain pack | PRE-REGISTERED | research/handoff/2026-12-07/wsbrain/PREREG.md |
| ATLAS MACD member: skip when yesterday's VIX < 15 | A lead that fails Holm over 15 (0.19); the owner is asked whether to paper-run it | LEAD | research/handoff/2026-12-07/orbres/REPORT.md |
| **BLITZ** (hidden) | **Hidden, paper only.** Retired as a pillar by the owner 2026-12-07 01:00 ET (off the pillars; paper log keeps running). Fails the proof protocol on 2021-25 (PF 1.05); graduation gate g3. Never shown on public pages; omitted from the public backlog copy by the builder. | REJECTED | research/handoff/2026-12-07/blitz/REPORT.md; BLITZ_STRATEGY.md |
| Kalshi K8 (gold/silver clock bets) | Not NQ. Paper, never live (no key on the PC). 66 condition variants tested: 0 win, the 3 live legs stay | paper | docs/KALSHI.md; STATE.md |

## 4. Tried and rejected (headline list; the full list is `docs/TESTED_AND_REJECTED.md`, indexed in [EXPERIMENT_HISTORY.md](EXPERIMENT_HISTORY.md))

- 12-07 quant round: 66 textbook ideas in 8 lanes (trend, mean reversion, ES-NQ, session, volatility, calendar, structure, ML): 0 pass.
- 12-07 classic ORB grid: 0 of 47. ATLAS member angles: nothing beats live except the VIX-floor lead above.
- 11-23 popular classics (16 strategies as textbook-stated): 0 pass after Holm. 11-24: 60+ ideas rejected; ideamill v3 56,160 ideas, 0 pass.
- LIT on ES (twice), LIT Asia slot (twice), ATLAS on the idle 25K eval, ATLAS v2: rejected.

## 5. How a strategy enters or leaves this table

1. Idea passes intake (GENESIS) and is pre-registered.
2. Research verdict in the registry (`research/registry/experiments.jsonl`). Survivor rule: net > 0 and PF >= 1.15 in every period, placebos, DSR >= 0.95.
3. Paper forward record in ARENA (champion/challenger), with promotion numbers fixed in advance.
4. Owner yes/no, then the LIT / ATLAS change protocol (CLAUDE.md): `live_model.json` + `live_model_lit.json` together, `python tools/lit_losses.py live`, `python tools/model_versions.py`.
5. Retirement: decay alarm, rule change or owner call; the row stays here with its verdict.
