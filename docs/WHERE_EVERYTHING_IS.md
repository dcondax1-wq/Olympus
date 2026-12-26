# Where everything is

Home = 7 cards: Trading, Data, JARVIS, Planner, Money, Agency, Personal. Tap a card to open it.
"Find anything" on Home searches every page below. Each page lives in exactly one card.
This list is the plain-words copy of `tools/web_public/renaissance/rooms.js` (the map the app reads); paths are from `renaissance/`.
A new page = one line in rooms.js and one line here (`tests/test_rooms_map.py` checks both).

## Trading
- Trading - live bots and the NQ price - trading.html
- MFFU center - every prop account: progress, cushion, payouts - mffu.html
- Bots HQ - why each bot trades or waits - bots.html
- NQ chart - THE one chart (Quant Terminal): candles, footprint, DOM, tape - ../nq/terminal.html
- Live trades - each bot's open trade: entry, stop, target - ../nq/live.html
- NQ desk - both bots live, from your PC - ../nq/
- Activity - what happened, newest first - activity.html
- Account details - each account's 7-day clock and P&L calendar - ../nq/accounts.html
- Bot brains - every rule each bot checks, live - ../nq/brains.html
- Trade journal - every trade, with the chart - ../journal/
- Replay - watch a trading day play back, decision by decision - ../nq/replay.html
- Replay trainer - call past NQ sessions bar by bar, scored in $, with LIT's real trades as a quiz - ../nq/trainer.html
- Strategy tests - public strategies through 4 tests, ranked - ../research/foundry/
- LIT autopsy - LIT's losing streak, trade by trade on the chart - ../research/litautopsy/
- Week in review - the bots' week: trades and what they made - ../nq/week.html
- Alerts - the last 50 bot notices - ../nq/alerts.html
- PC health - is the trading PC on and posting - ../nq/pchealth.html
- PC start page - start, clean or fix the trading PC (open it on the PC) - ../pc/
- Deep Field - NQ research: every idea tested, what held up - ../deepfield/
- Kalshi Lab - which Kalshi prices beat their costs, paper only - ../kalshilab/
- Kalshi - the Kalshi bot - ../kalshi/

## Data
- Data - market data and the data hubs - data.html
- The Observatory - every hub as one living sky - observatory.html
- Market Brain - what to expect in NQ today - ../nq/market.html
- Data room - all the NQ data, full screen and moving - dataroom.html
- Order flow - key levels and the tape read - ../nq/orderflow.html
- Market terrain - NQ sessions in 3D - hubs/terrain.html
- Volatility weather - VIX and VXN as a storm - hubs/vol.html
- Event clock - the next big US release - hubs/calendar.html
- The giant - order flow as a person of light - hubs/giant.html
- Research galaxy - every research note - hubs/brain.html
- Liquidity map - stop pools as glowing walls - hubs/liquidity.html
- Gamma field - dealer gamma, calm or storm - hubs/gamma.html
- Twin days - look-alike days and what came next - hubs/twins.html
- Scout, the crawler - 4 spiders read filings, the Fed and NQ - hubs/scout.html
- Earnings radar - NQ after big-tech earnings - hubs/earnings.html
- Rates & Fed - the yield curve in 3D, Fed dates - hubs/rates.html
- Knowledge graph - how everything connects - graph.html
- Brain view - every note as a glowing 3D sphere - brainview.html

## JARVIS
- JARVIS - ask anything, by voice or text - more.html
- Supercomputer - JARVIS full screen: talk to it, with your Obsidian - super.html
- Night report - what the night shift did - night.html
- All settings - looks, alerts, the PC link - ../settings/
- iPhone widget - your accounts on the phone's Home Screen - ../widget/
- Old Home - the previous Home: today's timeline and panels - today.html
- JARVIS Deep (outside the site: in the Claude app) - big questions and strategy, free on your Claude plan; linked from the JARVIS page's Tools

## Planner
- Today - today's plan and focus - planner.html#daily
- This week - the week at a glance - planner.html#weekly
- Tasks - everything to do, by area - planner.html#tasks
- Goals - the big goals and the steps - planner.html#goals

## Money
- Money - real money, cash flow, expenses - money.html
- Spider Picks - stocks the spiders back: buy zone, stop, target, weight and the exact data why; every pick followed in the background vs NQ - portfolio.html
- Payouts - each funded account's payout line - ../nq/payouts.html
- Money plan - from evals to the next payout - ../business/plan.html
- Ledger - payouts, costs, receipts - ../ledger/
- Taxes - what to set aside, and when - ../business/taxes.html

## Agency
- Agency - website leads, drafts to OK - agency.html
- Agency HQ - the whole website business (leads, offers, portal open from here) - ../agency/
- Demo sites - sites made to show a lead - ../agency/demos/
- Site factory - builds a site from a brief - ../agency/factory/
- Audits - what a lead's site gets wrong - ../agency/audit/
- Call script - what to say on a call - ../agency/call.html
- Website expert - answers on sites and SEO - ../agency/expert/

## Personal
- Personal - your schedule, bills, dates, links (saved on this device only) - personal.html
- Work schedule - shifts, next one counting down (also in the Planner) - personal.html#work
- Bills - what is due this week, monthly total - personal.html#bills
- Important dates - licence, insurance, birthdays - personal.html#dates
- Security check - 2-step and passwords, account by account - personal.html#security
- Lock and backup - passcode lock, move data to the PC - personal.html#backup
