# Agency page: roofers, and one job (lane ag-page, night 12-28)

**What he gets:** he opens Agency and sees one roofer, why to call them today, and one button. Under it is a real-looking house in Frederick whose roof his calls build: every call he logs lays one shingle, today's are red, 15 chalk boxes are today's goal, 200 finish the roof. A signed client finishes it at once and the lights come on in the house.

## Round two (pictures: `states-phone.webp`, `states-mac.webp`, `moment.webp`, `day-one.webp`)
**Better or worse than ca5480146?** Better. The first version was a flat strip; this is a house he can almost touch, and day one now looks like a roof about to be built.

| Asked | Now |
|---|---|
| Day one, 0 calls | bare boards in evening or morning light, the coming shingles drawn on them in chalk, felt rolled out, a ladder, the first shingle in the air over its place |
| Day one without names | "Open your call sheet", one line on where the file is, and the button opens the phone's own file picker: two taps. "Get it" explains how to get the file |
| Depth | the house, town and sky are our own film renders (Blender), painted onto a live 3D house: the shingles, their shadows, the ladder and the camera are real 3D. It leans when he scrolls. Rain, snow, wet shingles, stars and the hour come from the real forecast and clock |
| The moment | the shingle lifts, drops, two nails, dust, light along the row: about 1.1 s, and the next call can be opened while it falls. The 15th closes the chalk line, 50 / 100 / 150 send light over the roof and birds up, a client finishes the roof and lights the windows. "Wants to see it" glows |
| Intro | gone since ca5480146 |
| JARVIS button | clear of today's row at 390 |
| "Checking the bot..." | hidden until the bot light knows its answer |
| Empty right half on the Mac | the house stands there |
| No 3D, or the phone takes the drawing away, or the pictures never load | a still of the same house (8 small files), everything else works |

**The film recipe is saved** in `film/`: `geo.cjs` hands the page's own 3D shapes to `scene.py`, so the pictures fit the live roof exactly. If the house shape in `agency-roof.js` changes, render again (about 20 minutes on 4 processors, free tools). Borrowed parts are free (CC0) and named in `roof/credits.json`.

## What was wrong with the old tab (`before.webp`)
| Seen at 390 and 1440, dark and light | |
|---|---|
| Too much | about 14 things: street picture, 4-step road, a deck to skip / undo / approve, 20 samples, before and after, HQ, JARVIS box, 5 folds, page list, bot status |
| Wrong first job | the first screen asked him to sort 30 shops, not to call one. "Call" was on another page |
| Many trades, two prices | heating, roofing and others mixed |
| Long | 2,460 px on the phone, 3,194 px on the Mac; a wall of 9 sample cards |
| Decoration | the street picture said nothing; in light mode it stayed black |

## Three directions (`directions.webp`)
| | | |
|---|---|---|
| **A. The roof his calls build** | **kept** | made of the trade itself, changes with every call, reads in a second, works dark and light |
| B. A storm gauge | no | a good tool, but it is left over from the heating version and shows the weather, not his work |
| C. The storm-hit house | no | it is already the sample he shows roofers; twice is once too many |

## What is on the page (`phone.webp`, `mac.webp`, `whole-page.webp` show round one below the first screen)
1. **Who and why:** the name, town and miles, what is wrong with their website, and one reason for today: wind or rain in the live forecast, or the season.
2. **Call:** his words in big type, what to look at first, the number, answers to eight pushbacks, one tap for how it went, undo. "Wants to see it" asks which day he stops by, "Call back later" asks which day they want, up to March.
3. **Show them this:** the storm sample, playing. One tap to open it, one to put their name on a page.
4. **What you sell** in one sentence with the price. **What you say**, with practice.
5. **Where you stand:** called, talked, want to see it, clients; every visit and call-back by name; dollars a month against $5,000, and what 5 and 15 clients pay. 0 is 0.
6. **Two doors:** his call list, and All agency tools (the old tab, whole).

**Order:** visits and "wants to see it", then "ask for the yes", call-backs, new roofers, second and third tries. "No" and "never call", from any agency page, always win. If the do-not-call list cannot be read, nobody is shown.

**Money on the page:** one client is $500 + $299 a month: $1,397 for the first three months, $4,088 in the first year. 5 clients pay $1,495 a month, 15 pay $4,485, 17 reach $5,000. "About 200 calls to a first client" is marked as our estimate, not a promise.

**Names stay private.** When the public file says "name on your private sheet", the page asks for the sheet. He opens `today.html` or pastes it; it stays on his phone. A new sheet never drops a visit or call-back he already has. Tried with a sheet made by the kit branch's own code and made-up shops.

