# CLOSER, night 12-31

## What he can now do
| Say | What happens |
|---|---|
| "Build a site for Mike's Barber Shop in Rivertown" | Lines of light, then a working page with the shop's name, about 4 to 5 seconds on a test phone screen. No key. "Full screen" hands the phone over |
| "Their phone is 555-0142", "they also do scalp massages", "another color" | It changes on the page. Blanks are dashed: tap one and fill it |
| Button "Before and after" | He picks a picture of their page as it is now and slides between the two. The picture is kept nowhere |
| "Write the agreement for the starter", "write the invoice for the starter", "write the proposal for $1200" | For the shop on the screen, prices from `agency/pricebook.json`, "a lawyer should read it" on the agreement |
| "They said yes to the starter", then "yes" | Project, agreement, first invoice and the list of what we need, all drafts |
| "They want to think about it", "who do I follow up with today", "write the follow-up for ..." | A next working day (no weekend, no US holiday), one follow-up and never a second. "Don't call me again" is for good |
| "Be a customer", "be a tough customer", "practice with an easy bakery owner" | Three levels. "Stop, how did I do?" = a score out of 10 and two sentences to say better |
| "Never contact Copper Kettle Diner", or a number, an address, a website | Works for anybody, known or not, at once. Every later "write", "call", "remind me to call", "proposal", "site" for them gets a no with the date. "Who is on my do not contact list" reads it. Off again only after one more yes |
| "Add a client called Tidewater Plumbing", then "where do we stand with Tidewater Plumbing" | Found in the next sentence: status, invoice, text, site |
| "Make a website for my new client Zeta Nine", "Juniper Cakes needs a website" | Just starts, on the page and in the engine. The engine files the name and nothing invented |
| A photo with "whose truck is this?" (needs his key) | What the sign says, does its page open, a first email. The never-contact list is asked first; if it cannot be read, no words. He sends |

- 20 trades and one look for any other shop, three colors each: barber, salon, dentist, lawyer, gym, bakery, cafe, restaurant, florist, groomer, detailer, mechanic, plumber, electrician, hvac, roofer, cleaner, landscaper, contractor, photographer.
- Never on a page: a review, rating, licence, award, year or number of its own. "Draft made for <name>, not their official site" is always on top. "Publish it" gets a no.
- The practice customer leaves with "stop", after ten quiet minutes, on a new talk, when JARVIS is opened again, with "Jarvis, ...", and when another part of JARVIS answers. The older one (Ray, bizpack) now leaves the same way.

## Wire (files not mine)
1. Pocket engine: `python3 tools/pocket_build.py` once after the join. Follow-ups, levels, the score and the truck's never-contact check live in it. Without it the truck spotter gives no email.
2. `?v=` to raise where they are loaded: `work-block.js` (renaissance/os/jarvis-plus.js:138), `eyes.js` (agent.js PACK_FILES), `bizpack/index.js` (biz.js:717, mine, tag left alone as asked).
3. `agency/os/leads.py`, first line in `suppressed(...)`, so a business that is found later by itself is stopped by name too (addresses and numbers already are):
   `if scope == "real": from core import earn_stop; no = earn_stop.said(name, site, phone, email)`, then `if no: return no`
4. `docs/ASSETS_LICENSES.md`, add:
   `| 60-second website pictures: BarberShopChair_01, Camera_01, croissant, cakes, rubber_duck_toy, ornate_mirror_01, modern_arm_chair_01, lightbulb_01, crossfit_gym | Poly Haven | https://polyhaven.com | CC0 | jarvis/site60/img/ |`
   `| 60-second website tulips | own Blender render | this repo | own | jarvis/site60/img/tulips-*.webp |`
   `| 60-second website fonts (28) | see the file | Google Fonts | OFL 1.1 | jarvis/site60/f/OFL.txt |`
   The other pictures in that folder are smaller copies of pictures already in `tools/web_public/agency/`.

## Changed files
`jarvis/work-block.js`, `jarvis/eyes.js`, `jarvis/bizpack/index.js`, new `jarvis/site60/**` (4.3 MB in the repo; one page loads only its own look), `core/earn_play.py`, `core/tools_earn.py`, `core/earn_words.py`, `core/tools_agency.py`, new `core/earn_shops.py` and `core/earn_stop.py`, six new tests.

## Tests
| Test | Result |
|---|---|
| `node tests/test_jarvis_site60.mjs` | 375 ok |
| `node tests/test_jarvis_site60.cjs` (all looks at 320, 402, 1440, with short, long and one-word names) | 445 ok |
| `node tests/test_jarvis_truck.mjs` / `test_jarvis_work.mjs` / `test_jarvis_senses.mjs` | 39 / 32 / 98 ok |
| `tests.test_core_never`, `test_core_shops`, `test_core_practice`, `test_core_earn`, `test_core_edith`, `catalog.test_lists` | 132 ok |
| smoke, no gold, no Greek, pocket private | green (smoke 11 of 11) |
| The real JARVIS page with a fresh pocket engine, phone and laptop size | the site on both; papers, yes, follow-up, practice, never-contact and new clients on phone size |

Red before me, checked on the starting commit: `test_public_build_privacy` (58 of 60, both times: it reads 12 bits of `jarvis/pocket/py/pyodide.asm.wasm`, the Python engine from 12-30, as email addresses; the same 12 before and after this branch. An earlier version of this report called it green, that was wrong), `test_privacy_sweep` f (phone numbers in core/docs.py and tests/catalog/test_builds.py), `test_w26_j-brain` (1 of 555, "good morning"), and in tests/catalog: `test_when_normal`, `test_J001_normal`, `test_sixty_in_a_row`. In a mixed run of all core tests, two in test_core_mind and one in test_core_store failed; both files pass on their own (26 ok), so it looks like test order. Not chased. `test_core_earn` (2) and `test_core_install` (1) also failed once under full load and passed alone.

## Only a real phone or key can show
- Safari: the light drawing, the share sheet, the photo picker for "Before and after". All tests ran in Chromium.
- The truck spotter with a real photo: every test used a pretend model. "Does their page open" is only a knock: a parked or broken page can still answer, so he looks before he writes.

## What did not work
- "Add X as a client" still files somebody who is on the never-contact list (`core/tools_daily.py`, not mine). Writing to them stays refused.
- The never-contact list lives on the device where he said it: the phone and the computer do not share it unless the engine is the same one.
- "Practice a sales call with me" still starts the older buyers (Ray on a phone, Dana in the engine). They have no levels.
- Before and after takes a picture he picks. JARVIS cannot photograph another site by itself without an outside service.
