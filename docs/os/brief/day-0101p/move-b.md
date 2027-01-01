# MOVE-B: every still page moves by itself (2027-01-01)

Owner: "Nothing really moves unless I make it move", "Move every page". One small shared layer: `renaissance/alive.js` (1 KB starter, after the page is up)
+ `renaissance/alive-scenes.js` (15 KB zipped): one canvas behind the page, lights along card edges, a slow light on the main number's card, on chart lines and bars.
No text, value or layout moves. With "hold still" in Settings the scenes are not even fetched.

| 1280x800, system "reduce motion" on, two pictures 1.2 s apart | Before | Now |
|---|---|---|
| Pages on his map that stood still (under 0.3 % of the picture changed) | 56 of 131 | 6 of 132 (Home counted now) |
| Pages behind the map that stood still | 86 of 123 | 18 of 123, see "left alone" |
| Pages on his map that obey "hold still" | 72 of 132 | 132 of 132 |

Two of the 56 (Data room, live chart) only read 0 while they loaded; they move by themselves. The 6 now: trading, planner, agency (MOVE-A), jarvis/coach, jarvis/voice, jarvis/bizpack/room (JARVIS teams). Phone 402x874: 123 of 123 pages with the layer move (over 0.2 %).

Share of the picture that changes in %, before > now (map pages that got it):
- **Trading, ice blue**: Bots HQ 0 > 0.5, NQ desk 0 > 4.5, Activity 0 > 1.6, Alerts 0 > 3.6, MFFU center 0 > 1.2, Account details 0.2 > 1.6, Order flow chart 0 > 0.9, Replay trainer 0 > 0.7, Bot brains 0.1 > 1.9, Trade journal 0 > 3.0, Week in review 0 > 8.9, Strategy tests 0 > 2.2, LIT autopsy 0 > 2.2, Deep Field 0 > 0.4, Kalshi bot 0.3 > 2.4, Kalshi Lab 0 > 4.4, Meme lab 0 > 1.7, PC start page 0 > 0.7
- **Home + money, neon purple**: Home 0.4 > 1.4, Spider Picks 0 > 6.6, Payouts 0 > 9.5, Money plan 0 > 13, Ledger 0.5 > 14, Taxes 0 > 8.9
- **Agency, coral dusk**: All agency tools 0.1 > 0.7, Agency HQ 0 > 0.7, Top 100 prospects 0 > 0.5, Lead lists 0 > 0.6, Audits 0 > 3.3, Call script 0 > 12, Closing room 0 > 0.9, Site factory 0 > 0.6, Make a site 0 > 0.8, Website expert 0 > 1.9, Run the agency 0 > 0.9, Clients 0 > 1.5, Reviews desk 0 > 1.9, SEO service 0 > 2.4, Campaigns 0 > 1.0, Social posts 0 > 0.6, Ads service 0 > 6.4
- **Data, JARVIS side pages, Personal**: Market Brain 0 > 2.7, Order flow 0 > 3.6, Obsidian 0 > 3.2, Phone and Mac 0 > 3.8, Videos 0 > 1.8, Night report 0 > 0.8, All settings 0.2 > 0.7, iPhone widget 0 > 0.5, My memory 0 > 3.2, Personal 0 > 0.7
- Behind the map: 72 more, all move; scene and colour of each in `tools/alive_tag.py`.

**Smooth on the phone:** the lights on cards and bars move by transform and opacity only: 0 to 7 repaints in 4 s (70 to 160 in the first version; phone profile, processor slowed 4x). The one exception is the light along a drawn chart line (a dash on a curve): at most 3 a page, 30 steps a second.
**Also fixed:** 60 Data hubs kept moving when he chose "hold still" (they only slowed down). `hubs/hubs.js` + `hubs/s_scout.js` now read his switch; the Windows / iOS setting still only calms them (his rule of 12-19).
**Left alone:** omega/*, olympus/*-lab, kalshicity, intros/film, os/index (old labs, a film, a page with an error from before).

**For the lead**
- `tools/gh_publish.py` runs `alive_tag --apply` after motion_tag, so a page a builder writes again gets its line back. Check: `python3 tools/alive_tag.py --check`.
- No `?v=` bumped, sw.js untouched. To bump: `hubs/hubs.js`, `hubs/s_scout.js`. New: `renaissance/alive.js?v=1`, `renaissance/alive-scenes.js?v=1`.
- `agency/portal/desk.html` (Clients, on his map) has no theme.js / motion.js; it got the line anyway, alive.js reads `oly.motion` itself there.
- `WHY` in `tests/test_p0101_move_b.cjs` names the other teams' pages: delete those lines when their work is joined.

**Tests:** test_p0101_move_b (map, still, phone, in parts), test_motion_everywhere 13, no_gold 9, theme_switch, site_checks, newhubs_1228, w26_d_bots, w26_d-wall: green.
**Red:** `perf_sweep --static`: trading 605.8 of 600 KB (604.7 before this work, the starter adds 1.1).
**Not checked:** a real iPhone or his PC (only a slowed-down browser here); the Python browser suites (no Python playwright in this container).
