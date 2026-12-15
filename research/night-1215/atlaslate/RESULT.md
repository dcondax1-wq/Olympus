# ATLAS late-entry problem: result (night-1215 lane atlaslate, 2026-12-15)

Pre-registered in `DESIGN.md` (commit d10716df) before any run. Code `late.py`, numbers `results.json`. Paper research only:
no engine, live model or config file touched; day-latefix read, not merged.

## Recommendation: E4, late entry with adverse-price protection
When ATLAS sees a 5m open late (45 to 120 s), it should still enter, but only through a marketable limit no more than
**min(2 NQ points, 10% of the stop distance)** from the open. It sizes from the actual fill against the unchanged structural
stop and needs at least 1:1 reward-to-risk left. If the price has already moved further than that, the signal expires and
the bot does not chase it. E4 passed every pre-registered gate in both 2026 halves. It made the most money in Jul-Dec, and a
stop-out can never be bigger than a normal planned loss.

- **Money:** today (E1) a late signal earns $0 because the bot skips it. Under E4, each late signal is worth about **$200-230 on
  average**. On the funded 25K at today's size ($301 risk), that comes to **+$750 to +$900 a month if 1 in 4 signals is seen
  late** (Jan-Jun $3,436 -> $4,340 a month, Jul-Dec $1,980 -> $2,734). If every signal were seen late: $3,439 / $2,951 a
  month, against $0 today.
- **Worst case on the funded 25K (room $752, day limit $600):** the biggest single stop-out is **$350** (central price) and
  **$328** (worst price in the minute). A two-loss day comes to about **$535**, which leaves about $217 of room. Not one 2026
  trade goes past $600 or $752.
- **Do NOT ship E2 without its resize.** 70945726 on its own (E2u) has a worst stop-out of $708 (central) and $980 (stress),
  with 3 trades past the $752 room. That confirms the red team's finding.

## The numbers: every 2026 ATLAS trade seen at +62 s (the PC's real late age), funded 25K at $301 a trade

| Variant | Span | Trades/wk | PF | Net $ | $/month | Max DD | Worst trade | Worst stop-out (central / stress) |
|---|---|---|---|---|---|---|---|---|
| E1 today (skip > 45 s) | H1 / H2 | 0 / 0 | - | $0 / $0 | $0 / $0 | - | - | - |
| E2 day-latefix (75 s, resized) | H1 | 4.02 | 3.25 | $27,027 | $4,434 | $1,216 | -$312 | $331 / $324 |
| | H2 | 3.01 | 3.18 | $15,774 | $2,807 | $1,279 | -$308 | $342 / $319 |
| E2u (75 s, not resized, reference) | H1 | 4.02 | 3.26 | $29,826 | $4,893 | $1,165 | -$408 | **$708 / $980** |
| | H2 | 3.01 | 2.89 | $16,121 | $2,869 | $1,633 | -$514 | $514 / $574 |
| E3 repaired pipeline (on time, 12 ticks) | H1 | 4.06 | 2.93 | $28,462 | $4,670 | $1,493 | -$379 | $412 / $412 |
| | H2 | 3.05 | 2.62 | $14,674 | $2,611 | $1,712 | -$418 | $439 / $439 |
| **E4 protected late entry** | H1 | 2.46 | 3.12 | $20,963 | $3,439 | $1,266 | -$350 | **$350 / $328** |
| | H2 | 1.82 | **4.65** | $16,584 | **$2,951** | $1,175 | -$309 | **$325 / $315** |

H1 = Jan-Jun 2026 (104 signals, 128 sessions). H2 = Jul 1-Dec 11 2026 (72 signals, 118 sessions). Population: 176 live
member signals (EMA, MACD, S/R) after the one-position rule and the max of 2 a day.

