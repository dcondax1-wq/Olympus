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

## What one run does

| Step | What | Source / rule |
|---|---|---|
| 1. Leads | Free public sources only | the 16-town list (OpenStreetMap + Overture, `tools/web_leads.py`), the county lists (`tools/web_leads_counties.py`), the newest monthly Overture Maps release (anonymous download once per release, needs `pip install duckdb`). No paid API, no login, no key, no scraping |
| 2. One row per business | Same id, phone, own website, or the same name within 150 m | |
| 3. Never contacted | Chains; `agency/suppress.txt`; the caller portal's never-again list; call opt-outs; the National Do Not Call download when the PC has one; anyone you marked `dnc` | a do-not-contact always wins, even over your OK |
| 4. Website check | Home page only, robots.txt obeyed, 600 KB max, 10 s, cached 30 days | down? not built for phones? slow? not secure? old copyright? no title / description for Google? A timeout is "could not tell", never "down" |
| 4b. "No website" double-check | The likely `.com` address of the best no-website leads | counts as their site only when the page shows THEIR phone number (or full name + town) |
| 5. Score | Trade value first (roofing / HVAC / plumbing high, restaurants low, `tools/lead_value.py`) + no website (best) / site down / weak site + phone / email / storefront / hours + how close to Frederick | ties go to the closer business, never the alphabet |
| 6. Drafts | 10 new leads a night, never more than 30 waiting | email when the business lists a public email, else a 30-second call opener + voicemail; message 1 under 120 words with one real fact about their business, the price in message 2 (day 4), a short close-out (day 10). The outreach-composer skill's slop test; CAN-SPAM lines; marked NOT READY until your name, agency, email and postal address are in `agency/config.json` |
| 7. Pipeline | new -> drafted -> approved -> sent -> replied -> call -> won / lost (+ skipped, dnc) | the bot only ever drafts; every other step is yours. Each lead carries its next step |

Prices come from the one price book, `agency/pricebook.json`: no website / broken / weak site -> Starter site ($1,500 + $79 a month,
or $149 a month with nothing upfront); a working site -> Call engine ($500 + $299 a month, 3 months minimum).

## Privacy (the repo and the Pages site are public)

| Side | Where | What |
|---|---|---|
| Private, git-ignored | `data/agency_bot/` (or `$AGENCY_BOT_HOME`) | `state.json` (the pipeline), `leads.json` (top 300 with phones / emails), `drafts.json`, `today.html` (your approval sheet: every draft as a copy block, tap-to-call links), `site_cache.json` |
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

Code: `agency/bot.py`. Tests: `python -X utf8 -m tests.test_agency_bot` (offline, fake pages). Data credit: OpenStreetMap
contributors (ODbL) and Overture Maps Foundation (CDLA-Permissive-2.0 / ODbL).
