# Critic round 0 — v5 baseline (09:55 ET, before v6 tokens)

Build: origin/dash-frame + accounts, chart, cockpit, design, journal, market, perf, system merged clean. 0 console errors at 390 and 1440. 0 WebGL on first screen. No sideways scroll.
Shots: `NN-<tab>-390-screen.png` (the section's own first screen), `-390-panel.png` (the section, cut at 3000 css px), `00-command-*-screen.png`, `lab-*.png`. Tool: `python tools/dash_shots.py --round N`.

| Section | Score | One line |
|---|---|---|
| Command (screen 1) | 4 | ~1500 px of stacked cards above every tab; account $ repeated here; emoji 📸; 3 red "no PC report" messages say the same thing |
| Trade | 3 | Empty state = 2 paragraphs + a 700 px black box; panel is ~5500 px tall |
| Accounts | 6 | Best hierarchy (hero $ + ring). Contradiction: green "0s ago" dot next to "NO REPORT" chip |
| Brain | — | not built yet (lives inside Market today) |
| Market | 6 | Session clock ring is the best visual on the page; roll + news banners are walls of gold text |
| Data Ports | — | not built yet (Ports card in Market/More) |
| Journal | 5 | Good stat tiles; 3 lines of disclaimer prose above the numbers; filter chips 2 rows tall |
| Perf | 6 | Strong hero +$1,762; tiles flat (black boxes, no depth); warning box too loud |
| System | 4 | 4 cards that all say "no post"; one empty state card would do |
| More | 2 | 8,500 px dump of old cards, emoji (13) |

## Cross-section consistency (round 0)
- Dock = Trade·Accounts·Perf·Market·System·Journal·More. v6 order must be Command·Trade·Accounts·Brain·Market·Data Ports·Journal·Perf·System (9 items: needs a scrolling or 2-row dock, or 5 + "more" sheet).
- Section heads differ: TRADE kicker + "Live trade cockpit"; "MARKET DECK" all caps 2-colour; "PERFORMANCE / PERFORMANCE ROOM" (kicker twice); "The Machine Room" with no kicker.
- Age chips: 4 styles (red-outline "no PC report", grey dot "no data", green dot "0s ago", gold pill "to Nov 27 · 6 days old", red "since 11-03"). Need ONE chip.
- Font sizes: 12-14 sizes in use per panel (10, 11, 11.5, 12, 12.5, 13, 13.5, 14, 14.5, 15, 16, 17, 18, 24). Need a 5-step scale.
- Card radii 8/10/12/14/16/18/20/22 px. Need 2 (card, inner tile).
- Emoji still present: Perf 10, Journal 5, More 13, Command 📸.
- Truth to qa: Command hero "+$298 updated just now" while the page says no PC report; Command says ATLAS "IN TRADE · SHORT +$194" while Trade says no open trade.