**Funded 25K from today** ($635 balance, room $752; 2,000 paths x 60 sessions; 1 signal in 4 late). E4 vs E1:
blow-up **13.6% vs 15.1%** (H1) and **9.8% vs 12.4%** (H2). First $1,350 payout reached 85.8% vs 83.5% and 86.0% vs 80.5%,
with the median at **6 vs 7 sessions** and **8 vs 10 sessions**. E4 is faster and safer.
**Builder 25K eval** (+$1,500 target, $1,000 trailing; 1 in 4 late): pass 83.3% vs 80.3% (H1) and 81.5% vs 72.8% (H2); median
days 8 vs 9 and 12 vs 13.
These account runs use a simplified model (room-based 0.4 sizing, the 2-loss shrink, $600 day stop, EOD trailing floor) and are
only meant for comparing the variants against each other.

## Why E4 and not E2
- Pick rule: both variants pass every gate. They recover money in both halves (late-trade PF 3.1-4.7, at least 1.3 required),
  and their worst stop-out stays at or under $600 in both central and stress pricing. The rule then picks the **higher Jul-Dec
  $/month: E4 $2,951 vs E2 $2,807**.
- The honest trade-off: E2 earns more in Jan-Jun (+$995 a month with every signal late; +$263 a month with 1 in 4 late). E4's
  2-point limit turns away 39% of the late signals, and in Jan-Jun those were often runners. In Jul-Dec E4 earns more and its
  funded blow-up rate is far lower when every signal is late (1.3% vs 7.3%).
- E4's loss is also bounded by design. A fill can never be more than 2 points worse than the signal, so it does not depend on
  the resize being exactly right.

## Robustness
- **Age:** E4 makes money at every late age tested. H1 / H2 $ a month: 50 s $3,526 / $3,034; 62 s $3,439 / $2,951; 75 s $3,340 /
  $2,719; 90 s $2,987 / $2,601; 120 s $2,623 / $2,060. E2 is not defined past 75 s.
- **Costs:** late slippage of +4 ticks costs E4 $84 / $69 a month. Stress pricing (filled at the minute's worst price) still
  leaves E4 at $2,053 / $1,873 a month, PF 2.65 / 4.69. E2 under stress: $3,164 / $1,950.
- **The price at +62 s:** the median move from the open is -0.6 points (back toward the open), the 90th percentile is +14.2 points
  against us, and the median stop is 45.5 points. 61% of late signals sit within E4's limit.
- **2021-25:** these years have only 5m bars, so a price at +45..+120 s cannot be read and E2 / E4 cannot be tested there.
  Taking every signal on time (E3) made PF 1.18 and $696 a month at 12 ticks (PF 1.30 at 6 ticks). Recovering late signals
  in a 2021-25-like market is worth little, but it is not a loss.
- **Data fix applied to all variants:** 11 stored ATLAS "HEDGE" rows exit far past their stop (up to -314 points on a 41-point
  stop). That cannot happen with a resting stop, so they are capped at the stop. Before the cap, every variant's H1 showed a
  fake -$1,900 trade. **Other ATLAS studies that read `tools/atlas_fills.units()` carry this artifact.** Worth a separate fix.

## Caveats (read before deciding)
1. **The late share is unknown.** The only count in the cloud is 12 late opens on 12-14, all at +62 s. The PC's real share needs
   the PC log ('ab' late holds per day). Monthly $ scales with that share.
2. **Late beats on-time in this model only because of the cost assumption.** On time = 12 ticks (3 real fills during the
   bar-close rush); late = price-now + 2 ticks. At 6 ticks on time, E3 is about equal to or better than E2 / E4. Treat
   "late ≈ on time", not "late is better".
3. **Prices inside a minute** are interpolated from 1m bars (no tick data), with the minute's worst price as the stress case.
4. **E4 needs a marketable LIMIT order.** The bot sends MARKET orders today. `engine/atlas_exec.py` (paper prototype, OFF) already
   builds limit entries. The lead wires it, and it goes to Sim101 first.
5. **Root cause:** the 60 s poll lands a few seconds before the new 5m bar exists. A re-poll at +5..+10 s when the 5m bar is
   missing would make most opens on time (E3) with no rule change. That is an engineering fix and complements E4.

## Verdict
**E4, behind a switch, Sim101 first.** It is a live-money change, so the owner decides (yes/no card). Keep MAX_AGE_S at 45 for
plain market entries. Do not land 70945726 without dd12db0d. If the owner says no, keep E1 (today) and fix the poll timing (E3).
