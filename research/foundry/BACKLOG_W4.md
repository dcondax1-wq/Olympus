# Foundry wave 4 backlog (owner 12-22 22:30 ET: "Don't stop until you find something that works")

The overnight loop (scheduled task "Foundry loop") takes the next OPEN row, launches it as a cloud lane (branch night-1223-<lane>,
WAVE_BRIEF + WAVE2_BRIEF rules, PREREG first, costs in, STRONG / WATCH / FAIL), lands finished lanes, and marks rows DONE with the
result. Max 8 lanes running at once. A STRONG or WATCH row = a yes/no card for the owner, never a live change.

| # | lane | idea (why it is next) | needs | status |
|---|---|---|---|---|
| 1 | s-funded | ATLAS funded payout rules: daily profit cap / stop-after-+X so no day exceeds MFFU's 50% best-day rule (s-prop: that rule is what stalls ATLAS funded), run in s-prop's mffu_sim | data now | LAUNCHED 12-23 03:15 UTC |
| 2 | s-london | London family: s-overnight O1 (London continuation into NY) was net > 0 in ALL 4 periods but PF 1.06 on 2021-25; pre-registered London-open variants (Asia-range break at 03:00, London trend + NY-open pullback, ES-confirmed) | data now | LAUNCHED 12-23 03:15 UTC |
| 3 | s-combo | equal-risk book of the rules that were net > 0 in every period but too weak alone (O1, E2-style, S4-5m ...), members chosen by a PREREG rule on 2021-25 only | data now | LAUNCHED 12-23 03:15 UTC |
| 4 | s-gate-rescore | re-score every lane under s-gatecheck's calibrated gate (after s-gatecheck reports) | s-gatecheck | OPEN |
| 5 | s-swing | multi-day NQ swing: Connors TPS / pullback-in-uptrend, 20/55-day breakout held 2-10 days, weekly pivots (prop_note: overnight holds) | data now | OPEN |
| 6 | s-tod | time-of-day drift: 14:00-16:00 drift, first-hour reversal vs continuation, lunch fade, MOC imbalance hour (15:50) | data now | OPEN |
| 7 | s-vix | VIX / VXN term and spread: VXN-VIX gap as a regime, VIX 1-day spike reversion for NQ long, VIX < 13 breakout days | data now | OPEN |
| 8 | s-orderflow | the 11 pre-registered order-flow rules + d-flow's rules on the PC's 335 days of per-minute order flow | PC upload to olympus-data | WAITING |
| 9 | s-lit1m | LIT on NQ 1-minute 2021-25 (research/aegis/litbase/DATA_REQUEST.md: is LIT's 2026 edge real?) | NinjaTrader 1m history (market break 16:10 ET) | WAITING |
| 10 | s-ml-flow | walk-forward ML on order-flow + context features (purged, embargoed) | rows 8 + 9 | WAITING |
| 11 | s-regime-fwd | FIRST WATCH (s-regime RG-MAIN, night-1223-s-regime 46c38ec8): net > 0 in all 4 periods (2021-25 PF 1.20 $435/mo; 26H1 PF 1.49; Jul-Oct PF 1.87; fresh PF 1.35), placebo time p 0.083, DSR 0.64, ES 26H1 -$8,157. Land + add to forward paper (research/foundry/forward); red-team why ES 26H1 loses; it is mostly a range-day reversion filter (auction-IBW carries 2026) | data now | LAUNCHED 12-23 03:13 UTC |
| 12 | s-sweepvix | m-study candidate: sweep in high VIX with a 0.05-0.10 ADR poke (fair reversal 55% / 61%, +0.40R / +0.54R, n 101 / 23): pre-registered strategy-test, LIT-filter form too | data now | OPEN |
| 13 | s-litfilters | m-study: the sweep alone is a coin flip (n 1674 / 415), so LIT's edge must come from its filters: measure each live LIT filter's own contribution (leave-one-out) + m-study rules 3/5/6 (no fade into an open-drive, no 12:00-14:00 fades, no fade after 1.1 ADR) as LIT filters, LIT proof rules | data now | LAUNCHED 12-23 03:13 UTC |
| 14 | s-size | d-pros habit #3 (we are "retail by design": each eval trade risks 40-50% of the $2k trailing room; pros risk 0.25-1%): in night-1223-s-prop's mffu_sim, risk 10 / 20 / 30 / 40% of room per trade for LIT + ATLAS + RG-MAIN, eval vs funded separately, payouts per $ of fees, blow-up odds, days to payout; plus d-pros #4 (size x (1 - DD/limit)) and #14 (fixed-$ vs "need" sizing). ALSO d-review leak 2: a per-signal FLEET risk cap (one signal copied to 3-5 accounts = one bet: copies beyond 1 micro -$1,330 Dec 9-22, +$889 net overall; never tested) in the AEGIS fleet engine. Owner-approved live sizing (room_f 0.4) stays unless he says yes | data now | OPEN |
| 15 | s-ibext | d-playbook best cell: IB extension in the gap's direction (PF 1.37 / 1.61, +$10.1k / +$6.8k at 1 MNQ, p 0.07), news-day skip; full gauntlet + mffu_sim, $250 risk and fixed 1-2 MNQ | data now | LAUNCHED 12-23 03:15 UTC |
| 16 | s-funded follow-up | s-funded DONE (night-1223-s-funded 697d789b): NO card, near miss. P5 (exit at the cap + half size near the limit) lifts funded first-payout odds 24% -> 38% (all years) / 77% -> 84% (2026) but fails 2026 on $/mo. Corrections: ATLAS funded is $429 profit (board confirms; $921 to the $1,350 first payout), and s-prop never counted ATLAS's open losses (fixed there). Re-run s-size (row 14) on s-funded's corrected sim | data now | NOTE |
