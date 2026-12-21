# What could pop off beyond NQ: 10 ideas, ranked (beyond1221, 2026-12-21)

Ranked by evidence x how soon it can be tested x money. "Now" = testable with data already in the repo. Costs = MFFU micro round
trips. Paper only; any of these becomes a yes/no card only after the full bar (research/quant/PROGRAM.md).

| # | Idea | Why it could work | Data it needs | Cost | Testable now? / honest blocker |
|---|---|---|---|---|---|
| 1 | **Fear + calendar add-on pack** (F7 overnight long + turn-of-month day long), 2-3 trades/wk together | Both pass all four periods and both placebos; each is ~0 correlated with LIT / ATLAS; F7 works on ES too | in repo (NQ, ES, VIX1D) | $1.90 + 1 tick | **Now** (pre-register the pack, then ~25 forward trades). Blocker: both were found after looking (DSR 0.68-0.96), F7 holds overnight (news gaps), 2 of 3 F7 nights overlap ATLAS |
| 2 | **F7 on MES as the size step** | Same signal, same nights (0.94), but an ES stop is ~$277 a micro vs ~$587 for 1 MNQ in 2026: F7 only fits a $250-risk budget on MES | in repo | $1.90 + 1 tick | **Now** (it is idea 1's vehicle). Blocker: it adds no diversification, only finer sizing |
| 3 | **Crude oil (MCL)** | The least Nasdaq-like market (2026 daily -0.28); clean clock (09:00 open, Wed 10:30 EIA, 14:30 settle) | TradingView CL1! 5m + 1h (EXPORTS.md), NinjaTrader 1m for the proof | $1.16 RT (re-check after CME's Oct fee rise) | No: needs the owner's 10-min export. EIA minute is Tier-1 on Rapid / Pro funded |
| 4 | **Gold (MGC)** | ~0 to +0.2 with NQ; London + NY sessions; our Kalshi gold legs (K8) already show time-of-day structure in gold | GC1! export | $2.20 RT; MFFU caps micro metals 3 / 5 | No: needs the export |
| 5 | **Euro (6E mini)** | +0.09 with NQ, London-centred: could run beside ATLAS's London window without doubling the same bet | 6E1! export | $5.12 RT (micro M6E costs ~19% of a stop) | No: needs the export |
| 6 | **Kalshi event contracts** (gold / silver / index brackets) | K8 paper set is positive on find and check weeks; event payoffs have nothing to do with futures drawdown rules | public Kalshi data (`tools/kalshi_paper.py`, no key) | Kalshi fee 0.07 p(1-p) per contract | Paper running. Blocker: real money needs the owner's own Kalshi account (his call, his state's rules), small size per market, edge shrank in the 12-07 check |
| 7 | **CME Micro Bitcoin / Micro Ether** | Different driver (crypto flows), trades Sun-Fri, weekend gaps; overnight fear signals may transfer | TradingView `CME:MBT1!` / `BTC1!` export | unconfirmed (CME crypto micros cost more than MNQ) | No. Blocker: MFFU listing for crypto futures **unconfirmed** (not in our MFFU instrument list); no data in repo |
| 8 | **Prop-firm structure as the edge** | Payouts are the product: same proven bots on more uncorrelated seats beat a new strategy; a firm that allows overnight holds would let F7 run | firm rules pages (owner reads) | eval fees at the owner's prices | Partly. Blocker: MFFU funded seats are full (money lane 12-20), only 5 sim payouts, every new firm = new rules + fees: owner's yes/no |
| 9 | **Russell / Dow (M2K, MYM)** | Cheap to add, same hours; RTY lags or leads NQ on rotation days | RTY1! / YM1! export | $1.90 RT | No: export. Blocker: 0.66-0.75 correlated with NQ (mostly the same bet); NQ-ES pairs were already rejected |
| 10 | **10-year note 08:30 release rule** | Bonds move first on CPI / jobs; the rule is built (`tools/quant/market_rules.py`) | ZN1! export | n/a | No. Blocker: **MFFU does not offer Treasuries**: research / signal only (could become an NQ filter later) |

Plain reading: the only edges with evidence tonight are both NQ-family timing edges (fear overnight, turn of month). The real
"empire" step is a market that does not move with the Nasdaq: that is one 10-minute export away (EXPORTS.md), crude first.
