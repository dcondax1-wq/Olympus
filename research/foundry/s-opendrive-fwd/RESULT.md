# s-opendrive-fwd: red team of the opening drive (d-native OD-N template = d-playbook OPEN_DRIVE_A, $250 risk, 2R). Verdict: numbers CONFIRMED, edge FRAGILE (close to BROKEN). Forward paper: YES (set up). Crabel ORB: watch only.

Research only: no rule changed, nothing in engine/, server.py, live_model*.json or config/ touched, no orders. Scripts: `redteam.py`
-> `redteam.json` (~15 s), `mffu.py` -> `mffu.json` (~3 min), `forward/run.py` (nightly). All import d-native's `engine.py` /
`families.py` (never a copy).

## Blunt answer
**The numbers are real, but the proof is weak. Track it on paper. Never take it live from this backtest.**
- **2021-25 holds up.** +$11,406, PF 1.33, about $226 a month at $250 risk.
  - It survives dropping the 5 best trades (+$8,425) and costs of +2 ticks (+$10,356).
  - All 81 nearby rules made money in 2021-25.
  - Every year from 2021 to 2026 made money.
- **2026 hangs on one trade.**
  - 2026 made +$754 on 58 trades. Without its best trade it is -$55; without the best 3 it is -$1,544.
  - FRESH (Oct 17-Dec 17) lost $1,210.
  - Decide at 09:40 or 09:50 instead of 09:45 and 2026 loses $1,395 / $1,378.
  - Skip or keep holiday half-days: that alone flips 2026 from +$754 to -$183 (section 9).
- **Luck test: luck level.** The opening drive was one of many rules tried, so we checked whether "best of the bunch" luck explains it
  (White's Reality Check, studentised).
  - Against every cell d-playbook and d-native tried: p 0.91 (260 eligible) and 0.96 (all 336).
  - Against only the 46 base rules (no sub-cells): p 0.43. Against only d-native's 36 versions: p 0.37.
  - Luck alone would give the best of 46 rules a t of about 2.0, and the best of 260 about 2.65. The opening drive's t is 2.11.
  - For comparison, IB extension (IBX) beats luck in the same test: p 0.008 / 0.04.
- **MFFU: weak on its own, and it hurts ATLAS.**
  - Alone: Builder 50K passes 31% (35 days), first payout 16%. Builder 25K passes 30%; Rapid 25K passes 21%.
  - Next to ATLAS: ATLAS's 2026 first-payout odds fall from 57% to 44% (Builder 50K) and from 77% to 65% (funded 25K).
  - **Do not add it to ATLAS.**
- **Crabel stretch ORB (watch item): still a near miss.**
  - Jul-Oct is -$417 and gets worse with costs (-$563 at +2 ticks).
  - ES lost $1,660 over Jul-Oct.
  - Luck test p 0.46-0.93.
  - It is logged next to the tracker, but it has no decision.

## Money (NQ 5m, $250 risk, $1.90 + 1 tick every fill, flat 15:55)
| | 2021-25 | 2026 H1 | Jul 1-Oct 16 | FRESH Oct 17-Dec 17 | all 2026 (to 12-22) |
|---|---|---|---|---|---|
| **Opening drive**: net $ (trades) | +11,406 (317) | +1,107 (23) | +493 (20) | -1,210 (14) | +754 (58) |
| $/month | **$226** | $187 | $140 | **-$604** | **$65** |
| PF | 1.33 | 1.42 | 1.21 | 0.69 | 1.08 |
| Crabel ORB-C native: net $ (trades) | +19,200 (988) | +2,996 (118) | **-417** (73) | +2,481 (40) | +5,515 (234) |
| $/month | $381 | $507 | -$119 | $1,238 | $473 |

Opening drive: **1.4 trades a week**, max drawdown **$2,884** (in 2026), win rate 45%, 1.6 micros on average. ORB-C: 4.6 trades a week, max drawdown $6,401.

## Parity
`forward/run.py --parity` reproduces d-native exactly: **+11,406 / +1,107 / +493 / -1,210** (OD) and +19,200 / +2,996 / -417 / +2,481 (ORB-C).
The trades files are identical (375 trades, sha 98d7048c685d4386; ORB-C 1,222). This lane's own copy of the signal code (with
tolerance / bar opened up for the neighbours) gives the same 375 trades.

