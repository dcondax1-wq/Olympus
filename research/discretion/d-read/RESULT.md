# Morning plan (d-read): result — 2026-12-23

Rules fixed first: `PREREG.md` (commit 4211b068, sha256 8b93f3e9…0bb0). Re-run: `python -X utf8 research/discretion/d-read/plan.py` (~5 s)
-> `results.json` (every number), `trades.csv`. Research only, trading OFF, no bot or engine file touched.

Plan made at **09:15 ET** from: overnight high/low/position/size, prior-day high/low/close/type/range, gap, VIX, VXN/VIX,
VIX change, GEX, news calendar, weekday, NQ vs ES overnight. Walk-forward: each day is forecast only from days before it
(counts shrunk toward the base rate). Graded on **971 days 2022-02..2025-12 (P1)** and **244 days 2026 (P2)**
(first 60 days + ADR/tercile warm-up are not graded).

## Accuracy vs base rate
Brier skill = how much better than always saying the base rate (+ = better). "Kept" = better in P1 (p<0.05) and in P2.

| plan part | P1 base | P1 plan | P2 base | P2 plan | carries info? |
|---|---|---|---|---|---|
| **Bias** (close above open) right % | 52.7% | 48.1% (skill -5%) | 49.2% | 49.2% (skill -4%) | **NO.** None of the 13 inputs beat the base rate in either period. Direction is a coin flip. |
| **Scenario** (4 kinds) top one happened % | 35.6% | lean 48.9% (skill +4.9%) | 38.9% | lean 54.9% (skill +10.3%) | **YES** — gap, open location, overnight position, overnight size |
| Scenario, only when plan's top pick >= 55% | | 54% (579 days) | | 61% (166 days) | |
| **Level reached** (PDH/PDL/PDC/ONH/ONL) right % | 54.8% | lean 69.8% (skill +17.8%) | 49.3% | lean 71.9% (skill +20.7%) | **YES** — distance, level x gap side, gap, open location, overnight size |
| Level reached, distance alone | | skill +24.9% | | skill +26.9% | best single input (beats the stacked plan) |
| **Level reaction** on first touch (reject vs break) right % | 66.3% | 65.7% (skill -2%) | 64.2% | 64.2% (skill -1%) | **NO.** Breaks ~65%, rejects ~35% (0.15 ADR back vs 0.10 ADR through), whatever the conditions |
| **Day size** band (p25-p75) coverage, target 50% | 49.6% | 51.5% (pinball +4.9%, p 1e-9) | 49.2% | 51.6% (+5.8%, p 0.001) | small YES (overnight size, VIX, event) |

Noise (no information in either period, or failed one): prior-day type, prior range, VIX level, VXN/VIX, VIX change, GEX,
news day, weekday — for every part. NQ-vs-ES overnight was strong in 2026 (scenario skill +8.5%) but ES data starts 2025-04,
so it could not pass the P1 test: **candidate only**.

Stacking every reason (the full 13-input plan) was WORSE than the lean plan everywhere and worse than the base rate for bias:
adding weak reasons over-counts. Level probabilities are over-confident at the ends (says 92% -> 80-82% happen; says 6% -> 20-24% happen).

## Versus the existing read (dayplan hub, 09:25 cut, logistic model) — same days, raw Brier (lower = better)

| level | P1 hub | P1 mine | P2 hub | P2 mine | better |
|---|---|---|---|---|---|
| PDH taken | 0.176 | 0.217 | 0.146 | 0.154 | hub |
| PDL taken | 0.178 | 0.187 | 0.140 | 0.166 | hub |
| ONH taken | 0.186 | 0.212 | 0.200 | 0.232 | hub |
| ONL taken | 0.205 | 0.235 | 0.192 | 0.231 | hub |
| Gap fill (PDC) | 0.231 | **0.228** | 0.213 | **0.206** | mine, both periods (small) |

The hub stays the level forecaster. Mine adds what it does not have: the scenario call and the honest "no bias" result.
Nothing in the hub was changed.

## A+ day (pre-registered) — FAILED
A+ = the most likely unreached level 0.10-0.35 ADR from the open has plan probability >= 75% and no stand-aside flag;
trade from the 09:30 open toward it, stop the same distance the other way, 1 pt cost.

| | trades | per week | win % | PF | net $ / MNQ | $ / month / MNQ | max DD / MNQ |
|---|---|---|---|---|---|---|---|
| A+ P1 | 495 | 2.4 | 52.1% | 1.03 | +$680 | +$15 | $1,701 |
| A+ P2 | 92 | 1.8 | 43.5% | 0.74 | -$2,305 | -$201 | $3,447 |
| all candidates P1 / P2 | 816 / 197 | 4.0 / 3.9 | 52.7% / 46.2% | 1.08 / 0.87 | +$3,207 / -$2,425 | | |

The target level IS reached 71% (P1) / 65% (P2) of A+ days (post-hoc), but price hits an equal-size stop first too often.
**A level being likely to trade is not an entry.** Stand-aside flags (FOMC, overnight > 1 ADR, VIX +15%) did not help:
flagged days were not worse. No A+ definition with an edge exists here; none is proposed.

## The plan template (only the parts that work)
1. **No bias.** Write "direction: unknown". Not one pre-open input predicts the close vs the open (2022-25 or 2026).
2. **Scenario from where price sits in the overnight range at 09:15** (best single input):
   top third -> overnight HIGH taken, low not: 57% / 60% (normal 37-39%); bottom third -> overnight LOW taken, high not:
   56% / 72%; middle -> no call (34/34/30). Gap side and open outside yesterday's range point the same way.
3. **Levels ranked by distance** (in ADR from the 09:15 price): < 0.25 ADR reached 83% / 80%; 0.25-0.6: 48% / 54%;
   > 0.6: 21% / 18%. Gap side shifts it: the overnight extreme on the gap side 70-79%, against it 35-47%;
   yesterday's high/low against the gap 34-42%; small gap -> prior close touched 91-93%.
4. **Expect a break, not a bounce,** on the first touch of any of these levels (breaks ~65%). Do not plan fades at levels.
5. **Size of day:** the 20-day ADR band, nudged up for a big overnight / high VIX / event day.
6. **No A+ trade and no stand-aside rule** come out of the pre-open data. Entries must come from what happens after 09:30.

(Template rates = P1 / P2 actual frequencies.)
