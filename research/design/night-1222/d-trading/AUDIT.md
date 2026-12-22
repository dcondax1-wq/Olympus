# Design wave 12-22, lane d-trading: audit (390x844, dark + light)

Shots: `before/` and `after/` (first screen of each page, `<page>-dark.png` / `<page>-light.png`).

| page | worst problems (before) | done |
|---|---|---|
| Every trade `trading/` | 1) no light/dark button, stayed dark in light mode; 2) 22,838 px long: 14 cards in a row, numbered headings ("4. Stats: LIVE per account, then...") ; 3) effects stack: moving aurora + gold motes + blur glass cards + glow lines + glowing numbers + gold edge light | Trading chrome (back row, light/dark button, tab bar, light mode) like Brains / Market; headings plain, no numbers; stats + rules, the deep numbers (health, leaks, time of day, twin, equity, deep dive) and reels + why fold into 3 quiet rows (a link to `#rulesCard` etc. opens its fold): 10,452 px; effects: ONE slow aurora (grey / ice blue, no motes, no blur), plain cards, no glow, no gold |
| Bots live `nq/` | 1) light mode: the 3D film's black scene under inverted text, "Today +$298" unreadable; 2) very long (~40 cards, 15,700 px) | film kept dark in light mode (`data-oc-keep`), readable; length NOT changed (see below) |
| My MFFU Accounts `business/mffu.html` | 1) box inside a box in "Right now"; 2) balance lost in one run-on line | rows are a hairline list, balance on its own line (22 px, tabular), the rest under it; every number kept |
| Brains, Market Brain, Quant Terminal, Live, Accounts wall, Strategies, NQ Summit, MFFU center, Bots (galaxy/hq) | calm enough at 390 px; light works; no overflow | unchanged |
| world/hq.html | purple film backdrop + display title (a 3D view: stays dark) | not touched (3D view) |

Left for a later pass (risky without moving tests): folding the lower half of `nq/index.html` (Week ahead, December, Story, Market ports,
3D cards). Tests click / lazy-load those cards (test_nq_december clicks `#decCard`, test_nq_ports waits for `#ports` cards via
IntersectionObserver), so a closed fold would break them; needs those tests taught to open the fold first.
