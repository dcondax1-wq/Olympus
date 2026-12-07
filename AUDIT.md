# Olympus audit (day-olyorg, 2026-12-07, base 27032a7a8)

Owner: "The Olympus as a whole is very unorganized, I don't know where anything is." Audit of the phone site (tools/web_public) at 390 x 844.

## 1. What Home reached (base)

| Part of Home (base) | What it held | Problem |
|---|---|---|
| Header | title, War Room pill, the Pillars hero (3D band) + a "Today" strip | 2 big blocks before the search; the search was the 4th thing |
| Search + A-Z | apps, hub tabs, plain actions | did not know the pages INSIDE apps (Market Brain, NQ chart, Bot brains, My MFFU Accounts) |
| 6 dashboards | NQ Bot, Jarvis, Websites, Data City, Money, Kalshi (+2 small links each) | Market Brain / news / brief split between NQ Bot and Jarvis; Settings not a dashboard |
| More (closed by default) | Right now (bots, $, payout), Everything else (10 apps), "All apps in" row, pins, recent, look | the money / bot status hid behind a button |
| Hidden in the page (never shown) | the four doors, Your apps (8), Your hubs (10 hubs) | 3 older groupings still in the HTML |

Live apps reachable from Home: 52 (A to Z) + 39 retired / archived (Archive door). Pages inside apps with no catalog entry: 33 found (now SPOTS).

## 2. The owner's 10 most-used places: taps from Home

| Place | Base | Now |
|---|---|---|
| Bots / accounts now (`nq/`) | 1 (NQ Bot tile) | 1 (shortcut, group card, Right now strip) |
| NQ chart (`nq/index.html#chartCard`) | 1 + scroll, not in search | 1 (shortcut), search "chart" |
| Every trade (`trading/`) | 1 (small link) | 1 (shortcut + Trading card link) |
| Accounts & payouts (`business/mffu.html`) | 1 (Money tile) | 1 (shortcut, Money card, Next payout tile) |
| Market Brain (`nq/market.html`) | 2-3 (NQ > tabs), NOT in search / A-Z | 1 (shortcut + Markets & Brain card) |
| Kalshi (`kalshi/`) | 1 | 1 (Kalshi card) |
| Jarvis (`jarvis/`) | 1 | 1 (shortcut + Jarvis card) |
| Bot brains (`nq/brains.html`) | 2 (NQ > Brain tab); 3 different "brain" pages | 1 (Markets & Brain card link "Brains") |
| Cities (`cities/world/`) | 1 | 1 (Cities & Research card) |
| Settings (`settings/`) | 2 (More > Everything else) | 1 (Settings & Help card) |

## 3. Same fact on several pages (duplicates)

| Fact | Pages showing it | Main copy |
|---|---|---|
| Accounts (balance, room) | aegis, board, demeter, fates, hera, ledger, nq, today, trading, widget, nq/accounts.html, Home | My MFFU Accounts (chip "Main copy" already links it) |
| Payouts | board, chrysos, demeter, hera, ledger, nq, trading, widget, nq/payouts.html, business/accounts.html#coach | My MFFU Accounts |
| Today's $ | Home (Right now + Pillars Today strip + NQ card line), nq/, zenith (/), hub/zeus.html, trading | the PC feed; Home now shows it once at the top |
| "The brain" | brain/ (3D), nq/brain.html (LIT), nq/brains.html (4 brains), warroom/, cities/brain.html | Markets & Brain group lists them together |
| "Every app" lists | gate #az sheet, hub/arena.html, hub/index.html (hubs), hub/doors.html, atlas/, launcher, Polis | NEW `hub/map.html` (generated from the catalog) |
| Pass odds | fates/, moirai/ (simulator) | Fates; Moirai is a deeper view (kept) |

## 4. Dead / empty / hidden

| Item | State |
|---|---|
| Home: four doors, Your apps, Your hubs sections | `hidden` in the HTML since 2026-11-22 (kept: tests and old JS read them) |
| hub/doors.html, hub/index.html?h= (the 10 hubs) | old groupings; still open from old links |
| 28 retired apps | redirect to a replacement (`?stay=1` keeps the page) |
| 11 archived apps | Archive door (`hub/arena.html?a=archive`) |
| atlas/ "the old map of apps" | RETIRED: opens `hub/map.html` (`?stay=1` keeps it); "atlas" in search now finds the ATLAS bot |

## 5. Navigation styles (base)

| Style | Pages (sample) |
|---|---|
| AGORA shell "< Olympus" + gate-nav breadcrumb + Go to | trading, helios, ledger, settings, nq/brains.html |
| a11y.js -> gate-nav slim row | hub/*, kalshi, business/mffu.html, jarvis (framed only) |
| NQ app bottom tab bar (Home, Live, Chart, Accounts, Flow, Brain, PC) + own back | nq/*.html |
| Own back link only, no Go to | was: brain/, pillars/, warroom/, cities/brain|hub|mind, pc/control, business/handclose|pass|shadow and 21 NQ pages. NOW: all of them have Home > group > page + Go to (gate-nav); the 27 NQ design labs opt out (data-ag-nonav) |
| Floating header over a 3D scene | cities/world/ |

Fix made: the breadcrumb names the group of a page inside an app (Home > Money on My MFFU Accounts). One top-level vocabulary everywhere (the 8 groups: Home cards, group pages, Go to, the map, the breadcrumb Home > group > app). One trail per page: brain/, brain/learned, pillars/ and pillars/data hid their own small "Home > Pillars > ..." line once the row is there; the row never shows half words on a 393 px iPhone ("Home > Tradi... > Live trad..." became "Home > Trading").
