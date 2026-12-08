# LEAD WIRES: screen helper TRADE (branch night-omega-trade)

Pages: `omega/titan.html` (Titan, the NQ cockpit), `omega/capital.html` (Capital District, the account towers),
`omega/wall.html` (Wall of Screens). Shared: `omega/tradedata.js` (data, used by all three), `omega/candles.js` (Titan's chart).
Test: `tests/test_omega_trade.py` (static + model + pages at 393/375; no network; 26 checks, about 25 s).

## 1. sw.js (app dir / precache): add these files
- omega/titan.html, titan.css?v=1, titan.js?v=1
- omega/capital.html, capital.css?v=1, capital.js?v=1
- omega/wall.html, wall.css?v=1, wall.js?v=1
- omega/tradedata.js, omega/candles.js (imported without ?v: bump them by changing the importers' import line if a cache-bust is needed)
- tradedata.js imports `../olympus/truth.js?v=r20` and `../nq/nqbars.js?v=b3`: when those versions are bumped, update the two import lines.

## 2. Navigation
- The kit's bottom nav already points Trading -> omega/titan.html and Accounts -> omega/capital.html. Nothing to do there.
- The Wall has no nav id of its own, so it uses `nav: 'more'`. Please add a Wall of Screens tile on omega/gateway.html (More), or on Home.
- Titan's risk rows link to `capital.html#<key>`. That opens the account's dossier directly (keys: z50, atlas, z25, r1, r2).

## 3. Catalog / map rows (gate-catalog.js, docs/OLYMPUS_MAP.md)
- Titan | Trading | `omega/titan.html` | The NQ cockpit: verified price with its source and time, session, bots, position, room, chart.
- Capital District | Trading/Money | `omega/capital.html` | The 5 real accounts as towers: progress, drawdown room, health, a dossier each.
- Wall of Screens | More | `omega/wall.html` | Your own wall of live feeds (NQ, VIX/VXN, market, events, bots, accounts, health, research, edge).
- Data files used: home.json, money/truth.json, nq/brief.json, status_feed.json + the PC's ntfy posts (pc_feed.js; bars via nqbars.js),
  nq/worlds_bars.json (labelled fallback bars), nq/econ_calendar.json, nq/updates.json, olympus/sla.json, research/hub.json, edge.json.

## 4. Links from the old pages (suggested)
- `nq/` (Bots & accounts) and `nq/accounts.html`: add a "Titan cockpit ->" link to omega/titan.html and "Account towers ->" to omega/capital.html.
- `business/mffu.html` stays the main copy for accounts and payouts. Capital's dossier links back to it.

## 5. run_area
- Add `AREAS["olympus"].append("omega_trade")` (tests/run_area.py), or the omega area if you make one.

## 6. Data gaps (only the lead or the PC can close these)
- **ES**: no ES price is published anywhere, so the Wall's ES screen says "no feed for this yet". Publishing `market.es` in nq/brief.json would fill it.
- **research/hub.json** answers 404 on the live site. The Wall's Research screen then shows "no feed". Publish it, or leave the screen empty.
- **Room for Zlarior 25K #2 and the two Rapids**: the PC's post has no room for them. The pages show an ESTIMATE, the plan's max loss counted from the PC's day-end curve (mf.eq),
  marked "≈ … ESTIMATE". If the PC adds them to its glance/board post, the pages switch to the PC's number by themselves.
- The cloud brief's NQ bars end on 2026-12-03, which is old. Titan uses the PC's le-bars post first and falls back to nq/worlds_bars.json with a label.
- Exchange holidays are not modelled in the session strip. Titan's Sources section says so.

## 7. Kit (not edited, per the rules)
- The kit's own tap targets are under 44 px: the Immersive/Terminal switch buttons (30 px tall) and `.o-back` "Home" (36 px). A kit fix is to give each a 44 px min-height (or a ::before hit area).
