# AGENCY BOT: the nightly lead machine

Owner, 2026-12-16: "start building the marketing agency to the peak of it ... a full running bot, and then get the data."
One command finds local businesses that need a website, checks their sites, scores them, writes a short outreach draft for the
best few and keeps the pipeline. **It never sends an email or a text, never calls anyone and never spends money.** Every draft
waits for your OK, and you send it yourself.

## The one command

| What | Command |
|---|---|
| The nightly run | `python tools/agency_bot.py` (same as `python -m agency.bot run`) |
| Offline (repo files only, no site checks) | `python tools/agency_bot.py --no-network` |
| Your private drafts + phones for the leads the Agency tab shows (PC, mornings) | `python tools/agency_bot.py sheet`, then open `data/agency_bot/today.html` |
| Where things stand | `python tools/agency_bot.py status` |
| You approved / sent / got a reply / booked a call / won / lost | `python tools/agency_bot.py mark <lead id> approved` (`sent`, `replied`, `call`, `won`, `lost`, `skipped`, `dnc`) |
| The Agency tab's Approve / Skip taps | Agency tab > Export my decisions, then `python tools/agency_bot.py import agency-decisions-<day>.json` |

## The focus: one trade, close to home (2026-12-28)

One setting: `agency/focus.json`, `"focus": "roofing"`. `"remodelers"` = the same machine for remodelers. `"all"` = every trade, as before. A wrong word stops the
run and says so. For one run only: `--focus all`. Code: `agency/focus.py`, tests: `python -X utf8 -m tests.test_agency_focus`.

| With a focus on | |
|---|---|
| Who | that trade, Maryland, within 35 miles of Frederick, nearest first |
| Website checks | the focus first, so every roofer is checked before anybody else |
| Drafts | only shops with proof of life (`agency/nightly/proof.py`) and something true to open with: no website, a dead one or a weak one |
| Words and price | the opener for that reason from `agency/roofing_kit.json`, the Call engine ($500 + $299 a month) |
| `data/agency_bot/today.html` (private) | the next 40 to look up and call, with the map, the number and the words |
| Every other trade | stays in `data/agency_bot/leads.json` behind the focus; waiting drafts step back and return when the setting changes. A draft you approved stays |
| The public file | says "A roofer in Frederick", never the name or the website |
| The nightly website maker | builds only for proven shops of that trade, nearest first |

Proof of a real shop goes in `data/agency_bot/proven.json` (private, git-ignored; the record is in the top of `agency/focus.py`), never in the public
`agency/nightly/proven.json`. A cloud run has no private folder, so it drafts nobody: the drafts come from the machine that holds the proof.

The roofing kit: `agency/roofing_kit.json` (the words for the phone) and `agency/roofing/` (offer, agreement, sample report, first 7 days). After a price change:
`python -m agency.roofing_kit`.

