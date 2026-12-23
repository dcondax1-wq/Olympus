# How payout-collecting prop traders run it as a business, and the math for us (lane d-business, night 12-23)

Research only. Nothing live touched (no engine/, live_model*, server.py, no orders, no arming). Trading stays OFF to Tue 01-05.
Code: `sim.py` (1,000 paths per cell, 6 months = 126 sessions, 5-session blocks, all accounts on the SAME path = copy trading)
-> `results.json`. Data: `research/anatomy/trades_atlas.json` (1,288 ATLAS trades 2021-10..2026-10) + the fresh live-era window
(`research/quant/money/fresh_trades.json`, Oct 20 - Dec 17, 32 ATLAS trades). Prices: Builder 25K $63, Builder 50K $91.80,
Rapid EOD 25K $97.20 (owner's real prices). Sources marked **[MFFU]** = MFFU's own help center; **[firm stat]** = a firm's own
published number (via a named tracker when the firm page did not load); **[3rd party]** = review / tracker; **[anecdote]** = forum
or review post, unverified.

## Blunt answer first
1. **December payout: $0.** Trading is OFF until 01-05 by the owner's own words. Even if it were on, ATLAS funded needs +$921 in
   5-6 sessions (Dec 24 half day, Dec 25 shut): 9-11% chance of the $250 request ($200 to you) in a 2026-like market, 1.4% in a
   2021-25-like one, and the first payout also needs KYC + Riseworks (6-12 business hours) [MFFU 11542406].
2. **Copy trading one signal across N accounts is ONE bet, not N bets.** In the sim, 1 vs 2 Builder 25Ks have exactly the same
   chance of every account dying (30.5% / 14.6% / 95.8% by market). More accounts multiply the dollars AND the losses. They never
   lower the risk.
3. **The edge decides everything, not the account count.** At ATLAS's 2026 edge, the 5 accounts we have make about **$3,500-7,400 a
   month** (this sim's upper bound; the stricter fleet engine says about $1,750, research/quant/money). At 2021-25's edge (+0.05R a
   trade), **every N loses money, and more N loses more** (-$300 per account every 6 months, about 6 blow-ups per account).
   ATLAS's live-era 32 trades = +0.51R a trade (95% range roughly -0.2R to +1.2R): **not proven yet**.
4. **Best N = what we already hold (5 of the 5 sim-funded seats MFFU allows).** No new evals (owner rule 12-21 agrees). After a
   blow-up, buy a replacement only if the 30-trade live check of ATLAS still shows >= +0.3R a trade.

## The 10 business rules (what payout-collecting traders do, with sources)
| # | Rule | Source |
|---|---|---|
| 1 | **It's a numbers game the house usually wins.** Plan on a low base rate: across 300,000+ accounts only 14% passed and 7% ever got a payout, and the average funded trader lasts about 22 days. Topstep 2025: 16.8% of Combines passed, 33.3% of funded traders got paid, 0.71% of Express traders reached Live. Winners treat evals as a cost and payouts as the only revenue. | [firm stat] FPFX Tech via Finance Magnates / [CoinGape](https://coingape.com/blog/93-of-funded-prop-traders-never-see-a-payout-a-new-report-explains-why/); Topstep risk disclosure via [Trader's Second Brain](https://traderssecondbrain.com/guides/topstep-statistics) (topstep.com statistics pages 404'd) |
| 2 | **Copy one signal across your OWN accounts only, and count it as one bet.** MFFU allows copy trading on all account types, at your own risk (Tradesyncer, the Tradovate group copier, or outside tools). Copying another person, or "collaborating with others to execute identical or opposite strategies across unconnected accounts", is banned. Correlation = 1, so add accounts only after the edge is proven. | [MFFU] [copy trading 10771500](https://help.myfundedfutures.com/en/articles/10771500-copy-trading-at-myfundedfutures) (Aug 24 2026), [fair play 8444599](https://help.myfundedfutures.com/en/articles/8444599-fair-play-and-prohibited-trading-practices); sim table below |
| 3 | **Size from the room left, not from the account size.** Drawdown breaches cause most failures. Keep each trade a small slice of the room (ours: 40% of the room, 1 micro at the minimum) and never let one trade reach the floor. MFFU counts open losses against the EOD floor. | Arxum via the Velotrade "2026 Prop Firm Transparency Report" ([CoinGape](https://coingape.com/blog/93-of-funded-prop-traders-never-see-a-payout-a-new-report-explains-why/)); [MFFU EOD drawdown 8348565](https://help.myfundedfutures.com/en/articles/8348565) |
| 4 | **Stay inside the consistency rule by capping winning days, not by forcing more trades.** Builder funded: best day <= 50% of the cycle's profit. Rapid EOD eval: best day <= 30%. At Apex, each follower account counts a copied trade in its own consistency check, and the consistency rule was a top reason Apex denied payouts. | [MFFU] docs/ACCOUNT_RULES.md (Builder 25K / Rapid EOD guides); [3rd party] [Benzinga Apex consistency](https://www.benzinga.com/money/apex-consistency-rule-explained), [proptradingvibes Apex copy rules](https://proptradingvibes.com/blog/apex-copy-trading-rules) |
| 5 | **Take the first payout at the minimum as soon as you qualify, then take the max every cycle.** Sim profit is not money: firms change funded rules ("funded-stage rule changes" is one of the 5 hidden rules the Velotrade report lists). The first payout also sets up KYC + Riseworks. Our plan already does this ($250 at $1,350, then $1,000 at $2,100). | [MFFU] [first payout 11542406](https://help.myfundedfutures.com/en/articles/11542406-guide-to-your-first-payout-quick-and-easy-process); Velotrade via CoinGape |
| 6 | **Never request below the buffer, and never trade the account down right after asking.** That request gets denied, and it can mean starting the qualification over. MFFU Builder 25K buffer = $1,100 (50K $2,100). | [MFFU] Builder guides (ACCOUNT_RULES.md); [3rd party, a different firm's help center] [Funded Futures Family payout guidelines](https://intercom.help/funded-futures-family/en/articles/10115141-payout-policies-and-requirements); [traderspost Apex payout rules](https://blog.traderspost.io/article/apex-trader-funding-payout-rules-what-prop-traders-must-know) |
| 7 | **Know the exit door: the payout that sends you to live.** Builder: the 5th sim payout moves you to live and every other sim account goes dormant, so stop after payout 4 and replace the account. Rapid: one $10,000 day moves you to live. A live breach = 21 days with no sim trading and no evals. | [MFFU] [live FAQ 12109396](https://help.myfundedfutures.com/en/articles/12109396-comprehensive-faq-live-accounts-at-myfunded-futures), [Rapid live 13134718](https://help.myfundedfutures.com/en/articles/13134718-understanding-rapid-live) |
| 8 | **Replace only after a blow-up, and only while the edge holds.** Buying evals in a losing market is a fee mill. Sim, 2021-25 market: about 6 blow-ups per account every 6 months, -$308 per account. Funded seats are full, so extra evals just wait. Fleet engine: +3 evals = +$46-68 a month at best. | sim below; research/quant/money/RESULT.md; owner rule 12-21 |
| 9 | **Don't do what gets payouts confiscated:** hedging of any kind (NQ and MNQ are the same underlying, across your accounts too), sharing a device, copying or coordinating with other people, high-frequency trading, exploiting sim fills, Rapid funded orders inside the tier-1 news window, 7 days with no trade (sim profits forfeited), no KYC. The penalties: termination, profits confiscated, not funded. | [MFFU] [fair play 8444599](https://help.myfundedfutures.com/en/articles/8444599-fair-play-and-prohibited-trading-practices) (Oct 30 2026), [hedging 12011241](https://help.myfundedfutures.com/en/articles/12011241-hedging-what-you-should-know), [inactivity 16596524](https://help.myfundedfutures.com/en/articles/16596524); [anecdote] [PropFirmMatch MFFU reviews](https://propfirmmatch.com/futures/prop-firms/my-funded-futures/reviews?page=27) (denials cited for spouse accounts, a restricted region, a $35k denial with no clear reason) |
| 10 | **Plan to the seat caps, and to the strictest reading of them.** MFFU: 10 evals at a time; 5 sim funded in total (Builder 50K x1, Builder 25K x2, Rapid EOD x3); 1 live. The Builder 50K guide says "only one Sim Funded account may be active per user on the Builder Plan". Under that reading, our 6-month money drops about 25% (table: "strict"). | [MFFU] [eval to funded 16498635](https://help.myfundedfutures.com/en/articles/16498635), [Builder 50K guide 14290805](https://help.myfundedfutures.com/en/articles/14290805-builder-plan-50k-a-comprehensive-guide) |

Not found in this pass: an on-the-record interview with a named high-payout MFFU trader that gives account counts. I made none up.
MFFU publishes no "share of traders paid" figure. Third-party on-chain trackers show volume only, as wallet totals rather than
certified trader payouts: about $4.2M over 3,920 payouts in a week, median payout $1,155 ([damnpropfirms](https://damnpropfirms.com/futures-prop-firms/my-funded-futures/payouts/), [pipback](https://pipback.com/firms/myfundedfutures/payouts)).

## Our edge, measured
| ATLAS sample | trades | trades/wk | win % | avg R a trade | PF |
|---|---|---|---|---|---|
| 2021-25 backtest | 1,125 | 5.1 | 37% | +0.05 | 1.09 |
| 2026 Jan-Jun | 112 | 4.4 | 54% | +0.92 | 3.02 |
| 2026 Jul-Oct | 51 | 3.8 | 57% | +0.65 | 2.73 |
| Fresh Oct 20 - Dec 17 (live-era replay) | 32 | ~4 | 38% | +0.51 | 1.82 |
The 4 December ATLAS losses (all shorts) are not all in the fresh file, so the live edge today is likely below +0.5R. The edge
rows below shift the 2021-25 trade shape to a set mean (0 / +0.15 / +0.30 / +0.51R a trade).

## Account-count math (6 months unless noted; "paid" = to you after the 80% / 90% split; fees = evals bought incl. replacements)
Seats filled in order: Builder 25K, Builder 25K, Builder 50K, Rapid EOD 25K, Rapid EOD 25K. TODAY = our 5 real accounts at the
12-22 board balances (their first purchase is already spent, so only replacements count as fees).

| market / edge | N=1 net | N=3 net | N=5 net | TODAY 5 net ($/mo) | TODAY P(net<0) | TODAY P(every acct blown) | TODAY strict 1-Builder | TODAY January | TODAY if trading Dec 23-31 |
|---|---|---|---|---|---|---|---|---|---|
| 2026 Jan-Jun | $3,142 | $12,564 | $43,622 | $44,302 ($7,384) | 0.2% | 12.6% | $35,210 | $742 (58% any payout) | $12 (11% any payout) |
| 2026 Jul-Oct | $2,192 | $8,762 | $23,612 | $24,551 ($4,092) | 1.2% | 7.4% | $17,996 | $423 (45%) | $16 (9%) |
| edge +0.51R | $1,694 | $6,739 | $19,928 | $20,814 ($3,469) | 1.7% | 9.1% | $15,687 | $170 (32%) | $7 (4%) |
| edge +0.30R | $481 | $1,937 | $4,499 | $5,188 ($865) | 36% | 52% | $3,587 | -$71 (17%) | -$19 (3%) |
| edge +0.15R | -$80 | -$130 | -$14 | $555 ($93) | 68% | 79% | $248 | -$251 (10%) | -$59 (2%) |
| edge 0 | -$404 | -$1,315 | -$2,343 | -$1,904 (-$317) | 90% | 92% | -$1,671 | -$414 (7%) | -$99 (1%) |
| 2021-25 real (+0.05R) | -$308 | -$946 | -$1,659 | -$1,200 (-$200) | 85% | 88% | -$1,093 | -$358 (8%) | -$85 (1%) |
Full tables for every cell (paid, fees, worst 5%, blow-ups, first payout) are in `TABLES.md`.

How to read it:
- **Break-even edge is about +0.2R a trade.** Below that, every extra account is another fee to lose. Above +0.3R, money grows
  with N, and the Rapid seats pay the most (daily payouts, no max, 90% split).
- **"Risk of losing all":** with copied trades, losing every account is about as likely as losing one: 7-13% in 2026 markets,
  about 90% at 2021-25 edges. Money lost in plain $: only fees (sim losses aren't your money). Worst 5% over 6 months with today's
  5 = -$3,800 in a 2021-25 market, if every blow-up gets replaced.
- **This sim is the optimistic one.** It runs ATLAS alone at 40% of the room on every account and has no Rapid payout cap. The
  fleet engine (LIT + ATLAS combos, ATLAS x0.5 on evals, open-loss checks) puts today's plan at **about $1,750 a month over 6 months
  and $1,077 in January** (Jul-Oct-like; research/quant/money/RESULT.md). Use that number for planning, and use this one for "how
  N and edge change the answer".

## The December 23-31 reality
- Trading OFF to 01-05 (owner 12-22 05:30 ET) = **no strategy trades = no payout in December. That's certain.** Only the 1-MNQ
  keep-alive runs, and it keeps ATLAS funded and the Rapids from the 7-day closure (sim profits are forfeited if one is closed).
- If he turned it back on: 5-6 sessions, holiday-thin. The best case is a 9-11% chance of $200 reaching him, with a 3-13% chance
  of a net loss from replacement evals. The upside isn't worth breaking his own pause.
- First realistic payout window: ATLAS's $250 about 5 sessions after trading resumes (forecast.json: 97% within 6 months, median
  5 sessions, 2026-like; 49% in 2021-25-like). Do KYC + Riseworks now (hands-only, 10 min) so that payout isn't held up by paperwork.

## Must confirm with MFFU support (owner, hands-only; verified = on MFFU's own page today)
| # | Question | Status |
|---|---|---|
| 1 | Can I hold 1 Builder 50K + 2 Builder 25K sim funded at once? (the 50K guide says one Builder funded per user) | **CONFLICT on MFFU's own pages.** About 25% of the 6-month money depends on it. Ask before the 50K passes. |
| 2 | Copy trading "across all account types": does that cover my bot sending the same signal through NinjaTrader to my own eval + Builder sim funded + Rapid EOD sim funded (no copier tool)? | Page says all account types, own risk (verified 12-23). It doesn't name bots placing orders on each account directly. Confirm. |
| 3 | Is a long on one of my accounts while another of my accounts holds an NQ short from a different strategy "hedging"? | Hedging is banned "of any kind" (verified). The page doesn't say "across accounts", so treat it as banned (the bot already blocks ATLAS against LIT). Confirm. |
| 4 | Do payout reviews flag identical trades across my own accounts, or a payout right after a big day? | Not on any MFFU page. Ask. |
| 5 | Does a 1-MNQ keep-alive trade count as activity for the 7-day rule on sim funded and Rapid accounts? | The rule says "no trade". A trade is a trade, but confirm. |
| 6 | Rapid EOD first payout: 24 h after the first funded trade? | Third-party only (already in docs/MFFU_SUPPORT_ASKS.md). |
| 7 | Builder: can I close an account after payout 4 (to avoid going live on the 5th) with no penalty, and buy a new eval? | Not stated. Ask. |
