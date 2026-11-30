# Factory batch `example` (2026-11-30 08:47 ET)

2 specs; Holm across the batch on the direction-flip placebo p (hold-out = Jul-Nov 2026 + 2021-25).

| spec | verdict | Jan-Jun net / PF | Jul-Nov net / PF | 2021-25 net / PF | trades/wk | $/month (Jul-Nov) | 50K pass % (Jul-Nov) | p / Holm p | adds |
|---|---|---|---|---|---|---|---|---|---|
| [orb_breakout](orb_breakout/CARD.md) | **NO** | $3,305 / 1.22 | $124 / 1.01 | $-16,475 / 0.89 | 3.7 | $24 | 2.8 | 0.3992 / 0.7984 | False |
| [vwap_fade](vwap_fade/CARD.md) | **NO** | $-1,660 / 0.87 | $1,027 / 1.13 | $-21,254 / 0.8 | 3.43 | $200 | 0.0 | 0.8483 / 0.8483 | False |

## Ready lines for docs/TESTED_AND_REJECTED.md (NO verdicts)

- **Factory: orb_breakout (2026-11-30, `research/factory/orb_breakout/CARD.md`, pre-registered 4 variants, picked on Jan-Jun):** The first 5m close outside the NY opening range (09:30) starts a trend leg; stop 1 tick beyond the breakout bar's other extreme, one target in R. PF / net Jan-Jun 1.22 / $3,305, Jul-Nov 1.01 / $124, 2021-25 0.89 / $-16,475; 3.7 trades/wk; placebo p 0.7984. NO: CHECK Jul-Nov fails (net $124, PF 1.01); 2021-25 fails (net $-16,475, PF 0.89); placebo p 0.7984 (Holm) not < 0.05; does not add to LIT+ATLAS (Sharpe / net-over-DD not better on the hold-outs).
- **Factory: vwap_fade (2026-11-30, `research/factory/vwap_fade/CARD.md`, pre-registered 4 variants, picked on Jan-Jun):** A 5m bar that pokes outside the RTH VWAP +-k sd band and the next close back inside is a failed extension; fade it to VWAP with the stop 1 tick beyond the poke's extreme. PF / net Jan-Jun 0.87 / $-1,660, Jul-Nov 1.13 / $1,027, 2021-25 0.8 / $-21,254; 3.43 trades/wk; placebo p 0.8483. NO: PICK Jan-Jun not good enough (net $-1,660, PF 0.87); 2021-25 fails (net $-21,254, PF 0.8); placebo p 0.8483 (Holm) not < 0.05; does not add to LIT+ATLAS (Sharpe / net-over-DD not better on the hold-outs).