## Red-team table
| check | Opening drive (OD-N template) | Crabel ORB-C native (watch) |
|---|---|---|
| numbers reproduce | yes, exactly | yes, exactly |
| look-ahead | none: ADR20 = the prior 20 days; signal at the 09:45 close, filled at the next bar's open; stop and target known at the signal | none (stretch = prior 10 days) |
| **Reality Check vs all d-playbook + d-native cells** (260 / 336) | t 2.11 ranked 6th; **p 0.91 / 0.96** | t 2.06 ranked 9th; p 0.93 |
| Reality Check vs 46 base rules / 36 d-native | **p 0.43 / 0.37** (null best t: median 2.0, top 5% 3.05) | p 0.46 |
| same test, the best rule (IBX) | p 0.008-0.05 (the only one that beats luck) | |
| drop best 1 / 3 / 5 trades, 2021-25 | +10,665 / +9,431 / +8,425 | +15,197 / +11,737 / +9,377 |
| drop best 1 / 3 / 5, 2026 H1 | +372 / **-565** / -1,231 | +1,346 / -546 / -2,307 |
| drop best 1 / 3 / 5, Jul-Oct | **-84** / -1,056 / -1,736 | -1,591 / -3,650 / -5,016 |
| drop best 1 / 3 / 5, all 2026 | **-55** / -1,544 / -2,715 | +3,042 / +179 / -2,053 |
| cost +1 tick every fill (2021-25 / all 2026) | +10,881 / +692, every period still > 0 | +18,130 / +5,281, Jul-Oct -490 |
| cost +2 ticks | +10,356 / +630, every period still > 0 | +17,060 / +5,047, Jul-Oct -563 |
| year by year (net $) | 2021 +668, 2022 +3,542, 2023 +507 (PF 1.05), 2024 +2,348, 2025 +4,340, 2026 +754: **all > 0** | 2021 -889, then +5,437 / +1,145 / +4,677 / +8,831 / +5,515 |
| ES on its own (2025-05..12-22) | +$1,385, PF 1.10, 114 trades; 2026 H1 +28, Jul-Oct +1,156, FRESH -524; +1 tick: +527 | +$3,302, PF 1.09; **Jul-Oct -1,660** |
| neighbours, 81 rules (threshold 0.075/0.10/0.125 x tolerance 0.03/0.05/0.075 x decision bar 09:40/09:45/09:50 x target 1.5/2/2.5R) | 2021-25 **81/81 > 0** (median +$11,900); Jul-Oct 81/81 > 0; 2026 H1 63/81; all 2026 56/81; **FRESH 7/81**; all four CG-1 periods 55/81 | stretch x0.75: every period > 0 (+$34k 2021-25); x1.25: Jul-Oct -1,152 |
| **the nearest neighbours** (same threshold and tolerance) | 09:40 bar: all 2026 **-1,395**; 09:50 bar: **-1,378**; 2.5R: **-525**. Only 1.5R / 2R at 09:45 keep 2026 > 0 | |
| fill one bar late (same stop and target prices) | 2021-25 +9,769, all 2026 +1,217 | |
| next 3 months lose (block bootstrap of days) | all-years pool **31%**; 2026 pool **44%** (5% worst -$2,398) | 31% / 35% |

## Regime map (net $ 2021-25 / 2026; tags from d-playbook)
- **Side:** long +5,290 / +463; short +6,116 / +291. Both sides work, so this is not just riding NQ's 2021-25 rise.
- **VIX:** 15-20 +6,825 / +979; 20-25 +726 / -834; <15 +1,026 / +1,366; >25 +2,829 / -758 (3 trades).
- **Gap:** small +2,905 / +2,021; medium +2,652 / +419; large +5,849 / **-1,686**. Large-gap days carried 2021-25 and lost in 2026.
- **Overnight range:** high +2,898 / **-2,612**; mid +5,000 / +1,675; low +3,508 / +1,690.
- **Prior day:** normal +10,907 / -1,330; trend +223 / +1,469. The bins swap places between periods: no stable regime to filter on.
- **Weekday:** Monday -850 in 2021-25 (PF 0.88), the only losing bin there.
- **News days:** +479 / -751 (16 / 7 trades).

These bins were looked at after the fact. **Do not filter on any of them.** That would be a new rule needing its own proof.

## 9. The addendum problem, and an engine gap
- **What happened.** d-playbook's opening drive as first written fired only 10 times in 5 years. Addendum A (commit 27015197) then
  allowed the 09:30-09:45 opposite extreme to sit 5% of ADR20 past the open. This came after the first run's results had been
  seen (the OPEN_DRIVE_A results themselves had not), and the numbers came from the earlier auction lane's OD rule (tolerance
  0.10 / 0.05).
- **What it does to the evidence.** The rule is not a blind pre-registration. It is the second try at a family with a known
  history here: auction OD (12-21), s-overnight O5, day-1215 ODR, BLITZ v2's opening-drive version, the idea mill's opening-drive
  trigger, d-native's OD-N / OD-T / OD-G. That is 8+ prior looks at opening drives on the same 2021-25 NQ data. So 2021-25 is not
  out of sample for this family. The only data that was out of sample is 2026, and there the edge is one trade and the nearest
  neighbours lose.
- **The engine gap.** d-playbook ran the same rule and made **-$183** in 2026; d-native made **+$754**. 375 of the trades match
  (median difference $0; three differ by a micro of sizing). The difference is **9 holiday / half-days that d-native skips**
  (fewer than 70 RTH bars: MLK, Presidents Day, Memorial Day, Juneteenth, Jul 3, the day after Thanksgiving). They netted -$806,
  -$696 of it in 2026 (2026-01-19 -$212, 2026-11-27 -$484). d-native set this filter for every version before any result, so it is
  legitimate and stays frozen in the tracker. But a filter that was not about the opening drive decides the sign of its 2026.

