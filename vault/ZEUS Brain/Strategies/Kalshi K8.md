---
tags:
  - zeus/strategy
  - bot/kalshi
  - market/kalshi
type: "strategy"
key: "k8"
---

# Kalshi K8

> [!abstract] Kalshi gold / silver range legs at fixed times (research/kalshi_edge_K8).

## Legs

- [[K8 leg 05.15 down gold|05:15 down gold]]: 77 bets, won 72.7%, +$435
- [[K8 leg 05.15 down silver|05:15 down silver]]: 76 bets, won 63.2%, +$230
- [[K8 leg 16.00 down gold|16:00 down gold]]: 78 bets, won 70.5%, +$415
- [[K8 leg 16.00 down silver|16:00 down silver]]: 78 bets, won 74.4%, +$442
- [[K8 leg 16.45 up gold|16:45 up gold]]: 78 bets, won 65.4%, +$258
- [[K8 leg 16.45 up silver|16:45 up silver]]: 78 bets, won 74.4%, +$452

## Performance by period

| Span | Bets | Won | Net |
|---|---|---|---|
| 2026-08-03 to 2026-11-18 | 465 | 70.1% | +$2,234 |

## Why it wins and loses

- 465 bets 2026-08-03 to 2026-11-18: 70% won, +$2,234 at $15 a bet. A loss costs $15.27, a win pays $13.36: K8 wins by being right often, not big.
- Why it wins: the cheap fills. Bets bought under 50c made +$1,106 of the +$2,234 (64% won, $18.25 a win); at 60c+ they win 83% but pay $7.87, +$307 in total. A price creeping up is the real threat.
- Why it loses: gold and silver of the same window move together. Of 232 windows both won 139 and both lost 45 times: the 6 legs are closer to 3 bets a day, so a bad day costs 2 x $15.
- Held-out weeks (test): 68% won, +$945; 2 of 16 weeks lost money, the newest week -$74.

## Tested and rejected

> [!failure]- 2026-12-29 The old Kalshi bot's rules on Nov 11 - Dec 28 ...
> 2026-12-29 The old Kalshi bot's rules on Nov 11 - Dec 28 (`research/kalshi29-oldbot/`, PREREG first): Bitcoin hourly 97-98c 1,031 bets -$25.19, 90-94c 969 bets -$100.66, 15-minute favourites 2,853 bets +$54.89 on $16,553 staked (+$11.14 one minute later). FAIL, no log.

> [!failure]- 2026-12-28 Who earns by waiting on Kalshi
> 2026-12-28 Who earns by waiting on Kalshi (`research/kalshi28-makermap/`, 368,000 sampled public trades Nov 18 - Dec 26, 1,871 series, 32 groups by kind and price, rules first): about 0 everywhere. The one group over the bar, 80-99c favourites in 15-minute currency and Treasury yield markets, failed on every window since Nov 20 (`research/kalshi28-fx15/RESULT.md`, 19,267 windows): resting at the bid -1.42c a contract (14,367 bets), paying the ask -1.51c, underdogs worse. Luck of a small sample.

> [!failure]- 2026-12-28 Quoting both sides of Kalshi's 15-minute coin markets with our own ...
> 2026-12-28 Quoting both sides of Kalshi's 15-minute coin markets with our own fair price (`research/kalshi28-quoter/RESULT.md`, 302 real BTC / ETH / SOL / XRP markets Nov 20 - Dec 27, every public trade, 48 versions, rules first): 48 of 48 lose in both halves, -0.6c to -6.3c a contract in the second; our price was as good as the market's, speed decides (BTC -1.42c at 3 s, -0.63c at 1 s, -0.06c with no delay). A speed race we do not win.

> [!failure]- 2026-12-28 Bitcoin 15-minute, a model trained on 5 years of windows against ...
> 2026-12-28 Bitcoin 15-minute, a model trained on 5 years of windows against Kalshi's price (`research/kalshi28-btc15/`, first exam, 6 versions, 9,489 windows Sep 18 - Dec 27): Kalshi's price is better at every minute left, all 6 fail (-1.4c to -0.1c a contract in the check block). Streaks do reverse (55% after 3 the same way, 2021-26) but Kalshi's price already holds it. **Big exam (8,137 unseen windows Dec 2025 - Sep 2026, two frozen rules, read once 15:30 ET): both fail.** Pay the ask -1.75c a contract (3,800 bets, p 0.99, about -$181 a month at 10 contracts, drop $860); patient at the bid -1.17c (7,805 bets, about -$322 a month, drop $1,269). The signal beats a random side by 1.2c, ...

