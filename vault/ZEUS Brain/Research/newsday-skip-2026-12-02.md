---
tags:
  - zeus/research
  - family/other
  - verdict/research
  - bot/zlarior
  - bot/atlas
type: "research"
date: "2026-12-02"
source: "research/writeups/newsday-skip-2026-12-02.md"
aliases:
  - "Tier-1 news days"
---

# Tier-1 news days

> [!abstract] Verdict: research
> (no status line)

**Full title:** Tier-1 news days: skip the release hour / RTH / whole day (ATLAS, LIT). RESULT 2026-12-02

## Summary

PAPER RESEARCH ONLY. Nothing live changed. Pre-registered `DESIGN.md` (commit 2c4340c0, before any run). Code: `cal.py`, `lit_news.py`, `atlas_news.py`, `verdict.py` -> `lit_results.json`, `atlas_results.json`, `verdict.json`. Replays: the 12-01 DOL study's live-identical copies. Re-checked here: LIT 638 trades with 0 mismatches; ATLAS EMA + S/R + MACD with 0 mismatches. Sessions through 2026-11-30 (LIT trades through 11-16). Costs in (base + general stress + a news-slippage stress that charges +8 ticks to every trade alive at release -5 to +15 min: 27 LIT and 42 ATLAS trades).

## Money first

### ATLAS (EMA + MACD + S/R, $500 a trade; $/month and PF; 25K = 2-week eval pass / fail %, funded first payout)
| | Jan-Jun 2026 | Jul-Nov 2026 | 2021-25 | 25K 2-wk pass H1 / H2 | Funded: mean first payout $ per path (3 mo) H1 / H2 / 21-25 |
|---|---|---|---|---|---|
| live | 4.6/wk, PF 2.58, $46,963, **$7,705/mo**, DD -$3,064 | 3.7/wk, PF 1.81, $16,785, **$3,234/mo**, DD -$5,367 | 5.7/wk, PF 0.83, -$1,514/mo, DD -$94,660 | 57.1 / 41.0 | $754 / $323 / $59 (paid 97% / 40% / 8%) |
| V1 release hour | same (0 trades cut) | $3,249/mo (1 cut) | -$1,501/mo (3 cut) | 57.1 / 41.0 | $754 / $323 / $59 |
| V2 RTH on Tier-1 date | PF 2.49, **$7,113/mo** (-$592), DD -$3,644 | PF 1.88, $3,399/mo (+$165) | -$1,460/mo | **49.6** / 41.0 | $775 / $504 / $77 |
| V3 whole day | 3.6/wk, PF 2.88, **$6,988/mo** (-$717) | PF 1.82, $2,631/mo (-$603) | -$1,078/mo, DD -$73,102 | **52.1** / **34.0** | $699 / $187 / $81 |
News-slippage stress $/month H1 / H2: live $7,682 / $3,207; V1 $7,682 / $3,228; V2 $7,090 / $3,372; V3 $6,988 / $2,631.
Trades removed (2026 H1 / H2): V2 6 (+$3,610) / 3 (-$855); V3 25 (+$4,373) / 16 (+$3,128). ATLAS news-day trades MADE money in both
2026 halves. Their PF 0.99 in the news hub comes from 2021-25, where they lost $22,245 (154 trades).

### LIT (live size; 50K two_week eval, 2-week pass / fail %)
| | Jan-Jun 2026 | Jul-Nov 2026 | 2021-25 | 50K 2-wk pass H1 / H2 |
|---|---|---|---|---|
| live | 3.1/wk, PF 4.74, $33,258, **$5,456/mo**, DD -$2,247 | 2.2/wk, PF 2.41, $8,815, **$1,698/mo**, DD -$1,466 | PF 0.96, -$85/mo | 42.9 / 33.0 (0 fails) |
| V4 release hour | identical (0 cut) | identical (0 cut) | 1 cut | same |
| V5 RTH on Tier-1 date | identical (0 cut) | identical (0 cut) | 5 cut, -$90/mo | same |
| V6 whole day | 2.5/wk, PF 5.19, **$4,510/mo** (-$946) | **1.7/wk**, PF 2.97, $1,827/mo (+$129) | -$16/mo | 46.2 / 35.0 |
LIT enters before the 08:30 release (London / pre-NY), so the release-hour and RTH filters do almost nothing. Skipping whole days
drops 15 Jan-Jun trades worth +$5,450 and falls under 2 trades a week in Jul-Nov.

### Statistics
One-sided sign-flip p on daily $ (Jul-Nov + 2021-25), then Holm over 6: V1 0.128 -> 0.64; V2 0.250 -> 0.75; V3 0.075 -> 0.45;
V4 0.49 -> 0.99; V5 0.65 -> 0.99; V6 0.17 -> 0.68. Nothing is significant.

### $ effect on the funded ATLAS 25K first payout
V1: $0. V2: +$21 / +$181 per path (H1 / Jul-Nov), but the median wait for the first payout goes from 21 to 56 sessions in Jul-Nov,
and the 2-week eval pass drops 57 -> 50% in Jan-Jun. V3: -$55 / -$136.

### 2021-25 coverage limit
The repo calendar has CPI / PPI only from Sep 2023 (3 each in 2023), so 2021-22 "Tier-1 days" are just FOMC plus NFP (from the
first-Friday rule). Days skipped per year: ATLAS V3 cut 5 / 21 / 33 / 52 / 43 trades in 2021-25 and 41 in 2026. The 2021-25 check
under-counts news days. That helps the skip variants (2021-25 is where news days lose), and they still fail in 2026 H1.

### Nearest lead (not a card)
ATLAS whole-day skip: smaller 2021-25 DD (-$94.7k -> -$73.1k), 0% 25K fails in Jan-Jun (3.4 -> 0), but -$717 / -$603 a month in
2026 and fewer 2-week passes. This is the same picture as the 11-26 N8. Re-test only once the 2021-22 CPI / PPI dates are in the calendar.

## Links

- Family: [[Family other]]
- Day: [[Day 2026-12-02]]
- Strategies: [[Zlarior (LIT)]], [[ATLAS]]
- Source: `research/writeups/newsday-skip-2026-12-02.md`
- Back to [[ZEUS Home]]