## MFFU (s-prop sim as s-combo-fwd used it, unchanged; 4,000 paths; $500 risk on a 50K, $250 on 25K; all years / 2026 only)
| set | account | pass eval | days to pass | first payout | owner $/month | EV per account (6 mo, minus price) |
|---|---|---|---|---|---|---|
| **Opening drive alone** | Builder 50K ($91.80) | **31% / 26%** | 35 / 37 | **16% / 12%** | $53 / $37 | +$228 / +$131 |
| | Builder 25K ($63) | 30% / 28% | 35 / 31 | 14% / 10% | $21 / $15 | +$65 / +$28 |
| | Rapid 25K ($97.20) | 21% / 14% | 38 / 38 | 7% / 4% | $16 / $9 | -$1 / -$44 |
| | Funded 25K from $0 | - | - | 46% / 36% (43 / 35 days) | $69 / $56 | +$413 / +$339 |
| Crabel ORB-C alone (watch) | Builder 50K | 36% / 35% | 19 / 21 | 12% / 12% | $48 / $50 | +$198 / +$209 |
| ATLAS alone (matches s-combo-fwd) | Builder 50K | 36% / 76% | 6 / 8 | 9% / **57%** | $45 / $543 | +$178 / +$3,168 |
| | Funded 25K | - | - | 24% / **77%** | $55 / $351 | +$329 / +$2,108 |
| **ATLAS + opening drive** | Builder 50K | 40% / 67% | 6 / 7 | 12% / **44%** | $59 / $408 | +$263 / +$2,355 |
| | Builder 25K | 39% / 69% | 6 / 8 | 11% / 44% (ATLAS alone 61%) | $28 / $193 | +$103 / +$1,094 |
| | Rapid 25K | 11% / 52% | 37 / 33 | 3% / 34% (ATLAS alone 46%) | $20 / $509 | +$21 / +$2,958 |
| | Funded 25K | - | - | 28% / **65%** | $73 / $290 | +$435 / +$1,740 |

**Adding it next to ATLAS:** all-years odds rise 3-4 points, but 2026 odds fall 12-17 points on every account (50K 57% -> 44%, funded
77% -> 65%). Same answer as s-combo-fwd's book A-: **do not add it to ATLAS.** In s-prop's terms: NO (no account reaches 50% alone).

## Forward paper tracker (set up)
`forward/run.py` follows the s-ibext-fwd pattern:
- **Frozen hashes** in `forward/frozen.json`: the rule (d-native ctx / iter_days / tmpl / od_signals / od_n), the simulator (engine
  arrays / sim_one / simulate / placebo + harness bars), and the ORB-C watch rule. Any edit stops the log (exit 2).
- **Start 2026-12-23.**
- **Parity passes** (+11,406 / +1,107 / +493 / -1,210).
- **Decision, pre-registered:**
  - At 40 forward trades: net > 0, PF >= 1.15, and forward placebo p < 0.10 for both random side and random time (1,000 draws each).
  - Early reject at -$2,000 after 20 trades.
  - Deadline 2027-12-31 (judged if it has 30 or more trades).
  - About 1.3 trades a week, so roughly 30 weeks (mid-2027).
- **Nightly:** added to research/runner/JOBS.md step 4.
- **Test run** with FWD_START=2026-10-17: 15 trades, -$846, placebo p 0.80 / 0.80, status RUNNING. The machinery works. Those days
  are before START and are not counted.

A pass is forward paper only, never live. Live still needs CLAUDE.md's proof.

## Verdicts
- **Opening drive (OD-N template): FRAGILE, not BROKEN.**
  - Why not BROKEN: the numbers reproduce, there is no look-ahead, every year 2021-26 is positive, 2021-25 holds without its best
    trades and with +2 ticks, all 81 neighbours are positive in 2021-25, and ES is positive.
  - Why FRAGILE: the luck test puts it at luck level (p 0.37-0.96), 2026 is one trade, the 5-minute neighbours lose 2026, FRESH
    loses, it was a post-first-look addendum in a heavily re-tested family, and a holiday filter sets its 2026 sign.
  - Forward paper only.
- **Crabel ORB-C native: watch only.** It fails CG-1 (Jul-Oct), the luck test is at luck level, and ES lost over Jul-Oct. It is
  logged in the tracker with no decision. Its x0.75 neighbour passes every period, but picking a neighbour after the fact is the
  same trap.

Re-run: `python -X utf8 research/foundry/s-opendrive-fwd/redteam.py`, `python -X utf8 research/foundry/s-opendrive-fwd/mffu.py`,
`python -X utf8 research/foundry/s-opendrive-fwd/forward/run.py [--parity]`.