**Schedule it nightly** (about 3 minutes, safe to repeat, a dead network or a missing source never stops it).
Recommended split: the nightly run in the cloud keeps the Agency tab fresh with zero effort; on the PC each morning `python tools/agency_bot.py sheet`
(about 30 seconds) writes your private sheet with the drafts and phone numbers for exactly the leads the tab shows, and your `mark` / `import`
steps land there.
`python tools/agency_bot.py --check 60 --guess 40 --daily 10`
On the PC: a Windows scheduled task at about 02:30 ET (the private pipeline file then lives on the PC). In the cloud: a fresh session
each night runs `pip install duckdb` (for the newest Overture release; without it the repo's lead files are used) and the same line,
then commits only `tools/web_public/renaissance/agency_bot.json` (the public summary). A fresh machine has no private folder, so the
bot picks the pipeline up from that public file (the waiting drafts keep their stage, nothing is drafted twice, the queue still stops
at 30); your sent / replied / won marks live where you record them (the PC).

## Five websites a night (agency/nightly/, 2026-12-26)

**Flagship looks (2026-12-27).** A proven shop gets the full scene of its trade by itself, two or three versions each, so two shops of one trade never look alike:
plumber = turn the valve, the water drains; heating = the cold house warms up; car repair = turn the key, the lights explain themselves; roofer = lay the shingles before the rain;
dentist = tap what you stopped eating; barber = turn the chair; deck builder = pull the tape; car detailer = slide the light. Code: `flag.py`, `flag_more.py`; files `agency/f/kit/<scene>/`.
A hair salon, restaurant, electrician, painter, landscaper still get an older look (no flagship sample yet). The finished paid site is automatic for the flood, house and dash looks (below). For the other flagship looks go-live stops and says so.

**No public address before his yes (2026-12-27).** A draft with a real shop's name is only a file until the owner says yes to that shop, in his own words:
`python -m agency.nightly.run decide "yes <code>"` ("keep" is not a yes). Every publish runs `python -m agency.nightly.hold <built folder>` first: it takes all other nightly drafts,
their pictures and their links out of the built copy.

**Call list (2026-12-27).** `python -m agency.nightly.callgate` (runs by itself after every build of the list or the drafts): only a proven shop has a draft link and may be a call
for today. All others stay on the list, marked `unproven`, and the caller page says "look them up first".

**Proof of life first (2026-12-27).** No draft and no call without a record in `agency/nightly/proven.json`: a public listing with 10+ reviews, 4.3+ stars, a review from the last
12 months, the trade in the listing's own words, no working website of their own, no chain, no money complaint, looked at in the last 60 days. Fewer shops pass = fewer drafts.

| What | Command |
|---|---|
| Who passes, and why not | `python -X utf8 -m agency.nightly.proof` |
| Find shops worth a closer look (private list, not proof yet) | `python -X utf8 -m agency.nightly.proof find frederick,hagerstown` |
| Take drafts without proof off the page (files stay) | `python -m agency.nightly.run retire` |

Then open the listing, search once for a website, and add the shop to `proven.json` by hand.

| What | Command |
|---|---|
| Tonight's candidates (to look up by hand or by a web search first) | `python -m agency.nightly.run pick` |
| Build, check and publish 5 | `python -m agency.nightly.run make --reject <id>,<id>` |
| Throw one of tonight's away and build the next best | `python -m agency.nightly.run swap <code> has a site` |
| Your Keep / Skip taps (the page copies this line for you) | `python -m agency.nightly.run decide "keep <code> skip <code>"` |

It takes the best leads with no website, a dead one or a weak one, one per trade a night, never a name that looks like a person, never a
business twice, and never one whose likely web address already answers (two public DNS services must say "does not exist"). Eleven looks, each
with one idea only its trade could have: slide the storm off the roof, turn the heat up, tap what is wrong, one switch lights the house, pull
the drawing off the room, four seasons in one yard, the name wall to wall, tap a color, a mouth that is a two-minute brushing clock (dentist), hair you can comb, color
or cut (salon, barber), a table where the light follows the hour (restaurant). The words are general trade knowledge: no reviews,
licences, years or prices are invented; the line on top says it is a draft and not their site.

Every draft is opened on four screens before you see it (small phone, phone on a slow line, tablet, computer): speed, weight, cut-off or
unreadable text, tap size, the right phone number, no outside address, no broken picture, plain words. One finding = thrown away and the next
business takes its place.

Nothing piles up: an undecided draft leaves the page after 7 days and is deleted after 120; a skipped one is deleted after 30; **a kept one
stays, so tap Keep before you show a link to anybody**. New files stop at 9 MB in 7 days (five drafts are about 0.4 MB). The page reads
`tools/web_public/agency/nightly/data.json` (no phone, email or street); the phone stands only on the draft itself and on the private sheet
`data/agency_bot/websites.json`. Shared pictures and fonts: `tools/web_public/agency/f/kit/` (all CC0 from Poly Haven or our own renders,
fonts OFL; sources in `credits.json`; made once by `agency/nightly/photos.py`).

## From yes to live (agency/golive/ + tools/web_public/agency/live/, 2026-12-27)

After a yes, ONE client file becomes the finished site in the very look of the draft they liked. Nothing is sent and nothing goes online by itself.

| What | Where |
|---|---|
| Who stands where and the one next thing | the row "From yes to live" on the Agency page (`agency/live/row.js`, reads the client desk on his phone only) |
| "Change my hours", "swap this photo" in plain words, before and after, approve, take back | `agency/live/?client=<id>` (made-up shop: `?example=1`) |
| The finished site as a zip for the host | the same page, "Save the finished site" (only when nothing is missing) |
| Client file from a yes to a flagship draft: brings the draft's words, lists what to ask | `python -m agency.golive start <code> <client.json>` |
| The same on a computer, checked page by page | `python -m agency.golive build <client.json>` |
| One change on a computer | `python -m agency.golive change <client.json> "Saturday 9 to 1" --yes` |
| The monthly care page | `python -m agency.golive care <client.json> --month 2027-01` |
| All papers too (proposal, both invoices, run sheet) | `python -m agency.deliver <client.json>` |
| The dress rehearsal with a made-up shop, lead to care, about a minute | `python -X utf8 -m agency.golive rehearse` |

A client file never goes into the repo: keep it in `data/agency/` (git-ignored). A site is refused as "live" when it is a made-up shop, when
an essential is missing (phone, email, town, services, hours for every day, web address; for a restaurant a photo of its own room), or when a
sentence claims something unproven (licensed, insured, best) until he ticks that he saw the proof. The looks are drawn once, in
`agency/nightly/looks.py`; after any change there run `python -m agency.nightly.export`. Test: `python -X utf8 -m tests.test_agency_golive`.

Flagship looks (flood = plumber, house = heating, dash = car shop): `live/flagcore.js` fills the draft of `agency/nightly/flag.py` (same export). In the client file under `site`:
`promises_ok` (true only after they agreed to every promise on the page; the phone has a tick for it), and only if they want them `prices` ([["Same size, new tank", "From $1,450"]], also `Repair it`, `A bigger one`, `Yearly check`),
`license`, `reviews`, `makes`, `hero`, `ways`, `faq`, `last`. What nobody gave is left out; what the site needs stops it with a sentence. A sentence with "goes here" never goes live.

## What one run does

| Step | What | Source / rule |
|---|---|---|
| 1. Leads | Free public sources only, 60 miles around Frederick (since 2026-12-26; `--area` has the smaller ones) | the 16-town list (OpenStreetMap + Overture, `tools/web_leads.py`), the county lists (`tools/web_leads_counties.py`), the newest monthly Overture Maps release (anonymous download once per release, needs `pip install duckdb`). No paid API, no login, no key, no scraping |
| 2. One row per business | Same id, phone, own website, or the same name within 150 m | |
| 3. Never contacted | Chains; `agency/suppress.txt`; the caller portal's never-again list; call opt-outs; the National Do Not Call download when the PC has one; anyone you marked `dnc` | a do-not-contact always wins, even over your OK |
| 4. Website check | Home page only, robots.txt obeyed, 600 KB max, 10 s, cached 30 days | down? not built for phones? slow? not secure? old copyright? no title / description for Google? A timeout is "could not tell", never "down"; an address that seems gone is only "down" when two public DNS services both say it does not exist |
| 4b. "No website" double-check | The likely `.com` address of the best no-website leads | counts as their site only when the page shows THEIR phone number (or full name + town) |
| 5. Score | Trade value first (roofing / HVAC / plumbing high, restaurants low, `tools/lead_value.py`) + no website (best) / site down / weak site + phone / email / storefront / hours + how close to Frederick + newly listed this month; less when the map itself is not sure they are still open | ties go to the closer business, never the alphabet |
| 6. Drafts | 10 new leads a night, never more than 30 waiting; one you did not decide on for 7 days steps back (it may return after 60) so the freshest are on top | email when the business lists a public email, else a 30-second call opener + voicemail; message 1 under 120 words with one real fact about their business, the price in message 2 (day 4), a short close-out (day 10). The outreach-composer skill's slop test; CAN-SPAM lines; marked NOT READY until your name, agency, email and postal address are in `agency/config.json` |
| 7. Pipeline | new -> drafted -> approved -> sent -> replied -> call -> won / lost (+ skipped, dnc) | the bot only ever drafts; every other step is yours. Each lead carries its next step |

Prices come from the one price book, `agency/pricebook.json`: no website / broken / weak site -> Starter site ($1,500 + $79 a month,
or $149 a month with nothing upfront); a working site -> Call engine ($500 + $299 a month, 3 months minimum).

## Privacy (the repo and the Pages site are public)

| Side | Where | What |
|---|---|---|
| Private, git-ignored | `data/agency_bot/` (or `$AGENCY_BOT_HOME`) | `state.json` (the pipeline), `leads.json` (the best ones with phones / emails: 300, or `--keep 6000` for the website maker), `drafts.json`, `today.html` (your approval sheet: every draft as a copy block, tap-to-call links), `site_cache.json` |
| Public | `tools/web_public/renaissance/agency_bot.json` (the Agency tab reads it) | counts, $ totals, offers, the next steps and the top leads by business name, town, trade, public website and score. No phone, email, street, owner name or draft text: every string is checked before the file is written, and the write is refused if anything slips |

## Your 10 minutes a day

1. Open `data/agency_bot/today.html` on the PC (or the Agency tab for the list).
2. For each draft: Google the business name (10 seconds; skip it if they already have a site), then Approve or Skip.
3. Send the approved emails from your own account and make the calls by hand, in business hours. Then `mark <id> sent`.
4. Answer replies the same day; book a 10-minute call; on the call offer the Starter site. A yes = the $750 deposit (the first $).

## Honest limits

- Overture and OpenStreetMap often miss a business's website: "no website" is a lead, not a fact. The bot double-checks the best
  ones (their phone must be on the guessed site) and every draft says to Google the name first.
- The stage odds behind the forecast (2% new ... 40% call booked) are estimates until your own calls replace them.
- Business emails are rare in the free data, so most drafts are calls (the email is ready for when they say "send it").
- Sample-site links need a neutral public address (`tools/site_factory_agency.json` `public_base`): until then the drafts offer to
  make a free sample instead of linking one.

Code: `agency/bot.py`, `agency/nightly/`. Tests: `python -X utf8 -m tests.test_agency_focus`, `python -X utf8 -m tests.test_agency_nightly`, `python -X utf8 -m tests.test_agency_bot` (offline, fake pages). Data credit: OpenStreetMap
contributors (ODbL) and Overture Maps Foundation (CDLA-Permissive-2.0 / ODbL).