**No intro.** The owner parked them on 12-28 ("forget all of those intros for now"), so the first screen is the page itself. `intros/agency-a.html` is still there, wired to nothing.

**Changing the trade:** words, price, sample and matching are in `tools/web_public/renaissance/agency_one.json`. The roof drawing is made for roofers.

## Wiring for the lead (I did not touch these)
| File | What |
|---|---|
| `python tools/bump_versions.py --apply --base origin/pc` | raises `rooms.js` (404.html, home.html) and the `sw.js` cache number; I only did a dry run |
| `tools/web_public/sw.js` | the cache number above. Optional, for offline: `agency.html`, `agency-one.css`, `agency-one.js`, `agency-onecore.js`, `agency-roof.js`, `agency_one.json`, `agency-all.html` |
| `tools/build_web_dashboard.py`, `jarvis/apps.js`, `olympus.js` APPS | nothing found that needs a change: `agency.html` keeps its address |
| `night-1228-ag-kit` | already merged into this branch, so both land together. `pc` 1adb43fdb is merged in too. In `STATE.md` I kept `pc`'s short version and added the kit's two lines |
| `STATE.md` | needs its line about this page when it lands |

## Decide before publishing
1. **Real shops are already public.** `renaissance/agency_bot.json` and `agency/leads/top100.json` hold real names; `agency/portal/calllist.json`, `next500.json`, `first100.json` and `leads/towns/*.json` hold names and phones. That was there before tonight and breaks the rule in AGENCY.md. I added none.
2. **Do Not Call.** The numbers are not checked against the list yet (kit report). The page tells him to call only when Google Maps shows the same number. It cannot check that for him.
3. **Two rules disagree, I followed the kit:** three tries (day 0, 3, 7), while `trade_scripts` says never a third call; and best hours 10 to 12 and 2 to 4, while `callrules.json` says 8 to 9 and 4 to 6. The legal hours still come from `callrules.json`.

## Speed (slow 4G, processor slowed 4 times, no graphics chip)
| | New | Old |
|---|---|---|
| First words | 0.7 s | 0.7 s |
| Who, why and the button, do-not-call check done | 1.1 s | not measured |
| Things jumping while loading (layout shift) | 0 | 0.27 |
| Loaded in the first 7 s | 341 KB | 573 KB |

## Checked
On the final version, with `pc` 1adb43fdb and the sales kit merged in. Only `public_build_privacy` and the built site ran one step earlier, on `pc` 4b4d2a3b1.

| Check | Result |
|---|---|
| `test_agency_one`: the rules, plus a real browser at 375, 390, 820, 1280 and 1440 wide, dark and light, the buttons, reduced motion, no 3D, no weather, Sunday, night | 119 of 119 |
| The words, price and three tries against `agency/roofing_kit.json` | the same, minus the agency name he has not picked |
| `smoke.py` | 11 of 11 |
| no_gold (without its browser part), no_greek_theme, theme_switch, rooms_map, hearts | pass |
| dash_intros, without its browser part | 31 of 31. Its rule "every tab has an intro" no longer covers Agency, because the owner parked intros |
| Agency area, 45 suites | 37 pass. 6 stop at their Python browser part, `leads_overture` needs `duckdb`, and `biz_models` fails 1 check (its sample file is out of date) that also failed on `pc` 4b4d2a3b1 alone |
| `public_build_privacy` | 58 of 60; the same 2 fail on the starting branch: the old GitHub account name in `kalshi/kalshi_status_vm.py` and `pc/move_bot.ps1` |
| The finished public site, built here and opened at 390 | the page loads with no missing file, and one tap opens the storm sample |

## Not checked
| What | Why |
|---|---|
| A real iPhone and Safari | none here. Look at the roof, the intro and picking the file on his phone before calling it done |
| Python browser parts of agency_storefront, agency_upsells, web_expert, web_audit, web_demos, web_showcase, dash_intros, agency_dashboard, no_gold | Python has no Playwright on this machine. Run `python tests/run_area.py agency` where it is installed, before landing |
| The live forecast | tests use made-up weather. Without it the page gives the season as the reason |
| The offline copy | needs the `sw.js` step |

## Not mine, but you should know
- `money_home` failed 3 checks on the untouched starting branch too (seen earlier tonight, not run again).
- The JARVIS button flashes for a moment on a page where it finds no free place (`jarvis/anywhere.js` shows it before it looks). Other pages share the file, so I left it.

All shop names, people and numbers in the pictures are made up.
