# Agency page: roofers, and one job (lane ag-page, night 12-28)

**What he gets:** he opens Agency and sees one roofer, why to call them today, and one button. Under it is a roof that his calls build: every call he logs lays one shingle, today's are coral, 15 chalk boxes are today's goal, 200 finish the roof. A signed client finishes it at once.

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

## What is on the page (`phone.webp`, `mac.webp`, `whole-page.webp`)
1. **Who and why:** the name, town and miles, what is wrong with their website, and one reason for today: wind or rain in the live forecast, or the season.
2. **Call:** his words in big type, what to look at first, the number, answers to eight pushbacks, one tap for how it went, undo. "Wants to see it" asks for the day at once.
3. **Show them this:** the storm sample, playing. One tap to open it, one to put their name on a page.
4. **What you sell** in one sentence with the price. **What you say**, with practice.
5. **Where you stand:** called, talked, want to see it, clients; every visit and call-back by name; dollars a month against $5,000. 0 is 0.
6. **Two doors:** his call list, and All agency tools (the old tab, whole).

**Order:** visits and "wants to see it", then "ask for the yes", call-backs, new roofers, second and third tries. "No" and "never call", from any agency page, always win. If the do-not-call list cannot be read, nobody is shown.

**Money on the page:** one client is $500 + $299 a month, $1,397 for the first three months. $5,000 a month is 17 clients. The page says that 200 calls for a client is a guess.

**Names stay private.** When the public file says "name on your private sheet", the page asks for the sheet. He opens `today.html` or pastes it; it stays on his phone. A new sheet never drops a visit or call-back he already has. Tried with a sheet made by the kit branch's own code and made-up shops.

**Changing the trade:** words, price, sample and matching are in `tools/web_public/renaissance/agency_one.json`. The roof drawing is made for roofers.

## Wiring for the lead (I did not touch these)
| File | What |
|---|---|
| `tools/web_public/sw.js` | new cache number, as with every landing. Optional, for offline: `agency.html`, `agency-one.css`, `agency-one.js`, `agency-onecore.js`, `agency-roof.js`, `agency_one.json`, `agency-all.html`, `intros/agency-b.html` |
| `tools/build_web_dashboard.py`, `jarvis/apps.js`, `olympus.js` APPS | nothing found that needs a change: `agency.html` keeps its address |
| Land `night-1228-ag-kit` too | the line he copies for his private sheet only works with that branch. This page merges cleanly with it. The kit and `pc` conflict with each other in `STATE.md` |
| `STATE.md` | not touched here |

## Decide before publishing
1. **Real shops are already public.** `renaissance/agency_bot.json` and `agency/leads/top100.json` hold real names; `agency/portal/calllist.json`, `next500.json`, `first100.json` and `leads/towns/*.json` hold names and phones. That was there before tonight and breaks the rule in AGENCY.md. I added none.
2. **Do Not Call.** The numbers are not checked against the list yet (kit report). The page tells him to call only when Google Maps shows the same number. It cannot check that for him.
3. **Two rules disagree, I followed the kit:** three tries (day 0, 3, 7), while `trade_scripts` says never a third call; and best hours 10 to 12 and 2 to 4, while `callrules.json` says 8 to 9 and 4 to 6. The legal hours still come from `callrules.json`.

## Speed (slow 4G, processor slowed 4 times, no graphics chip)
| | New | Old |
|---|---|---|
| First words | 0.7 s | 0.7 s |
| Who, why and the button, do-not-call check done | 1.1 to 1.2 s | not measured |
| Things jumping while loading (layout shift) | 0 | 0.27 |
| Loaded in the first 7 s | 340 KB | 573 KB |
| First picture of the intro (first open only) | 1.9 to 2.0 s, just inside the 2 s limit; 2.06 s once while the machine was busy | about 3.5 s |

The intro then plays for 3 seconds, so the page is free at about 5.4 s on that first open. Three quick taps end it. To drop it, remove the `intro.js` line in `agency.html`.

## Checked
| Check | Result |
|---|---|
| `test_agency_one`: the rules, plus a real browser at 375, 390, 820, 1280 and 1440 wide, dark and light, the buttons, reduced motion, no 3D, no weather, Sunday, night | 117 of 117 |
| `smoke.py` | 11 of 11 |
| no_gold (without its browser part), no_greek_theme, theme_switch, rooms_map, hearts | pass |
| dash_intros and agency_dashboard, without their browser parts | pass |
| Agency area, 44 suites | 35 passed. 6 stop at their Python browser part, `leads_overture` needs `duckdb`, `trade_scripts` fails 1 check that also fails on the starting branch, and `agency_one` was caught while I was editing it (117 of 117 since) |
| `public_build_privacy` | 58 of 60; the same 2 fail on the starting branch: the old GitHub account name in `kalshi/kalshi_status_vm.py` and `pc/move_bot.ps1` |
| Merge onto `pc` | clean |

Smoke, the area run and the privacy build ran just before the last small edits to the call screen; `test_agency_one` and hearts ran after them.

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
