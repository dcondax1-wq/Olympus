/* THE ONE MAP (owner 2026-12-19: "it's going to get a lot very quick on this dashboard ... I need like 3 things that's really
   going to help us stay organized, whether it's table contents"). Organizing idea 1 of 3: every page of Olympus has exactly ONE
   home, in one of 7 areas (order = Home's 7 cards: Trading, Data, JARVIS, Planner, Money, Agency, Personal). Home, "Find anything" and any
   later menu read this list. Plain-words copy of it: docs/WHERE_EVERYTHING_IS.md (keep the two in step).
   tests/test_rooms_map.py fails when an app page has no home here, a link here is dead or a redirect stub, or a page sits in two areas.

   Adding a page = one line in its room. Order = priority: a room shows its first 5, the rest sit under "More (n)".
   Fields: t = name, d = one plain line, href = path from renaissance/, live = shows live numbers from the PC,
   g = the group inside a big area (the menu folds each group, the first one stays open; Data's groups = the shelves of the Data page,
   tools/hubs/wall_build.py SHELVES), rows of one group stand together,
   added = "YYYY-MM-DD" (the page shows a "New" tag for 14 days). Keep the list strict JSON between the two markers below
   (the test reads it with Python). Plain classic script: window.OLY_ROOMS, no modules, no network. */
