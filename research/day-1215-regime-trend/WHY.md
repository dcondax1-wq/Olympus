# WHY: when and why intraday trend / momentum setups work (sources -> testable hypotheses)

Full source notes with links and what was verified: `WHY_sources.md`. The hypotheses below were frozen in `DESIGN.md`
(commit 45b7120f1) BEFORE any result. The last column is what NQ 2025-26 out-of-sample actually showed (from RESULT.md).

## What the research says, in plain words
1. **The effect is real but small and conditional.** First half-hour (prior close -> 10:00) predicts the last half-hour on SPY
   1993-2013 with R² 1.6% (Gao, Han, Li, Zhou, JFE 2018). It is much stronger on high-volatility, high-volume, recession and
   FOMC/CPI days (R² 3.3% top vol tercile, 11% on FOMC days).
2. **Why: dealer hedging.** When options dealers are short gamma (prior-day net gamma < 0) they must buy rallies and sell drops,
   which pushes the move into the close. S&P futures 1996-2020: momentum beta 6.63 (t 4.8) on negative-gamma days, 0.82 (t 1.0,
   nothing) on positive-gamma days (Baltussen, Da, Lammers, Martens, JFE 2021). Leveraged-ETF rebalancing adds to it.
3. **It decayed after it was published.** Rosa (J. Futures Markets 2022): the overnight -> last-half-hour predictability
   "disappears out of sample". A practitioner replication of the famous 5-min ORB paper got "gross reproduced, net zero".
4. **0DTE changed the tape in 2023-24.** 0DTE went from ~5% of SPX volume (2016) to >50% (2023) and 59-62% (2025). JPM, Nomura
   and Bloomberg described a "reversal-ridden" market: morning moves fade, and AM/PM same-direction days "plummeted". Cboe and BIS
   say dealers' net 0DTE gamma is small, so the dampening is debated, but the chop was widely reported.
5. **Trend days came back in stress:** Aug 5 2024 (VIX ~65 pre-market) and the April 2025 tariff crash (record options volume, a
   record 3.5M MNQ contracts on Apr 7). These were negative-gamma episodes.
6. **Event days have big ranges, but they can reverse** (CPI Oct 13 2022: -2.4% open to +2.6% close). The pre-FOMC drift is gone
   after 2015 (Kurov et al.).
7. **NQ in 2025-26** trades at 20-26k, so the same % move is many more points. Stops and targets must scale with ADR, which every
   setup here does.

## Hypotheses (pre-registered) and what our data said
| id | gate (known before entry) | literature sign | source | NQ OOS 2025-01..2026-12 (mean $/trade per micro, favoured vs opposite bucket) |
|---|---|---|---|---|
| H1 | prior-day GEX below its 1-year median (low dealer gamma) | trend stronger | Baltussen et al. 2021; SqueezeMetrics | **Wrong way** for HPX (-1 vs +29), ODR (-53 vs +85), IBX, IMOM |
| H2 | prior VIX >= 20 | trend stronger | Gao et al. 2018; Li-Sakkas-Urquhart 2022 | **Wrong way** for HPX (-47 vs +31), IMOM, ODR, IBX |
| H3 | VIX / VIX3M >= 0.95 (stress term structure) | trend stronger | inferred (no direct study) | **Wrong way** for HPX, IMOM, IBX; flat for ODR |
| H4 | CPI / NFP / FOMC day | trend stronger | Gao et al. (FOMC R² 11%) | Mixed; small samples (8-59 trades). IMOM +21 vs -6, ODR -144 vs +35 |
| H5 | overnight range / ADR below its 1-year median (quiet night) | trend stronger | compression -> expansion (practitioner); not in the papers | **Held** for HPX (+27 vs +8), IMOM (0 vs -5), **ODR (+94 vs -38)**; not IBX |
| H6 | ADR5 / ADR20 > 1 (ranges expanding) | trend stronger | volatility clustering (Gao; Zarattini) | Weak / mixed |
| H7 | big opening gap (>= 1-year median, in ADR units) | trend stronger | Gao (r1 includes the gap) | **Wrong way** for ODR (-31 vs +115); flat elsewhere |
| H8 | the setup's own last 3 months net > 0 ("in season") | persistence | regime persistence | Held for ODR / IMOM, wrong for HPX; not enough on its own |

**The surprise:** the textbook "trend on stress days" gates (low gamma, high VIX, inverted term structure) went the **wrong way** on
NQ in 2025-26. The stress months (Apr 2025 VIX 32, Mar 2026 VIX 25, Nov 2026 VIX 23) were whipsaw months for these rules
(headline-driven V-reversals), not clean trend days. The one gate that held across three of the four momentum setups is the
**quiet overnight**: when the overnight session did not already use up the range, the morning drive carried.
