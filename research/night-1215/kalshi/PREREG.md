# Kalshi night 2026-12-15: pre-registered forward checks (written BEFORE any new data was pulled)

Committed before the harvest runs. Nothing here is re-tuned after the data comes in. Paper only, public GETs only, no key.

## Why forward checks and not new ideas

Earlier teams already tested (and rejected) almost every documented event-contract edge on Kalshi, fees in:
calibration / favourite-longshot (A, K4 sports, K7 all categories), fair value from public data (C weather vs NWS MOS,
K1 index vs futures, K3 econ vs nowcast, K6 Fed vs T-bills), cross-market consistency (B and K3 ladder arbitrage: about
$0.06 a day), time decay near settlement (B late favourite, K7 "carry" 90-99c), market making / liquidity rewards (K1, K5,
RB, RT, BS), copying Polymarket (K4). Repeating them on the same data would be data-mining. What was NOT done is the
forward (truly unseen) check of the few things that survived: the K8 clock bets, and the "watch" items each team
parked with a written rule. This night checks exactly those rules on data that did not exist when they were written.

## F1. K8 live set, forward Dec 7 - Dec 14 2026 (new: after the K8-cond study's last day, Dec 4)

- Rule (unchanged, the armed one): gold DOWN 05:15-05:30 ET, gold UP 16:45-17:00 ET, silver UP 16:45-17:00 ET; $2.50 a bet;
  taker walk of the public tape from open + 20 s; price cap 70c; at least half the wanted contracts by 45 s; exact Kalshi fee;
  3 bets a day. Same code as research/kalshi_k8_cond (k8m_data.bets).
- Window: Dec 5 (Fri) - Dec 14 (Mon), every weekday the executor's calendar allows.
- Report: bets, won %, net $, $ a bet; also the whole forward record since the first written forward day (Nov 19).
- Bar: this is a health check, not a new proof. WARNING if won % < 58% (the kill line) or net < 0 over the combined
  Nov 19 - Dec 14 forward record.

## F2. Team A watch item "A-longshot-no-T10-30", its own written forward test (edge_rules_A.json, start 2026-11-11)

- Rule (copied from research/kalshi_edge_A/analyze.py): series KXBTC15M, KXETH15M, KXSOL15M, KXXRP15M, KXDOGE15M, KXBTCD,
  KXETHD, KXINXU, KXNASDAQ100U; settled markets with volume >= 20 contracts; quote = the 1-minute candle's yes bid / ask close
  at the first of 10, 20, 30 minutes before close that has a two-sided quote (looking back up to 5 minutes); skip if
  ask - bid > 4c; buy NO at 1 - yes bid when that price is 90c to 99.5c; fee 0.07 p (1 - p); hold to settlement.
- Window: markets closing 2026-11-11 00:00 UTC - 2026-12-14 23:59 UTC (all unseen by Team A, whose data ended 11-10).
- Clusters: class + close minute (Team A's). Edge = net / cost. 95% range = cluster bootstrap.
- PASS only if: edge > 0 AND the 95% range lower end > 0 AND n >= 300. Otherwise FAIL (or WATCH if edge > 0, range spans 0).
- $: at $1 a bet (Team A's paper size) and at $10 a bet, per month, using the observed bets per month.

## F3. Team C watch item: daily US gas, buy NO at 95-99c, 3 h before close

- Rule (research/writeups/kalshi_edge_C.md): daily AAA gas series (KXAAAGASD); hourly candle yes bid / ask close at 3 h before
  close; skip spread > 4c; buy NO at 1 - yes bid when 95c to 99c; fee 0.07 p (1 - p).
- Window: markets closing 2026-11-10 - 2026-12-14 (Team C's data ended 11-09).
- PASS only if n >= 100 and edge > 0 with range lower end > 0 (it cannot be proven on one month: one loss at 98c costs ~50 wins;
  the expected verdict is "still watch").

## Not tested tonight (and why)

- K7 long-dated 97-99c (7-60 days before close): a fresh sample needs entries after Nov 18 that settled by Dec 14, i.e. only
  7-26 day horizons and a handful of events. Re-check in late January.
- K5 slow public-number late favourite: older half was -1.3%; needs months, not weeks.
- Anything new needing paid data (sports odds feeds, NWS archives beyond MOS) is out (no paid services).
