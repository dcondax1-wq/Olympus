# LEADS, night 01-01

He names a trade and a town, gets the shops with a weak site, worst first, and a better page for the worst one. Nobody is contacted.

## Say this
| Sentence | What comes |
|---|---|
| **"Find me five roofers with a bad website in Portland"** | "The worst page: X", one short line per shop, a draft ready |
| "Yes" or "Show me the draft" | the page: their name, phone and own list of work where it could be read; unknown facts are dashed blanks |
| "Before and after" (button) | their own old page against the draft, one slider |
| "What did you fix" | up to three points for the talk with the owner |
| "Tell me about number two", "skip that one", "five more", "same for plumbers" | moves through the list |
| "Write the first email for number two" | hands it to the email team; he sends it himself |

Best first try: **"find me five car repair shops with a bad website in Portland"**. Real run: four weak sites and one with none on the map, 15.7 s. Roofers in Portland are thin: ten on the map, an early run found no weak one. Car repair gave more there; other trades are not measured.

## Wire
1. Rebuild the pocket engine after the join: `python3 tools/pocket_build.py`. Without it the phone has no `core/tools_finder.py`, the never-contact list cannot be read, and **he shows nobody, on purpose**.
2. Release: new `?v=` tags for the site60 files below (`looks-d.js` is new), and `jarvis/leads/*.js` + `jarvis/extra/leads.js` into the offline list. Import lines: `work-block.js:11`, `leads/index.js:37`, `extra/leads.js`.
3. MIND: an open list must hear "show me the list" and "number two" before the ear does. Until then `first()` in `extra/leads.js` wraps `JARVIS_SMART.ask` after the first list; delete it once the teams are asked first.
4. Hosts, if the page ever gets an allow list: `nominatim.openstreetmap.org` (town), `ovp.dresel.systems` and `overpass.private.coffee` (shops), `data.commoncrawl.org` and `index.commoncrawl.org` (page copies), `dns.google` (is the address alive), and the shops' own https addresses (one knock, no referrer). Free, no key. Only trade and town go to the map. OpenStreetMap must be credited (ODbL); replies carry `from`.

## Changed
New: `core/tools_finder.py`, `jarvis/leads/{index,trades,places,crawl,check}.js`, `jarvis/extra/leads.js`, `site60/looks-d.js` (painters: tap a color, the wall is painted).
Edited: `site60/{index,page,stage,looks,looks-b}.js`: movement on scroll, a call bar on long phone pages, no empty prices, their old page in before and after, and the full-screen close button shows its cross again (it was blank).

## Tests
- Mine: parts 58, talk 66, page 21 (real page, pretend net), engine 4. All pass.
- site60: 390 + 464 pass. Smoke 11/11, no gold, no Greek, pocket private, core never / shops / earn / edith pass.
- JARVIS agent, chain, follow, jobs, ready, work, zeus, biz, truck pass.
- **Red before me too, same failures on the base:** repo_secrets 13/14 (`research/lit/taught/watch.py`), public_build_privacy 58/60 (pyodide file), book 145/146, human 328/334, bank 370 (floor 385).

## Only the real thing can show
- Speed on his phone. The 15.7 s was this machine, the team limit is 20 s; on a slow line he may get a shorter list.
- On a computer with the engine running he opens the sites live (`shops_look`, 3.7 s for five here). On a phone he reads public copies, often weeks old, and says the date.

## What did not work, or is not proven
- The map misses many shops, and "no website on the map" does not mean none exists: search the name first. In the real run ten sites could not be looked into.
- "Does not open" from a phone is a knock, not a proof. Open the site once before telling an owner.
- I asked Common Crawl too often while building (about 800 requests) and was refused for a while. Now it stays under 260 a minute and rests 15 minutes when refused.
- `overpass.private.coffee`: its terms for business use I only saw second-hand. Read them before selling this as a service.
- Dayton plumbers gave one unsure and four without a site. Small towns will often be like that.