(function () {
  'use strict';
  var ROOMS = /*ROOMS*/[
    { "id": "trading", "name": "Trading", "items": [
      { "t": "Trading", "d": "Live bots and the NQ price", "href": "trading.html", "g": "Live", "live": true },
      { "t": "Live chart", "d": "NQ with the bot's plan drawn on it", "href": "livechart.html", "g": "Live", "live": true, "added": "2026-12-27" },
      { "t": "Bots HQ", "d": "Why each bot trades or waits", "href": "bots.html", "g": "Live", "live": true },
      { "t": "Live trades", "d": "Each bot's trade now: entry, stop, target", "href": "../nq/live.html", "g": "Live", "live": true },
      { "t": "NQ desk", "d": "Both bots live, from your PC", "href": "../nq/", "g": "Live", "live": true },
      { "t": "Activity", "d": "What happened, newest first", "href": "activity.html", "g": "Live" },
      { "t": "Alerts", "d": "The last 50 bot notices", "href": "../nq/alerts.html", "g": "Live" },
      { "t": "MFFU center", "d": "Every prop account: progress and payouts", "href": "mffu.html", "g": "Accounts", "live": true },
      { "t": "Account details", "d": "Each account: 7-day clock, P&L calendar", "href": "../nq/accounts.html", "g": "Accounts" },
      { "t": "Order flow chart", "d": "Footprint, DOM, tape and the quant strip", "href": "../nq/terminal.html", "g": "Charts and replay", "added": "2026-12-21" },
      { "t": "Replay", "d": "Watch a trading day play back", "href": "../nq/replay.html", "g": "Charts and replay", "added": "2026-12-19" },
      { "t": "Replay trainer", "d": "Call past sessions bar by bar, scored in $", "href": "../nq/trainer.html", "g": "Charts and replay", "added": "2026-12-21" },
      { "t": "Bot brains", "d": "Every rule each bot checks, live", "href": "../nq/brains.html", "g": "Strategy lab" },
      { "t": "Trade journal", "d": "Every trade, with the chart", "href": "../journal/", "g": "Strategy lab" },
      { "t": "Week in review", "d": "The bots' week: trades and what they made", "href": "../nq/week.html", "g": "Strategy lab", "added": "2026-12-19" },
      { "t": "Strategy tests", "d": "Public strategies through 4 tests, ranked", "href": "../research/foundry/", "g": "Strategy lab", "added": "2026-12-21" },
      { "t": "LIT autopsy", "d": "LIT's losing streak, trade by trade on the chart", "href": "../research/litautopsy/", "g": "Strategy lab", "added": "2026-12-21" },
      { "t": "Deep Field", "d": "NQ research: every idea tested, what held up", "href": "../deepfield/", "g": "Strategy lab", "added": "2026-12-25" },
      { "t": "Kalshi bot", "d": "The Kalshi bot's own page", "href": "../kalshi/", "g": "Paper labs" },
      { "t": "Kalshi Lab", "d": "Which Kalshi prices beat their costs, paper only", "href": "../kalshilab/", "g": "Paper labs", "added": "2026-12-25" },
      { "t": "Meme lab", "d": "Meme coins on paper: what survives the tests", "href": "../memelab/", "g": "Paper labs", "added": "2026-12-26" },
      { "t": "PC health", "d": "Is the trading PC on and posting", "href": "../nq/pchealth.html", "g": "Trading PC" },
      { "t": "PC start page", "d": "Start, clean or fix the trading PC", "href": "../pc/", "g": "Trading PC", "added": "2026-12-19" }
    ] },
    { "id": "data", "name": "Data", "items": [
      { "t": "Data", "d": "Market data and the Data room", "href": "data.html", "g": "Start here" },
      { "t": "The Observatory", "d": "Every hub as one living sky", "href": "observatory.html", "g": "Start here", "added": "2026-12-25" },
      { "t": "Data room", "d": "All the NQ data, full screen and moving", "href": "dataroom.html", "g": "Start here" },
      { "t": "Market Brain", "d": "What to expect in NQ today", "href": "../nq/market.html", "g": "Start here" },
      { "t": "Order flow", "d": "Key levels and the tape read", "href": "../nq/orderflow.html", "g": "Start here" },
      { "t": "Market terrain", "d": "NQ sessions in 3D", "href": "hubs/terrain.html", "g": "Price and the day" },
      { "t": "Liquidity map", "d": "Stop pools as glowing walls", "href": "hubs/liquidity.html", "g": "Price and the day", "added": "2026-12-19" },
      { "t": "Day DNA", "d": "When the high and the low of the day form", "href": "hubs/daydna.html", "g": "Price and the day", "added": "2026-12-26" },
      { "t": "Heartbeat", "d": "The normal move of every minute of the day", "href": "hubs/heartbeat.html", "g": "Price and the day", "added": "2026-12-26" },
      { "t": "Price magnets", "d": "Old highs, lows and gaps, and the real odds", "href": "hubs/magnets.html", "g": "Price and the day", "added": "2026-12-26" },
      { "t": "The opening", "d": "The first 30 minutes and what each day became", "href": "hubs/opening.html", "g": "Price and the day", "added": "2026-12-26" },
      { "t": "Overnight", "d": "What the day did after a night like this one", "href": "hubs/overnight.html", "g": "Price and the day", "added": "2026-12-26" },
      { "t": "Round numbers", "d": "Does NQ care about 27,000 or 27,500?", "href": "hubs/roundnum.html", "g": "Price and the day", "added": "2026-12-26" },
      { "t": "Skyline", "d": "Five years of volume at each price, as a city", "href": "hubs/skyline.html", "g": "Price and the day", "added": "2026-12-26" },
      { "t": "The giant", "d": "Order flow as a person of light", "href": "hubs/giant.html", "g": "Who is trading", "added": "2026-12-25" },
      { "t": "Gamma field", "d": "Dealer gamma, calm or storm", "href": "hubs/gamma.html", "g": "Who is trading", "added": "2026-12-19" },
      { "t": "Big money", "d": "Who is long and short Nasdaq futures each week", "href": "hubs/bigmoney.html", "g": "Who is trading", "added": "2026-12-26" },
      { "t": "Borrowed money", "d": "How much people borrow to buy stocks", "href": "hubs/margin.html", "g": "Who is trading", "added": "2026-12-26" },
      { "t": "The river", "d": "Bought minus sold, day by day", "href": "hubs/river.html", "g": "Who is trading", "added": "2026-12-26" },
      { "t": "Short side", "d": "Daily short volume in big tech and QQQ", "href": "hubs/shortside.html", "g": "Who is trading", "added": "2026-12-26" },
      { "t": "Volatility weather", "d": "VIX and VXN as a storm", "href": "hubs/vol.html", "g": "Fear and odds" },
      { "t": "Bubble check", "d": "The Nasdaq against profits, next to 1999", "href": "hubs/bubble.html", "g": "Fear and odds", "added": "2026-12-26" },
      { "t": "Market mood", "d": "Risk on or risk off, with its real hit rate", "href": "hubs/mood.html", "g": "Fear and odds", "added": "2026-12-26" },
      { "t": "Odds board", "d": "What the Kalshi crowd says comes next", "href": "hubs/oddsboard.html", "g": "Fear and odds", "added": "2026-12-26" },
      { "t": "Storm history", "d": "36 years of the VIX as one hurricane", "href": "hubs/storm.html", "g": "Fear and odds", "added": "2026-12-26" },
      { "t": "Stress", "d": "Credit and funding strain as cracks in glass", "href": "hubs/stress.html", "g": "Fear and odds", "added": "2026-12-26" },
      { "t": "Event clock", "d": "The next big US release", "href": "hubs/calendar.html", "g": "Economy and the Fed" },
      { "t": "Rates & Fed", "d": "Yield curve in 3D, Fed redline", "href": "hubs/rates.html", "g": "Economy and the Fed", "added": "2026-12-19" },
      { "t": "Treasury auctions", "d": "Who shows up to buy US debt, and NQ around 1 PM", "href": "hubs/auctions.html", "g": "Economy and the Fed", "added": "2026-12-26" },
      { "t": "Oil Wednesday", "d": "The 10:30 oil report, and what NQ did after it", "href": "hubs/barrel.html", "g": "Economy and the Fed", "added": "2026-12-26" },
      { "t": "Economy engine", "d": "Jobs, inflation and growth as one machine", "href": "hubs/economy.html", "g": "Economy and the Fed", "added": "2026-12-26" },
      { "t": "Fed voice", "d": "What the Fed says, and how its tone shifts", "href": "hubs/fedvoice.html", "g": "Economy and the Fed", "added": "2026-12-26" },
      { "t": "Flood of money", "d": "Money supply and the Nasdaq since 1971", "href": "hubs/flood.html", "g": "Economy and the Fed", "added": "2026-12-26" },
      { "t": "Headlines", "d": "Official releases and how hard each one hit NQ", "href": "hubs/headlines.html", "g": "Economy and the Fed", "added": "2026-12-26" },
      { "t": "Release day", "d": "Every CPI, jobs and Fed day, and what NQ did", "href": "hubs/release.html", "g": "Economy and the Fed", "added": "2026-12-26" },
      { "t": "Tide of money", "d": "The cash the Fed leaves in the system", "href": "hubs/tide.html", "g": "Economy and the Fed", "added": "2026-12-26" },
      { "t": "The shopper", "d": "What Americans save, borrow and pay late", "href": "hubs/wallet.html", "g": "Economy and the Fed", "added": "2026-12-26" },
      { "t": "Earnings radar", "d": "NQ after big-tech earnings", "href": "hubs/earnings.html", "g": "Companies", "added": "2026-12-19" },
      { "t": "Chip cycle", "d": "Chip makers' sales, stock on hand and spending", "href": "hubs/chips.html", "g": "Companies", "added": "2026-12-26" },
      { "t": "Engine room", "d": "The 15 biggest stocks that pull NQ, as pistons", "href": "hubs/engine.html", "g": "Companies", "added": "2026-12-26" },
      { "t": "Insiders", "d": "What bosses buy and sell of their own stock", "href": "hubs/insiders.html", "g": "Companies", "added": "2026-12-26" },
      { "t": "Power", "d": "Electricity and data centers", "href": "hubs/power.html", "g": "Companies", "added": "2026-12-26" },
      { "t": "Titans", "d": "What big tech sells, keeps and spends", "href": "hubs/titans.html", "g": "Companies", "added": "2026-12-26" },
      { "t": "Crypto pulse", "d": "Bitcoin and ether against NQ, together or apart", "href": "hubs/cryptopulse.html", "g": "The world", "added": "2026-12-26" },
      { "t": "Bitcoin clock", "d": "Which Bitcoin hours and days beat plain luck", "href": "hubs/btcclock.html", "g": "The world", "added": "2026-12-28" },
      { "t": "The pull", "d": "How hard the big funds lean on gold and oil", "href": "hubs/metals.html", "g": "The world", "added": "2026-12-28" },
      { "t": "The dollar", "d": "The dollar, the yen and oil pulling at NQ", "href": "hubs/dollar.html", "g": "The world", "added": "2026-12-26" },
      { "t": "The web", "d": "NQ tied to 12 markets, tight or loose", "href": "hubs/web.html", "g": "The world", "added": "2026-12-26" },
      { "t": "World clock", "d": "Which markets are open, and how far NQ moves", "href": "hubs/worldclock.html", "g": "The world", "added": "2026-12-26" },
      { "t": "Twin days", "d": "Look-alike days, what came next", "href": "hubs/twins.html", "g": "Long memory", "added": "2026-12-19" },
      { "t": "The canyon", "d": "Every Nasdaq drop since 1971, and the climb out", "href": "hubs/canyon.html", "g": "Long memory", "added": "2026-12-26" },
      { "t": "Expiry record", "d": "Expiry, month end and holidays, luck marked", "href": "hubs/expiry.html", "g": "Long memory", "added": "2026-12-26" },
      { "t": "Seasons", "d": "Month, weekday and hour, luck marked", "href": "hubs/seasons.html", "g": "Long memory", "added": "2026-12-26" },
      { "t": "Research galaxy", "d": "Every research note", "href": "hubs/brain.html", "g": "Bots and research" },
      { "t": "Scout, the crawler", "d": "4 spiders read filings, Fed and NQ", "href": "hubs/scout.html", "g": "Bots and research", "added": "2026-12-19" },
      { "t": "Knowledge graph", "d": "How everything connects", "href": "graph.html", "g": "Bots and research" },
      { "t": "Brain view", "d": "Every note as a glowing 3D sphere", "href": "brainview.html", "g": "Bots and research" },
      { "t": "Eval machine", "d": "10,000 tries at an MFFU eval, with sliders", "href": "hubs/evals.html", "g": "Bots and research", "added": "2026-12-26" },
      { "t": "The graveyard", "d": "Every idea that was tested, and why it died", "href": "hubs/graveyard.html", "g": "Bots and research", "added": "2026-12-26" },
      { "t": "Trade sky", "d": "Five years of ATLAS's tested trades as stars", "href": "hubs/tradesky.html", "g": "Bots and research", "added": "2026-12-26" },
      { "t": "Close math", "d": "From calls to clients to dollars a month", "href": "hubs/closemath.html", "g": "You and your business", "added": "2026-12-26" },
      { "t": "Life map", "d": "Your time, habits and goals as one map", "href": "hubs/lifemap.html", "g": "You and your business", "added": "2026-12-26" },
      { "t": "Local map", "d": "Where the best website clients are", "href": "hubs/localmap.html", "g": "You and your business", "added": "2026-12-26" },
      { "t": "New businesses", "d": "Where new companies start, by state and week", "href": "hubs/newbiz.html", "g": "You and your business", "added": "2026-12-26" },
      { "t": "Streaks", "d": "Every good habit as a growing crystal", "href": "hubs/streaks.html", "g": "You and your business", "added": "2026-12-26" },
      { "t": "Local trades", "d": "What 20 local trades earn and how fast they grow", "href": "hubs/trades.html", "g": "You and your business", "added": "2026-12-26" },
      { "t": "Money soon", "d": "Real ways to get cash in 7, 30 and 60 days", "href": "hubs/cash.html", "g": "You and your business", "added": "2026-12-28" },
      { "t": "Small accounts", "d": "What each small account pays back per dollar", "href": "hubs/smallacct.html", "g": "You and your business", "added": "2026-12-28" }
    ] },
    { "id": "jarvis", "name": "JARVIS", "items": [
      { "t": "JARVIS", "d": "Ask anything, by voice or text", "href": "more.html" },
      { "t": "Second brain", "d": "All your notes as one living brain", "href": "second-brain.html", "added": "2026-12-30" },
      { "t": "Obsidian", "d": "Your notes, and what is written into them", "href": "os/page.html?p=obsidian", "added": "2026-12-30" },
      { "t": "Phone and Mac", "d": "Tell your Mac what to do from your phone", "href": "os/page.html?p=remote", "added": "2026-12-30" },
      { "t": "Videos", "d": "Google watches YouTube for you and writes notes", "href": "../videos/", "added": "2026-12-30" },
      { "t": "Night report", "d": "What the night shift did", "href": "night.html" },
      { "t": "All settings", "d": "Looks, alerts, the PC link", "href": "../settings/" },
      { "t": "iPhone widget", "d": "Your accounts on the Home Screen", "href": "../widget/", "added": "2026-12-19" },
      { "t": "Sales room", "d": "Practice a sales call out loud with JARVIS", "href": "../jarvis/bizpack/room.html", "added": "2026-12-26" },
      { "t": "Trading coach", "d": "A 3-minute lesson a day and a quiz", "href": "../jarvis/coach/", "added": "2026-12-26" },
      { "t": "My memory", "d": "People, promises and plans you told JARVIS", "href": "memory.html", "added": "2026-12-26" },
      { "t": "JARVIS's voice", "d": "Hear the voices and pick the one you like", "href": "../jarvis/voice.html", "added": "2026-12-26" }
    ] },
    { "id": "planner", "name": "Planner", "items": [
      { "t": "Today", "d": "Today's plan and focus", "href": "planner.html#daily" },
      { "t": "This week", "d": "The week at a glance", "href": "planner.html#weekly" },
      { "t": "Tasks", "d": "Everything to do, by area", "href": "planner.html#tasks" },
      { "t": "Goals", "d": "The big goals and the steps", "href": "planner.html#goals" }
    ] },
    { "id": "money", "name": "Money", "items": [
      { "t": "Money", "d": "Real money, cash flow, expenses", "href": "money.html" },
      { "t": "Spider Picks", "d": "Stocks the spiders back: buy, stop, why", "href": "portfolio.html", "added": "2026-12-21" },
      { "t": "Payouts", "d": "Each funded account's payout line", "href": "../nq/payouts.html" },
      { "t": "Money plan", "d": "From evals to the next payout", "href": "../business/plan.html" },
      { "t": "Ledger", "d": "Payouts, costs, receipts", "href": "../ledger/" },
      { "t": "Taxes", "d": "What to set aside, and when", "href": "../business/taxes.html" }
    ] },
    { "id": "agency", "name": "Agency", "items": [
      { "t": "Agency", "d": "The emails that wait for you, and what you sell", "href": "agency.html", "g": "Start here" },
      { "t": "All agency tools", "d": "Other trades, samples, leads, drafts to OK", "href": "agency-all.html", "g": "Start here", "added": "2026-12-29" },
      { "t": "Agency HQ", "d": "The whole website business", "href": "../agency/", "g": "Start here" },
      { "t": "Top 100 prospects", "d": "The best local shops to talk to first", "href": "../agency/leads/top100.html", "g": "Sell", "added": "2026-12-26" },
      { "t": "Lead lists", "d": "Local businesses by town, checked by a robot", "href": "../agency/leads/index.html", "g": "Sell", "added": "2026-12-26" },
      { "t": "Audits", "d": "What a lead's site gets wrong", "href": "../agency/audit/", "g": "Sell" },
      { "t": "Call script", "d": "What to say on a call", "href": "../agency/call.html", "g": "Sell" },
      { "t": "Closing room", "d": "From the first question to a signed page", "href": "../agency/offers/close.html", "g": "Sell", "added": "2026-12-26" },
      { "t": "Site factory", "d": "Builds a site from a brief", "href": "../agency/factory/", "g": "Build" },
      { "t": "Make a site", "d": "Fill in one form, get twelve website looks", "href": "../agency/factory/make.html", "g": "Build", "added": "2026-12-26" },
      { "t": "Demo sites", "d": "Sites made to show a lead", "href": "../agency/demos/", "g": "Build" },
      { "t": "Film studio", "d": "Looping films with the client's own words", "href": "../agency/kit/film/", "g": "Build", "added": "2026-12-26" },
      { "t": "Website expert", "d": "Answers on sites and SEO", "href": "../agency/expert/", "g": "Build" },
      { "t": "Run the agency", "d": "The next step for every client", "href": "../agency/ops/", "g": "Run", "added": "2026-12-26" },
      { "t": "Clients", "d": "Each client: form, progress page, report", "href": "../agency/portal/desk.html", "g": "Run", "added": "2026-12-26" },
      { "t": "Reviews desk", "d": "Review cards with a QR code, reply drafts", "href": "../agency/reviews/", "g": "Run", "added": "2026-12-26" },
      { "t": "SEO service", "d": "Check a client's page, make the report", "href": "../agency/seo/", "g": "Run", "added": "2026-12-26" },
      { "t": "Campaigns", "d": "Email and text campaigns for 12 trades", "href": "../agency/email/", "g": "Run", "added": "2026-12-26" },
      { "t": "Social posts", "d": "A month of posts for a client, ready to use", "href": "../agency/social/", "g": "Run", "added": "2026-12-26" },
      { "t": "Ads service", "d": "Google and Facebook ads from one short brief", "href": "../agency/ads/", "g": "Run", "added": "2026-12-26" }
    ] },
    { "id": "personal", "name": "Personal", "items": [
      { "t": "Personal", "d": "Your schedule, bills, dates, links", "href": "personal.html", "added": "2026-12-19" },
      { "t": "Work schedule", "d": "Shifts, next one counting down", "href": "personal.html#work" },
      { "t": "Bills", "d": "What is due this week, monthly total", "href": "personal.html#bills" },
      { "t": "Important dates", "d": "Licence, insurance, birthdays", "href": "personal.html#dates" },
      { "t": "Security check", "d": "2-step and passwords, account by account", "href": "personal.html#security" },
      { "t": "Lock and backup", "d": "Passcode lock, move data to the PC", "href": "personal.html#backup" }
    ] }
  ]/*END ROOMS*/;

  var TOP = 5, NEW_DAYS = 14;
  var isNew = function (it) {
    if (!it.added) return false;
    var t = Date.parse(it.added + 'T12:00:00');
    return isFinite(t) && Date.now() - t < NEW_DAYS * 864e5;
  };
  var el = function (tag, cls, text) {
    var n = document.createElement(tag);
    if (cls) n.className = cls;
    if (text != null) n.textContent = text;
    return n;
  };
  var item = function (it) {
    var li = el('li'), a = el('a'), name = el('span', 'h5-mt', it.t);
    a.href = it.href;
    if (isNew(it)) name.appendChild(el('em', 'h5-tag h5-tag-new', 'New'));
    else if (it.live) name.appendChild(el('em', 'h5-tag', 'Live'));
    a.appendChild(name);
    a.appendChild(el('span', 'h5-md', it.d));
    li.appendChild(a);
    return li;
  };
  /* Draw every room into a [data-rooms] element: the first 5 pages, then "More (n)" in the 6th cell (the 2-column grid stays even). */
  var render = function (box) {
    var frag = document.createDocumentFragment();
    ROOMS.forEach(function (room) {
      var g = el('div', 'h5-grp'), h = el('h3', 'h5-gt', room.name), ul = el('ul', 'h5-mlist');
      g.id = 'room-' + room.id;
      ul.id = 'room-' + room.id + '-list';
      g.appendChild(h);
      var rest = [];
      room.items.forEach(function (it, i) {
        var li = item(it);
        if (i >= TOP) { li.hidden = true; rest.push(li); }
        ul.appendChild(li);
      });
      if (rest.length) {
        var mli = el('li', 'h5-more-li'), b = el('button', 'h5-more', 'More (' + rest.length + ')');
        b.type = 'button';
        b.setAttribute('aria-expanded', 'false');
        b.setAttribute('aria-controls', ul.id);
        b.addEventListener('click', function () {
          var open = b.getAttribute('aria-expanded') !== 'true';
          rest.forEach(function (li) { li.hidden = !open; });
          b.setAttribute('aria-expanded', open ? 'true' : 'false');
          b.textContent = open ? 'Show less' : 'More (' + rest.length + ')';
        });
        mli.appendChild(b);
        ul.appendChild(mli);
      }
      g.appendChild(ul);
      frag.appendChild(g);
    });
    box.textContent = '';
    box.appendChild(frag);
  };
  var flat = function () {
    var out = [];
    ROOMS.forEach(function (room) { room.items.forEach(function (it) { out.push({ room: room.id, roomName: room.name, t: it.t, d: it.d, href: it.href, g: it.g || '' }); }); });
    return out;
  };
  window.OLY_ROOMS = { rooms: ROOMS, flat: flat, render: render };
  var go = function () { Array.prototype.forEach.call(document.querySelectorAll('[data-rooms]'), render); };
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', go); else go();
})();
