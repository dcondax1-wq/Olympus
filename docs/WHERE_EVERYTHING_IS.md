# Where everything is

Home = 7 cards: Trading, Data, JARVIS, Planner, Money, Agency, Personal. Tap a card to open it.
"Find anything" on Home searches every page below. Each page lives in exactly one card.
The big ones (Trading, Data, Agency) are sorted in groups: on Home, tap the area, then the group. Data's groups are the shelves of the Data page.
The previous Home (today.html) is not on the map any more: "Classic view" at the foot of Home opens it.
This list is the plain-words copy of `tools/web_public/renaissance/rooms.js` (the map the app reads); paths are from `renaissance/`.
A new page = one line in rooms.js and one line here (`tests/test_rooms_map.py` checks both).

## Trading
**Live**
- Trading - live bots and the NQ price - trading.html
- Live chart - NQ with the bot's plan drawn on it, live from the PC when connected - livechart.html
- Bots HQ - why each bot trades or waits - bots.html
- Live trades - each bot's open trade: entry, stop, target - ../nq/live.html
- NQ desk - both bots live, from your PC - ../nq/
- Activity - what happened, newest first - activity.html
- Alerts - the last 50 bot notices - ../nq/alerts.html

**Accounts**
- MFFU center - every prop account: progress, cushion, payouts - mffu.html
- Account details - each account's 7-day clock and P&L calendar - ../nq/accounts.html

**Charts and replay**
- Order flow chart - the Quant Terminal: footprint, DOM, tape - ../nq/terminal.html
- Replay - watch a trading day play back, decision by decision - ../nq/replay.html
- Replay trainer - call past NQ sessions bar by bar, scored in $, with LIT's real trades as a quiz - ../nq/trainer.html

**Strategy lab**
- Bot brains - every rule each bot checks, live - ../nq/brains.html
- Trade journal - every trade, with the chart - ../journal/
- Week in review - the bots' week: trades and what they made - ../nq/week.html
- Strategy tests - public strategies through 4 tests, ranked - ../research/foundry/
- LIT autopsy - LIT's losing streak, trade by trade on the chart - ../research/litautopsy/
- Deep Field - NQ research: every idea tested, what held up - ../deepfield/

**Paper labs**
- Kalshi bot - its own page - ../kalshi/
- Kalshi Lab - which Kalshi prices beat their costs, paper only - ../kalshilab/
- Meme lab - meme coins on paper: what survives the tests - ../memelab/

**Trading PC**
- PC health - is the trading PC on and posting - ../nq/pchealth.html
- PC start page - start, clean or fix the trading PC (open it on the PC) - ../pc/

## Data
**Start here**
- Data - market data and the data hubs - data.html
- The Observatory - every hub as one living sky - observatory.html
- Data room - all the NQ data, full screen and moving - dataroom.html
- Market Brain - what to expect in NQ today - ../nq/market.html
- Order flow - key levels and the tape read - ../nq/orderflow.html

**Price and the day**
- Market terrain - NQ sessions in 3D - hubs/terrain.html
- Liquidity map - stop pools as glowing walls - hubs/liquidity.html
- Day DNA - when the high and the low of the day form - hubs/daydna.html
- Heartbeat - the normal move of every minute of the day - hubs/heartbeat.html
- Price magnets - old highs, lows and gaps, and the real odds - hubs/magnets.html
- The opening - the first 30 minutes and what each day became - hubs/opening.html
- Overnight - what the day did after a night like this one - hubs/overnight.html
- Round numbers - does NQ care about 27,000 or 27,500? - hubs/roundnum.html
- Skyline - five years of volume at each price, as a city - hubs/skyline.html

**Who is trading**
- The giant - order flow as a person of light - hubs/giant.html
- Gamma field - dealer gamma, calm or storm - hubs/gamma.html
- Big money - who is long and short Nasdaq futures each week - hubs/bigmoney.html
- Borrowed money - how much people borrow to buy stocks - hubs/margin.html
- The river - bought minus sold, day by day - hubs/river.html
- Short side - daily short volume in big tech and QQQ - hubs/shortside.html

**Fear and odds**
- Volatility weather - VIX and VXN as a storm - hubs/vol.html
- Bubble check - the Nasdaq against profits, next to 1999 - hubs/bubble.html
- Market mood - risk on or risk off, with its real hit rate - hubs/mood.html
- Odds board - what the Kalshi crowd says comes next - hubs/oddsboard.html
- Storm history - 36 years of the VIX as one hurricane - hubs/storm.html
- Stress - credit and funding strain as cracks in glass - hubs/stress.html

**Economy and the Fed**
- Event clock - the next big US release - hubs/calendar.html
- Rates & Fed - the yield curve in 3D, Fed dates - hubs/rates.html
- Treasury auctions - who shows up to buy US debt, and NQ around 1 PM - hubs/auctions.html
- Oil Wednesday - the 10:30 oil report, and what NQ did after it - hubs/barrel.html
- Economy engine - jobs, inflation and growth as one machine - hubs/economy.html
- Fed voice - what the Fed says, and how its tone shifts - hubs/fedvoice.html
- Flood of money - money supply and the Nasdaq since 1971 - hubs/flood.html
- Headlines - official releases and how hard each one hit NQ - hubs/headlines.html
- Release day - every CPI, jobs and Fed day, and what NQ did - hubs/release.html
- Tide of money - the cash the Fed leaves in the system - hubs/tide.html
- The shopper - what Americans save, borrow and pay late - hubs/wallet.html