> [!failure]- Selling Kalshi parlays / combos
> 60,002 real parlays: buyers lose 19c per $1 (10c by money), the seller side wins on both halves of the days. But our own offer (legs' fair price +3 to +20%) wins only the bets the fast desks avoid: picked +5% = +5.6% even days, -4.3% odd days per $1 locked. The first price is just 4-7% above fair. Closed; same-game parlays not tested.

> [!failure]- Kalshi K8 most profitable conditions
> 0 win; the live set (gold DOWN 05:15, gold + silver UP 16:45, <= 70c, every weekday) stays: +$96.59 / +$132.72 / +$18.93. Leg sets (30; PICK winner g5+s5+s16+s17 +$141 -> CHECK +$65, silver 05:15 51% / 33% won), weekday (20; skip Fri -> CHECK +$120), ask caps 50-65c / floors 40-45c (6), 24 h volatility terciles (2), 24 h / 5-day trend with/against (4), holiday-adjacent / month ends / bond holidays (3), cheaper of the 16:45 pair (1): none better in both halves. Near-miss, not wired: drop gold 05:15 on Fridays (8 of 18 won; +$4.6 both halves, +$7.4 forward, 7% luck among 15 cells, ~+$2/month).
> Write-ups: [[kalshi-k8-conditions-2026-12-07|K8 on its most profitable conditions]]

> [!failure]- **Kalshi K8 better edge
> **Kalshi K8 better edge (2026-11-20 night-kalshi8, `research/writeups/kalshi-k8-monday-2026-11-20.md`, `research/kalshi_k8_monday/edge.py`, 84 variants, one-sided Bonferroni t >= 3.24 found on Aug 3-Oct 21, checked on the held-out Oct 22-Nov 19, $2.50 bets, the +20 s tape price, verify.py fees): NOTHING passed. Entry +10 s pays 0.15-0.5c MORE than +20 s (-2% to -3% per $1), +40 s pays 0.8c more and misses 19% of fills: +20 s stays. Price caps 50-60c per leg (30): the skipped dearer bets still made +19% to +53% per $1 in the find weeks (only gold 16:15 above 60c lost, 8 bets). Leg filters from the metals' own path on Kalshi's settles (48: previous quarter hour, 4-hour move, the session ...
> Write-ups: [[kalshi-k8-monday-2026-11-20|Kalshi K8 for a $55 account, ready by Monday 6 PM]]


## Write-ups

| Date | Write-up | Verdict |
|---|---|---|
| 2026-12-07 | [[kalshi-k8-conditions-2026-12-07\|K8 on its most profitable conditions]] | research |
| 2026-11-21 | [[kalshi-k8-live-2026-11-21\|K8 goes live Monday]] | research |
| 2026-11-20 | [[kalshi-k8-monday-2026-11-20\|Kalshi K8 for a $55 account, ready by Monday 6 PM]] | research |
| 2026-11-20 | [[fleet-plan-2026-11-20\|Fleet plan to June 2027]] | research |
| 2026-11-19 | [[kalshi-red-team-K8-2026-11-19\|Kalshi red team on K8]] | research |
| 2026-11-19 | [[kalshi-metals-2026-11-19\|Kalshi K8 commodities]] | research |
| 2026-11-19 | [[kalshi-edge-K7-2026-11-18\|Kalshi K7]] | rejected |
| 2026-11-19 | [[kalshi-edge-K6-2026-11-18\|Kalshi edge, team K6]] | rejected |
| 2026-11-18 | [[kalshi-red-team-2026-11-18\|Kalshi red team, the liquidity-rewards lead checked from raw data]] | research |
| 2026-11-18 | [[kalshi-best-shot-rewards-2026-11-18\|Kalshi best shot]] | rejected |
| 2026-11-17 | [[kalshi-rewards-backtest-2026-11-17\|Kalshi liquidity rewards, the paper rule replayed on the last 30 days of the public tape]] | research |
| 2026-11-17 | [[kalshi-edge-K5-2026-11-17\|Kalshi edge, team K5]] | research |
| 2026-11-17 | [[kalshi-edge-K4-2026-11-17\|Kalshi edge, team K4]] | rejected |
| 2026-11-13 | [[kalshi-edge-K3-2026-11-13\|Kalshi edge, team K3]] | rejected |
| 2026-11-13 | [[kalshi-edge-2026-11-13\|Kalshi edges, team K1]] | rejected |
| 2026-11-11 | [[kalshi_edge_C\|Kalshi edge, team C]] | rejected |
| 2026-11-10 | [[kalshi_edge_B\|Kalshi edge, team B]] | rejected |
| 2026-11-10 | [[kalshi_edge_A\|Kalshi edge, team A]] | rejected |
| 2026-11-04 | [[2026-11-04_kalshi_edges\|Kalshi Edge v2]] | finding |

## Links

- Hub: [[ZEUS Kalshi]]
- [[ZEUS Lessons]] · [[ZEUS Decisions]] · [[ZEUS Home]]
