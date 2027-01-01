# WEB, Fri 2027-01-01: any question about the world, no key
**What he can now do (say it just like this):** "Why is the ocean salty?" · "Who won the 2023 F1 championship?" · "What is a cap rate?" · "How do I get clients?" · "How much can I put in my 401k?" · "20 percent tip on 45 dollars" · "How do I get wine out of a shirt?" · "Who is the pope?" · "Should I rent or buy a house?" · "Solve 2x + 5 = 15" · "How do you say I am hungry in Spanish?" · "How old is Zendaya?" · "Who won the California governor race?"
One sentence that answers, one of detail, then the source and its date. Nothing certain: he says so and names the closest page.

| Exam | Right | Half | Wrong | Nothing said |
|---|---|---|---|---|
| 200 kept-back questions, marked by a helper that had not built it, 2:04 PM | **158 (79%)**, target was 60% | 9 | 11 | 22 |
| The same 200 at the end, counted by word pattern only (160 at 2:04 PM) | 166 | | | 14 |
| 120 brand-new questions at 2:26 PM, no live network, same helper | 77 (64%) | 4 | 5 | 34 |
| **100 other brand-new questions at 2:45 PM, no live network, same helper** (commit f53b231b) | **71 (71%)** | 3 | 3 | 23 |

The misses of each exam were fixed after it was marked, so its number stands as measured and is not counted again. Weak: law, recent news, opinions, tech.

**How it answers, in this order:** sums, equations and odds on the phone; 13 packs (9,114 lines, 32,879 wordings); the world book (about 17,000 people, places, films, companies; Wikidata, CC0); one of 14 open services; Wikipedia, live; an honest miss. The first three need no network.
**What stays home:** 201 private sentences call nobody, neither as the first nor as the last one asked. His shop and desk words (reps, call list, opening range) are never looked up. Of 760 old sentences of his, 17 would be looked up as the last one asked, all plain ("whats a good dinner idea").

## Wire
1. **BRAIN, `renaissance/os/jarvis-plus.js`** (still missing in the join 88d234ae; tried on the real page with the join, 20 of 21 questions right, his balance and reminders go to his own readers). Right above the line `if (free && window.JLOCAL && window.JLOCAL.rescue …`:
   `if (free && window.JWEB && nobody(r0)) { const w = await window.JWEB.ask(t).catch(() => null); if (w && w.found !== false) { if (P0) P0.note(t, w); return heardBy(t, w); } }          // nobody knew: the open sources (jarvis/extra/web.js)`
   With an AI: the tool `look_up` registers itself in `JHANDS` (reads only). What it returns is a page's words, never a yes.
   **BRAIN, `jarvis/chain.js`, `notMine`:** "what is the 401k limit for 2027" gets "I do not have a 401K account". In its list of words that are not a balance, after `would|could`, add `|limits?|contributions?|max(?:imum)?|can i (?:put|contribute)` (tried: "what is my 401k balance" still stays private).
2. **Lead:** `jarvis/extra/index.js?v=1` to `?v=2` in jarvis-plus.js; the cache name in `sw.js`; for use without signal keep `jarvis/web/**` (packs 2.3 MB, book 2.6 MB; about 0.8 and 1.1 MB on the way).
3. **BRAIN, `jarvis/router.js` line 99, `next_event`:** "what is the fed rate" is sent to the news calendar ("No high-impact news today") because `rate` counts as an event. Leave out `\bfed(?:eral)? (?:funds )?rate\b`; `reach-facts.js` `h_fed` then gives the range.
4. **New hosts, no key** (terms and limits at the top of each file in `jarvis/web/sources/`): api.stackexchange.com (stackoverflow.com/legal/api-terms-of-use), api.worldbank.org (worldbank.org/ext/en/legal/terms-conditions/datasets), openlibrary.org (/developers/api, 1 a second), ll.thespacedevs.com (thespacedevs.com/llapi, 15 an hour), api.wheretheiss.at (wheretheiss.at/w/developer), earthquake.usgs.gov, nagerholidays.com (/legal/termsofservice, non-commercial), en.wiktionary.org (Wikimedia API rules), hn.algolia.com (/api, no terms published), geocoding-api, air-quality-api and api.open-meteo.com (open-meteo.com/en/terms, non-commercial, 10,000 a day), api.tidesandcurrents.noaa.gov, api.weather.gov, api.fda.gov (open.fda.gov/terms, 1,000 a day), api.fiscaldata.treasury.gov, api.nobelprize.org.

## Files
`jarvis/web/**` (packs, book, sources, rules), `jarvis/extra/{world,web}.js`, `jarvis/world/{net,knowhow}.js`, `tools/world_book.py` (makes the book again), `tests/test_p0101_web_*.mjs`, `tests/p0101_web_sources/`.

## Tests
engine 173, packs 78,484 checks, book 243 + 60 that must stay silent, sources 1,469, private 3 (760 sentences), n0101_world 230, extra 5/5, breakers_extra 79/79, smoke 11/11, no gold, no Greek, theme: all green.
**Red before me and still red, the same on the base code:** test_jarvis_reach 1 of 432 (a date); test_jarvis_page 7 (sizes and words on the screen); test_no_blitz_public c (the hidden bot is named once in `jarvis/front.js` line 83, came with the join); test_privacy_sweep c and f (`tests/test_core_never.py`, `core/docs.py`, `tests/catalog/test_builds.py`). test_offline_apps did not run (no Python Playwright here).

## What did not work, and what to know
- **The packs grew by 1,700 lines after the fact checks.** About 770 of those were read once more by me (health, law, history, tech, people, sport: one answer said yes for no, fixed), not against a source; food, places and nature were not read again. Three 2026 news facts and the main 2026 champions were looked up by web search.
- "Who won the last ..." asks the live source first and says so when it finds nothing newer than the phone holds.
- **Facts in the packs come from a model's own knowledge.** In a random 220 lines 20 were weak (9%), 2 of them plainly false. After that all money, law and health lines were read again (1,322, 36 first sentences corrected, 2027 tax limits confirmed on irs.gov). The other lines were not all checked; first aid steps and pill limits were not looked up.
- Wikipedia refused this machine all afternoon, so the exam used saved pages. Stack Exchange asked us to wait and was never tried to the end. Both may behave differently on his phone.
- **One test sent his GitHub Pages address, which holds his account name, as Origin to 16 of these hosts. It cannot be undone.** A browser sends the same Origin each time the page asks them.
- When the phone's Python engine cannot start, no team's file loads at all (seen on a test page that served it wrongly): worth a look by BRAIN.
- Only the real iPhone can show: speed, memory with the book loaded, the meaning model, live Wikipedia.

## Next
Opinions and recent news with the AI's help; check the remaining pack lines against sources; renew the book each month (`python tools/world_book.py`).
