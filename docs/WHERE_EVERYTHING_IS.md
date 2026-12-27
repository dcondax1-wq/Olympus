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
- Meme lab - meme coins on paper: what survives the tests - ../memelab/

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
- Treasury auctions - who shows up to buy US debt, and NQ around 1 PM - hubs/auctions.html
- Oil Wednesday - the 10:30 oil report, and what NQ did after it - hubs/barrel.html
- Big money - who is long and short Nasdaq futures each week - hubs/bigmoney.html
- Bubble check - the Nasdaq against profits, next to 1999 - hubs/bubble.html
- The canyon - every Nasdaq drop since 1971, and the climb out - hubs/canyon.html
- Chip cycle - chip makers' sales, stock on hand and spending - hubs/chips.html
- Close math - from calls to clients to dollars a month - hubs/closemath.html
- Crypto pulse - bitcoin and ether against NQ, together or apart - hubs/cryptopulse.html
- Day DNA - when the high and the low of the day form - hubs/daydna.html
- The dollar - the dollar, the yen and oil pulling at NQ - hubs/dollar.html
- Economy engine - jobs, inflation and growth as one machine - hubs/economy.html
- Engine room - the 15 biggest stocks that pull NQ, as pistons - hubs/engine.html
- Eval machine - 10,000 tries at an MFFU eval, with sliders - hubs/evals.html
- Expiry days - expiry, month end and holidays, luck marked - hubs/expiry.html
- Fed voice - what the Fed says, and how its tone shifts - hubs/fedvoice.html
- Flood of money - money supply and the Nasdaq since 1971 - hubs/flood.html
- The graveyard - every idea that was tested, and why it died - hubs/graveyard.html
- Headlines - official releases and how hard each one hit NQ - hubs/headlines.html
- Heartbeat - the normal move of every minute of the day - hubs/heartbeat.html
- Insiders - what bosses buy and sell of their own stock - hubs/insiders.html
- Life map - your time, habits and goals as one map - hubs/lifemap.html
- Local map - where the best website clients are - hubs/localmap.html
- Price magnets - old highs, lows and gaps, and the real odds - hubs/magnets.html
- Borrowed money - how much people borrow to buy stocks - hubs/margin.html
- Market mood - risk on or risk off, with its real hit rate - hubs/mood.html
- New businesses - where new companies start, by state and week - hubs/newbiz.html
- Odds board - what the Kalshi crowd says comes next - hubs/oddsboard.html
- The opening - the first 30 minutes and what each day became - hubs/opening.html
- Overnight - what the day did after a night like this one - hubs/overnight.html
- Power - electricity and data centers - hubs/power.html
- Release day - every CPI, jobs and Fed day, and what NQ did - hubs/release.html
- The river - bought minus sold, day by day - hubs/river.html
- Round numbers - does NQ care about 27,000 or 27,500? - hubs/roundnum.html
- Seasons - month, weekday and hour, luck marked - hubs/seasons.html
- Short side - daily short volume in big tech and QQQ - hubs/shortside.html
- Skyline - five years of volume at each price, as a city - hubs/skyline.html
- Storm history - 36 years of the VIX as one hurricane - hubs/storm.html
- Streaks - every good habit as a growing crystal - hubs/streaks.html
- Stress - credit and funding strain as cracks in glass - hubs/stress.html
- Tide of money - the cash the Fed leaves in the system - hubs/tide.html
- Titans - what big tech sells, keeps and spends - hubs/titans.html
- Local trades - what 20 local trades earn and how fast they grow - hubs/trades.html
- Trade sky - five years of ATLAS's tested trades as stars - hubs/tradesky.html
- The shopper - what Americans save, borrow and pay late - hubs/wallet.html
- The web - NQ tied to 12 markets, tight or loose - hubs/web.html
- World clock - which markets are open, and how far NQ moves - hubs/worldclock.html

## JARVIS
- JARVIS - ask anything, by voice or text - more.html
- Supercomputer - JARVIS full screen: talk to it, with your Obsidian - super.html
- Night report - what the night shift did - night.html
- All settings - looks, alerts, the PC link - ../settings/
- iPhone widget - your accounts on the phone's Home Screen - ../widget/
- Old Home - the previous Home: today's timeline and panels - today.html
- JARVIS Deep (outside the site: in the Claude app) - big questions and strategy, free on your Claude plan; linked from the JARVIS page's Tools
- Sales room - practice a sales call out loud with JARVIS - ../jarvis/bizpack/room.html
- Trading coach - A 3-minute lesson a day and a quiz - ../jarvis/coach/
- My memory - people, promises and plans you told JARVIS - memory.html
- JARVIS's voice - hear the voices and pick the one you like - ../jarvis/voice.html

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
- Run the agency - the next step for every client - ../agency/ops/
- Clients - each client: form, progress page, report - ../agency/portal/desk.html
- Closing room - from the first question to a signed page - ../agency/offers/close.html
- Top 100 prospects - the best local shops to talk to first - ../agency/leads/top100.html
- Reviews desk - review cards with a QR code, reply drafts - ../agency/reviews/
- SEO service - check a client's page, make the report - ../agency/seo/
- Campaigns - email and text campaigns for 12 trades - ../agency/email/
- Social posts - A month of posts for a client, ready to use - ../agency/social/
- Ads service - google and Facebook ads from one short brief - ../agency/ads/
- Film studio - looping films with the client's own words - ../agency/kit/film/
- Make a site - fill in one form, get twelve website looks - ../agency/factory/make.html
- Lead lists - local businesses by town, checked by a robot - ../agency/leads/index.html

## Personal
- Personal - your schedule, bills, dates, links (saved on this device only) - personal.html
- Work schedule - shifts, next one counting down (also in the Planner) - personal.html#work
- Bills - what is due this week, monthly total - personal.html#bills
- Important dates - licence, insurance, birthdays - personal.html#dates
- Security check - 2-step and passwords, account by account - personal.html#security
- Lock and backup - passcode lock, move data to the PC - personal.html#backup
