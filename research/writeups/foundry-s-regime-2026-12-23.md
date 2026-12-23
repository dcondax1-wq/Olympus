# Foundry wave 3, s-regime: regime switching (2026-12-23)

Question: classify each session before it opens (dealer gamma, range compression, 20-day trend slope, VXN stretch) and run only
the foundry's trend members on trend days and reversion members on range days. Does that turn weak near-misses into an edge?

Answer: partly. The pre-registered 4-vote switch (PREREG 17e7c779) is positive in every period at $250 a trade: 2021-25 +$21,927,
2026 H1 +$6,564, Jul-Oct +$4,973, fresh +$826 (2026 ~$1,100/month, PF 1.57, ~3 trades/week), against +$4,293 ungated in 2026.
But the proof is weak (regime placebo p 0.08 / 0.17, deflated Sharpe 0.64), TREND days are rare (gamma is almost always
positive), most 2026 money is the wide-IB fade, neighbours lose a 2026 window each, and eval odds are low (50K 23-30%).
Tier: WATCH -> forward paper tracking only. Every single-factor router (gamma only, compression only, slope only, VXN stretch
only) FAILS out of sample. Detail: research/foundry/s-regime/RESULT.md.
