# MOVE-A: four main pages live by themselves (2027-01-01)

Owner: "Nothing really moves unless I make it move", "Move every page". Layout, words, colours and numbers are as before. Held still (Settings): nothing moves.

| Page | What moves now | Changed pixels in 1.2 s, phone / wide |
|---|---|---|
| Trading | a light runs along the session to the last price, a faint wave leaves it; soft light over the grid, glimmering cells, sparks, dust | 6.5 / 5.8 % |
| Planner | the sun's rays turn, stars twinkle, a light runs along the horizon, clouds and town lights drift; at night an aurora, now and then a shooting star | 1.2 to 1.4 / 1.5 to 2.0 % |
| Agency | chimney smoke, window and door light, drifting clouds, birds, leaves; on a slow machine only the smoke and the lights | fast machine 3.4 to 4.4 % (phone); slow machine 0.4 to 0.8 / 0.3 to 1.0 % |
| Live chart | two lights along the price path, light along the levels, a sweep through the grid, light round the newest candle | 3.9 / 2.8 % |
| Cards below | a slow sheen on the main card; on Trading light runs along each account line and each calendar line | |

"Changed" = differs by more than 8 of 255. Before: 0.00 to 0.13 %. On the live chart only light moves: words, last price and candles are the same with and without it.

How it is built: one `*-life.js` per page on its own layer, reading the page's own camera. It stops in a hidden tab, off screen and under an intro film, and draws fewer pictures on a slow machine.

New: `renaissance/{trading-life,planner-life,agency-life}.js`, `renaissance/livechart/life.js`, `tests/test_p0101_move_a.cjs`.
Changed (bump `?v=`): `trading-hero.js trading.css trading-wide.css wcdawn.js wcdawn.css planner-wide.css agency-one.js agency-one.css agency-roof.js`, `livechart/desk.js livechart/kit.js`, and the files that import them (`twowords.js`, `wcday.js`, `planner.js`, `agency.html`).

Lead: `livechart/desk.js` and `livechart/kit.js` are packed files. Carry both small changes into their private sources, or the next pack drops them (desk.js: the read-only hook `view.life`; kit.js: the replay clock sleeps in a hidden tab).

Tests so far (2:30 PM ET, last runs under way): shared test green on all four pages; test_ren_trading 55/55; test_planner_page 170/170; test_agency_one 99 of 99 (helper's run, the lead's repeat is next); test_livechart 47/48; no gold 9/9. test_intro_once crashed on a busy machine and passes 16/16 on a quieter one, like the base; being repeated.
Red before us, same failures on the base: test_nq_nav, test_nq_page, test_ascend_bots, test_polish_1230, test_w26_q_old, test_w26_start_by, test_no_old_nav, perf_sweep static (trading, 604.7 KB > 600).
Not done: nothing was tried on a real iPhone or PC; speed was measured with software graphics only.
