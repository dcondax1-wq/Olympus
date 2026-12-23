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
