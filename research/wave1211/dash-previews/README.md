# Wave 1211 · dash-previews (owner 2026-12-10 21:40 ET)

`out/index.html`: one self-contained phone page (inline CSS/JS/SVG; the two live screenshots are inline JPEGs). Opens on **Home**;
the bottom tabs are Home, Trading, Planner, Agency, More (More has Activity, Bots, MFFU, Money, JARVIS). Each design shows a big
number and a short name, so the owner replies like "Home 3, Planner 7, Bots 2". `out/contact_sheet.png` = every design at a glance.

| tab | designs | what |
|---|---|---|
| Home | 6 | 1 = today's live page (screenshot), 2-6 new |
| Trading | 6 | 1 = today's live "Two bots, two words" (screenshot), 2-6 new |
| Planner | 10 | the earlier P01-P10 (P01 = prior/Main.dc.html) |
| Agency | 10 | the earlier A01-A10 |
| More · Activity / Bots / MFFU / Money | 5 each | new |
| More · Payouts / PC health / Needs you (Decide cards) / Menu | 6 each | `designs2.py`, OLYMPUS NIGHT look (black, violet glow, gold, mint); real Dec 10 numbers, ACCOUNT_RULES payout rules, the open cards in business/decisions.json |
| More · JARVIS | 10 | the earlier J01-J10 |

86 designs (62 + the 24 in designs2.py). Numbers = what the live site showed Thu Dec 10 evening (PC report 8:30 PM ET); MFFU sim/eval $ labelled not cash.
Earlier takes: MOUNTAIN_IMAGE -> inline SVG peak, placeholders filled (no names, phone = 555-01xx fictional), text raised to >= 12 px.

Rebuild: `python research/wave1211/dash-previews/build.py`. Check: `node check.js out/index.html <dir>` (no cut-off / overlap / <12 px
at 390x844: clean on all 62), then `python sheet.py <dir> out/contact_sheet.png`. No live site file was touched.
