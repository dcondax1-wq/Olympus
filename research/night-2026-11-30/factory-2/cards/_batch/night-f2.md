# Factory batch `night-f2` (2026-11-30 22:40 ET)

4 specs; Holm across the batch on the direction-flip placebo p (hold-out = Jul-Nov 2026 + 2021-25).

| spec | verdict | Jan-Jun net / PF | Jul-Nov net / PF | 2021-25 net / PF | trades/wk | $/month (Jul-Nov) | 50K pass % (Jul-Nov) | p / Holm p | adds |
|---|---|---|---|---|---|---|---|---|---|
| [brooks_h2_5m](brooks_h2_5m/CARD.md) | **NO** | $4,315 / 1.57 | $-5,650 / 0.44 | $1,554 / 1.02 | 1.81 | $-1,099 | 0.0 | 0.4631 / 0.5448 | False |
| [fisher_acd_cpr](fisher_acd_cpr/CARD.md) | **WATCH** | $2,496 / 1.25 | $1,022 / 1.16 | $21,495 / 1.21 | 1.85 | $199 | 0.0 | 0.0359 / 0.1436 | False |
| [holy_grail_15m](holy_grail_15m/CARD.md) | **WATCH** | $4,917 / 1.79 | $5,565 / 3.73 | $-3,610 / 0.95 | 0.88 | $1,082 | 63.9 | 0.1816 / 0.5448 | False |
| [vix_stretch_long](vix_stretch_long/CARD.md) | **NO** | $1,132 / 99.0 | $-129 / 0.0 | $657 / 1.34 | 0.05 | $-25 | 0.0 | 0.1956 / 0.5448 | False |

## Ready lines for docs/TESTED_AND_REJECTED.md (NO verdicts)

- **Factory: brooks_h2_5m (2026-11-30, `research/factory/brooks_h2_5m/CARD.md`, pre-registered 4 variants, picked on Jan-Jun):** In a clean 5m NQ trend (rising EMA20, most closes above it) the second leg of a two-legged pullback near the EMA20 (Brooks H2/L2, strong signal bar) resumes the trend; stop 1 tick beyond the pullback extreme. PF / net Jan-Jun 1.57 / $4,315, Jul-Nov 0.44 / $-5,650, 2021-25 1.02 / $1,554; 1.81 trades/wk; placebo p 0.5448. NO: CHECK Jul-Nov fails (net $-5,650, PF 0.44); 2021-25 fails (net $1,554, PF 1.02); placebo p 0.5448 (Holm) not < 0.05; does not add to LIT+ATLAS (Sharpe / net-over-DD not better on the hold-outs).
- **Factory: vix_stretch_long (2026-11-30, `research/factory/vix_stretch_long/CARD.md`, pre-registered 4 variants, picked on Jan-Jun):** After a VIX panic (3 closes >= 5% over its 10-day SMA, or a +15% day) index futures mean-revert up; buying the first close above the 09:30-10:00 range waits for buyers and keeps the stop below the day's low. PF / net Jan-Jun 99.0 / $1,132, Jul-Nov 0.0 / $-129, 2021-25 1.34 / $657; 0.05 trades/wk; placebo p 0.5448. NO: PICK Jan-Jun not good enough (net $1,132, PF 99.0); CHECK Jul-Nov fails (net $-129, PF 0.0); 0.05 trades/week on CHECK (want 1.5-5, owner 2-4); placebo p 0.5448 (Holm) not < 0.05; does not add to LIT+ATLAS (Sharpe / net-over-DD not better on the hold-outs).
