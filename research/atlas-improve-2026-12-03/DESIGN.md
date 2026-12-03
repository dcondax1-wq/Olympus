# ATLAS improve 2026-12-03: pre-registered design (PAPER RESEARCH ONLY, never live config)

Owner ask (2026-12-03): "Really focusing on our strategies too ... Atlas. See what we can do to keep improving, learning the market."

Checked first (docs/TESTED_AND_REJECTED.md), so NOT repeated: news-day handling (V1-V3 2026-12-02), time stops / 60-min stop
(exits round), payout-protective funded sizing + day caps + skip-after-losing-day (atlas_health 2026-11-18, atlasfund),
bias filter, P(win) / room-to-target context (edge-context 2026-12-02), member weights from recent trades + member agreement
(ab_edge 2026-10-30), dead hours / SB hours / London skip, VIX < 15, chop-day flag, DOL targets / learned exits.

## Trades and money (same engine as research/edge-context-2026-12-02/run_atlas.py)
Identity-checked live member replays (EMA, MACD, S/R) from research/dol-targets-2026-12-01/atlas_run.py, $500 risk a trade,
real ATLAS costs (entry + stop slippage, commission). A rule only sets a per-trade multiplier m (0 = skip) from facts known
BEFORE the entry (5m bars closed before entry; daily bars strictly before the session). Spans: Jan-Jun 2026, Jul-Nov 2026,
2021-25. Plus the 25K combined path (tools/atlas.score, LIT units fixed): 2-week pass, funded paid share in 3 months,
first-payout sessions, blown share.

## Candidates (5, fixed before the run)
- **D1 draw already taken (skip):** long skipped when the session high (18:00 -> last closed 5m bar) is already above the
  prior day's high; short skipped when the session low is already below the prior day's low. (The draw in the trade's
  direction is gone.)
- **D2 opposite pool swept (x1.25):** long x1.25 when the session low already took the prior day's low (sell-side swept,
  draw now up); short mirrored.
- **W1 weekly brake (x0.5):** once the ISO week's CLOSED ATLAS $ (at $500, trades that exited before this entry) is <= -$1,000,
  the rest of that week's trades x0.5.
- **R1 lane weighting by regime:** 10-day efficiency ratio of daily closes before the session (|C-1 - C-11| / sum|dC|);
  tertile cuts fixed from all daily history 2021-2025 (no outcomes used). Top tertile (trend): EMA x1.25, S/R x0.75;
  bottom tertile (range): EMA x0.75, S/R x1.25; MACD x1.
- **X1 extension skip:** skip when price at entry has already moved > 1.0 x ATR14 from the session open in the trade's
  direction (late, stretched entry).

## PASS rule (all must hold)
1. $/month better than live in ALL three spans (Jan-Jun 2026, Jul-Nov 2026, 2021-25), costs in.
2. Max drawdown not worse than live by more than 10% in any span.
3. Trades/week not above live (sizing rules) / not below 2.0 a week in 2026 halves (filters).
4. 25K path: 2-week pass not lower in either 2026 half; funded paid share in 3 months not lower in either 2026 half.
5. Paired sign-flip permutation p on daily $ (Jul-Nov 2026 + 2021-25 sessions) with Holm over the 5 candidates < 0.05.
Anything else = FAIL -> TESTED_AND_REJECTED. A PASS is a paper lead only (owner card), never applied to live config here.
