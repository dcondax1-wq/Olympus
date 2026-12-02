# Tier-1 news days: skip the release hour / the RTH session / the whole day (ATLAS, LIT)
PRE-REGISTERED 2026-12-02, committed BEFORE any variant number was computed. Research only, paper. Nothing live changes.

## Why
Today's news hub (branch brain-news, costs in): LIT on CPI/NFP/PPI/FOMC days +0.03R a trade, PF 1.26 (n 73) vs PF 1.42 on other days;
ATLAS PF 0.99 (n 146) vs PF 1.29. Is there money in sitting out (part of) those days?

## Checked first (docs/TESTED_AND_REJECTED.md)
- REJECTED, not new: whole Tier-1 day skip for LIT (N7) and ATLAS (N8), news-day playbook 2026-11-26 (ATLAS fewer fails but
  -$1,038 / -$832 a month in 2026). FOMC-day sit-out / half for LIT and ATLAS, holidays 2026-11-21. Flat 2-3 min before CPI/jobs/
  PPI/FOMC (ZEUS lab 11-18, lit-more-money). "Tier-1 news day: only setups after the release" (LIT). News playbooks E1-E4, N1-N6.
- NOT tested before: (a) no new entries in the release hour only; (b) no entries in the RTH session (09:30-16:00) of a Tier-1 day,
  Asia / London still trade. FOMC-only is NOT re-run (already rejected).
- The whole-day skip IS re-run once (V3 / V6) because the 11-26 run used older replays (blitzv2 loaders) and today's 0-mismatch
  replays differ; it is counted in the family and judged by the same rule, so a re-run cannot "rescue" it cheaply.

## Data and trades
- Trades = the live-identical replays of research/dol-targets-2026-12-01 (rule "live" only): LIT = lit_final live run re-walked by
  a copy of tools/lit_edge.manage; ATLAS = EMA (ema_lon_vix), MACD (macd_sweep), S/R (sr_nyreclaim) research copies. Each must show
  0 identity mismatches vs the live simulators (re-checked and reported); otherwise the run stops.
- Calendar: data/news/events.csv. Tier-1 = CPI, NFP, PPI (08:30 ET) and FOMC rate decision (14:00 ET). NFP 2021-23 gaps filled only
  by the BLS first-Friday rule (known in advance), as in research/news. CPI / PPI exist only from Sep 2023 (3 each in 2023, full
  2024-26): in 2021-25 the 2021-22 "Tier-1 days" are FOMC + NFP only, so the 2021-25 check under-counts skipped days (reported:
  number of event days and of removed trades per year).
- Clock: entry time in America/New_York. A trade belongs to an event if its ET entry date equals the event date.

## Variants (6, fixed now; the filter only REMOVES trades, nothing else changes; ATLAS = all 3 members together)
- V1 ATLAS release hour: no entry with ET time in [release - 5 min, release + 60 min) on a Tier-1 date
  (08:25-09:30 for CPI/NFP/PPI, 13:55-15:00 for FOMC).
- V2 ATLAS RTH: no entry 09:30-16:00 ET on a Tier-1 date (overnight / London entries kept).
- V3 ATLAS whole day: no trade whose trade day ("day" field) or ET entry date is a Tier-1 date (re-run of the 11-26 N8).
- V4 / V5 / V6: the same three for LIT.

## Costs
Base = the DOL study's cost overlays (LIT: +1 tick entry, +1 tick on non-target exits, commission; ATLAS: ENTRY_X / EXIT_X / COMM of
atlas_run.py). News-slippage stress: on top of the base, every trade whose life [entry, exit] overlaps [release - 5 min, release +
15 min] on a Tier-1 date pays 8 ticks more (4 entry + 4 exit = 2.0 points a contract), plus the general stress of each run.
Both the live model and the variants are scored with the same stress.

## Numbers reported (each variant vs live, same table)
Trades/week, PF, net $, $/month, max DD $ for Jan-Jun 2026 / Jul-Nov 2026 / 2021-25 (LIT at live LIT size; ATLAS at $500 a trade);
LIT 50K eval (two_week, room_f 0.4): 2-week pass / fail %, median days; ATLAS 25K (tools/atlas score, members EMA+MD+SR, with LIT
units as in the DOL run): 2-week pass / dead %, $/month, and the funded 25K first payout: % of 63-session paths that get a first
payout, median sessions to it, and the mean first payout $ (0 when none) per path. Removed trades per span and their net $.

## Judge (fixed now)
Pick on Jan-Jun 2026: a variant is picked only if its $/month is higher than live in Jan-Jun. PASS only if, at base costs:
$/month higher than live in Jan-Jun 2026 AND Jul-Nov 2026, AND 2021-25 $/month not lower than live, AND still higher in both 2026
halves under the news-slippage stress, AND the eval pass rate (LIT 50K / ATLAS 25K 2-week) not lower in either 2026 half,
AND trades/week stays 2-4 for LIT (ATLAS: no lower bound tighter than today's), AND Holm-adjusted p < 0.05 across the 6 variants,
p = one-sided sign-flip permutation of daily $ differences (variant - live) over Jul-Nov 2026 + 2021-25 sessions (10,000 flips, seed 7).
A pass is a yes/no card for the owner; nothing live changes here.
