# MOVE-A: four main pages live by themselves (2027-01-01; the Agency on branch `day-0101p-agency`)

Owner: "Nothing really moves unless I make it move", "Move every page". Layout, words, colours and numbers are as before. Held still (Settings): nothing moves.

| Page | What moves now | Changed pixels in 1.2 s, phone / wide |
|---|---|---|
| Trading | a light runs along the session to the last price, a faint wave leaves it; soft light over the grid, glimmering cells, sparks, dust | 6.5 / 5.8 % |
| Planner | the sun's rays turn, stars twinkle, a light runs along the horizon, clouds and town lights drift; at night an aurora, now and then a shooting star | 1.2 to 1.8 / 1.5 to 2.7 % |
| Agency | chimney smoke, window and door light, drifting clouds, birds, leaves; on a slow machine only the smoke and the lights | fast level 3.4 to 4.4 % (phone); slow machine 0.1 to 0.7 / 0.3 to 0.4 % |
| Live chart | two lights along the price path, light along the levels, a sweep through the grid, light round the newest candle | 3.9 / 2.8 % |
| Cards below | a slow sheen on the main card; on Trading light runs along each account line and each calendar line | |

"Changed" = differs by more than 8 of 255. Before: 0.00 to 0.13 %. On the live chart only light moves: words, last price and candles are the same with and without it.
How it is built: one `*-life.js` per page on its own layer, reading the page's own camera. It stops in a hidden tab, off screen and under an intro film, and draws fewer pictures on a slow machine.
New: `renaissance/{trading-life,planner-life,agency-life}.js`, `renaissance/livechart/life.js`, `tests/test_p0101_move_a.cjs`, `tests/test_late_slide.{cjs,py}` (in the olympus area).
Changed (bump `?v=`): `trading-hero.js trading.css trading-wide.css wcdawn.js wcdawn.css planner-wide.css`, `livechart/desk.js livechart/kit.js`, and the files that import them (`twowords.js`, `wcday.js`, `planner.js`, `livechart.html`).
Agency branch, also bump: `agency-one.js agency-one.css agency-roof.js` (imported by `agency-one.js`, `agency.html`) and `theme.js` (every page).

Lead: `livechart/desk.js` and `livechart/kit.js` are packed files. Carry both small changes into their private sources, or the next pack drops them (desk.js: the read-only hook `view.life`; kit.js: the replay clock sleeps in a hidden tab).

Agency, two causes, both on the base too, the moving picture only made them more frequent:
1. "Page already revealed": the browser drops a slide when the new page is not on the screen 4 s after its start; its promise fails before `pagereveal`. `theme.js` now takes it at once and lets only that one message pass.
2. "One call, one shingle": the roof waited for the call window's close event, which comes with the next drawn frame. The tap now lays the shingle itself; an undo right after it stays undone.
Also out: the camera lean on scroll (12-28). The small lean with a computer's mouse stays.
Cost: without a graphics card a falling shingle runs at about 31 pictures a second on the phone (before: about 40), 13 wide (20). The page after the Agency: 75 to 117 ms (61 to 92).

Tests, final: shared test green on all four pages. Agency suite on the last version 20 of 20 in a row, 5 of them with the processor slowed 4x; base slowed 5 of 5. Two long runs before that were not clean (1 of 20: cause 2; 3 of 20: my own new check drew too much, now without drawing). test_agency_one 156/156, late_slide 6/6 (base 2/6), no gold static 9/9, motion_everywhere 13/13, motion_once 17/17, theme_switch green; test_ren_trading 55/55; test_planner_page 170/170; test_livechart 47/48 (on the base too, per helper); test_intro_once 3 of 3 before the theme.js change.
Red before us, same failures on the base: test_feel (2), test_hearts (jarvis_brief), test_nq_nav, test_nq_page, test_ascend_bots, test_polish_1230, test_w26_q_old, test_w26_start_by, test_no_old_nav, perf_sweep static (trading, 604.7 KB > 600).
Not done: nothing was tried on a real iPhone or PC; speed was measured with software graphics only.
