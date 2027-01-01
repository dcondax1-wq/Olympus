# MOVE-A: three of four main pages live by themselves, Agency is as it was (2027-01-01)

Owner: "Nothing really moves unless I make it move", "Move every page". Layout, words, colours and numbers are as before. Held still (Settings): nothing moves.

| Page | What moves now | Changed pixels in 1.2 s, phone / wide |
|---|---|---|
| Trading | a light runs along the session to the last price, a faint wave leaves it; soft light over the grid, glimmering cells, sparks, dust | 6.5 / 5.8 % |
| Planner | the sun's rays turn, stars twinkle, a light runs along the horizon, clouds and town lights drift; at night an aurora, now and then a shooting star | 1.2 to 1.8 / 1.5 to 2.7 % |
| Agency | **still, not done**: put back exactly as on the base, see below | 0 / 0 % |
| Live chart | two lights along the price path, light along the levels, a sweep through the grid, light round the newest candle | 3.9 / 2.8 % |
| Cards below | a slow sheen on the main card; on Trading light runs along each account line and each calendar line | |

"Changed" = differs by more than 8 of 255. Before: 0.00 to 0.13 %. On the live chart only light moves: words, last price and candles are the same with and without it.

How it is built: one `*-life.js` per page on its own layer, reading the page's own camera. It stops in a hidden tab, off screen and under an intro film, and draws fewer pictures on a slow machine.

New: `renaissance/{trading-life,planner-life}.js`, `renaissance/livechart/life.js`, `tests/test_p0101_move_a.cjs`.
Changed (bump `?v=`): `trading-hero.js trading.css trading-wide.css wcdawn.js wcdawn.css planner-wide.css`, `livechart/desk.js livechart/kit.js`, and the files that import them (`twowords.js`, `wcday.js`, `planner.js`, `livechart.html`).

Lead: `livechart/desk.js` and `livechart/kit.js` are packed files. Carry both small changes into their private sources, or the next pack drops them (desk.js: the read-only hook `view.life`; kit.js: the replay clock sleeps in a hidden tab).

Agency: the living version (smoke, window light, clouds, birds, leaves) is at commit `d0507e59`. Its own suite (99 checks) was clean in 4 of its last 5 runs; the base was clean in 5 of 5. The one miss: "the quiet door opens the tab before", page error "Transition was aborted because of invalid state. Page already revealed". Cause not found. Earlier versions also missed "one call, one shingle" in 2 of 5 runs; not seen since the last fix.

Tests, final: shared test green on Trading, Planner, Live chart (33 of 33); **Agency red on 2 of 11 ("lives by itself"), because it is still; the check was not loosened.** Agency suite 99/99 and 154/154 after going back; no gold 9/9; test_ren_trading 55/55; test_planner_page 170/170; test_livechart 47/48 (the miss, "SUMMARY 533x43", is on the base too, per helper); test_intro_once green 3 of 3 on a quiet machine, like the base.
Red before us, same failures on the base: test_nq_nav, test_nq_page, test_ascend_bots, test_polish_1230, test_w26_q_old, test_w26_start_by, test_no_old_nav, perf_sweep static (trading, 604.7 KB > 600).
Not done: nothing was tried on a real iPhone or PC; speed was measured with software graphics only.