**Companies**
- Earnings radar - NQ after big-tech earnings - hubs/earnings.html
- Chip cycle - chip makers' sales, stock on hand and spending - hubs/chips.html
- Engine room - the 15 biggest stocks that pull NQ, as pistons - hubs/engine.html
- Insiders - what bosses buy and sell of their own stock - hubs/insiders.html
- Power - electricity and data centers - hubs/power.html
- Titans - what big tech sells, keeps and spends - hubs/titans.html

**The world**
- Crypto pulse - bitcoin and ether against NQ, together or apart - hubs/cryptopulse.html
- Bitcoin clock - which Bitcoin hours and days beat plain luck - hubs/btcclock.html
- The pull - how hard the big funds lean on gold and oil - hubs/metals.html
- The dollar - the dollar, the yen and oil pulling at NQ - hubs/dollar.html
- The web - NQ tied to 12 markets, tight or loose - hubs/web.html
- World clock - which markets are open, and how far NQ moves - hubs/worldclock.html

**Long memory**
- Twin days - look-alike days and what came next - hubs/twins.html
- The canyon - every Nasdaq drop since 1971, and the climb out - hubs/canyon.html
- Expiry record - expiry, month end and holidays, luck marked - hubs/expiry.html
- Seasons - month, weekday and hour, luck marked - hubs/seasons.html

**Bots and research**
- Research galaxy - every research note - hubs/brain.html
- Scout, the crawler - 4 spiders read filings, the Fed and NQ - hubs/scout.html
- Knowledge graph - how everything connects - graph.html
- Brain view - every note as a glowing 3D sphere - brainview.html
- Eval machine - 10,000 tries at an MFFU eval, with sliders - hubs/evals.html
- The graveyard - every idea that was tested, and why it died - hubs/graveyard.html
- Trade sky - five years of ATLAS's tested trades as stars - hubs/tradesky.html

**You and your business**
- Close math - from calls to clients to dollars a month - hubs/closemath.html
- Life map - your time, habits and goals as one map - hubs/lifemap.html
- Local map - where the best website clients are - hubs/localmap.html
- New businesses - where new companies start, by state and week - hubs/newbiz.html
- Streaks - every good habit as a growing crystal - hubs/streaks.html
- Local trades - what 20 local trades earn and how fast they grow - hubs/trades.html
- Money soon - real ways to get cash in 7, 30 and 60 days - hubs/cash.html
- Small accounts - what each small account pays back per dollar - hubs/smallacct.html

## JARVIS
- JARVIS - ask anything, by voice or text - more.html
- Second brain - all your notes as one living brain - second-brain.html
- Obsidian - your notes, and what is written into them - os/page.html?p=obsidian
- Phone and Mac - tell your Mac what to do from your phone - os/page.html?p=remote
- Videos - Google watches YouTube for you and writes notes - ../videos/
- Night report - what the night shift did - night.html
- All settings - looks, alerts, the PC link - ../settings/
- iPhone widget - your accounts on the phone's Home Screen - ../widget/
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
**Start here**
- Agency - the emails that wait for you, and what you sell - agency.html
- All agency tools - other trades, samples, leads, drafts to OK (the Agency tab before 12-28) - agency-all.html
- Agency HQ - the whole website business (leads, offers, portal open from here) - ../agency/

**Sell**
- Top 100 prospects - the best local shops to talk to first - ../agency/leads/top100.html
- Lead lists - local businesses by town, checked by a robot - ../agency/leads/index.html
- Audits - what a lead's site gets wrong - ../agency/audit/
- Call script - what to say on a call - ../agency/call.html
- Closing room - from the first question to a signed page - ../agency/offers/close.html

**Build**
- Site factory - builds a site from a brief - ../agency/factory/
- Make a site - fill in one form, get twelve website looks - ../agency/factory/make.html
- Demo sites - sites made to show a lead - ../agency/demos/
- Film studio - looping films with the client's own words - ../agency/kit/film/
- Website expert - answers on sites and SEO - ../agency/expert/

**Run**
- Run the agency - the next step for every client - ../agency/ops/
- Clients - each client: form, progress page, report - ../agency/portal/desk.html
- Reviews desk - review cards with a QR code, reply drafts - ../agency/reviews/
- SEO service - check a client's page, make the report - ../agency/seo/
- Campaigns - email and text campaigns for 12 trades - ../agency/email/
- Social posts - A month of posts for a client, ready to use - ../agency/social/
- Ads service - google and Facebook ads from one short brief - ../agency/ads/

## Personal
- Personal - your schedule, bills, dates, links (saved on this device only) - personal.html
- Work schedule - shifts, next one counting down (also in the Planner) - personal.html#work
- Bills - what is due this week, monthly total - personal.html#bills
- Important dates - licence, insurance, birthdays - personal.html#dates
- Security check - 2-step and passwords, account by account - personal.html#security
- Lock and backup - passcode lock, move data to the PC - personal.html#backup
