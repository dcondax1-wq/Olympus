# EDITH: the agency part (leads, emails, the day)

Code: `agency/os/leads.py` (find, prove, one record each), `mail.py` (drafts, his yes, replies, opt-outs), `run.py` (the day, briefing, copy and restore), `core/tools_agency.py` (what the agents can call). Shapes: `agency/os/SHAPES.md`. Tests: `python3 -m unittest tests.test_core_edith` (a few seconds, no network).

## The day (`agency_day`, 5 AM, or "find leads")
recover -> answers -> look again at old proof -> test mail -> find -> look -> write -> tasks. Each step and each looked-at business is saved at once, so a stopped run goes on where it was. A day runs once; missed days are caught up with one run; a second worker is sent away. Limits: 40 businesses looked at, 5 worth writing to, 11 minutes a go.

## What it will not do
- **Send.** There is no send tool. He copies an approved email into his own mailbox and says "I sent the email to ...". The mark `delivered` for real mail comes only from that. `mail.Box` is a folder for tests and refuses real records.
- Write to anyone who said no: address, their domain, website and phone are kept for good and an import cannot undo it.
- Send twice. An uncertain delivery is held until he says if it arrived.
- Go out without: a fault found on the site within 7 days, an address they print themselves, 10 reviews at 4.3 stars with one from the last year, his name, agency name and mailing address, a way to say no, and his yes to exactly that text. New rules or another area end every earlier yes.
- Guess. A robot check, a refused page or no answer is "not checked", never a fault. Such a site gets three days, then rests.

## The do-not-contact lists (needed before any email)
Three older lists live only on his computers: `suppress.txt`, `optouts.json`, `agency_never.json`. If one is missing or does not read, no email is written, approved or marked ready, and EDITH names the file. Copy them from the PC into `$OLYMPUS_HOME/stop-lists/`, or he confirms once that there are none (`stop_lists_none`, his own tap). EDITH's own stops are also kept in `stop-lists/edith.txt`, outside the database. A website whose robots.txt refuses us is never opened again.

## On the Mac
`agency/os/NEEDS.txt` names every file outside this folder and core that must be installed (about 9 MB, only the counties inside his 35 miles).

## Sources
`pool` = the town and county lists in the repo (says its age when older than 30 days). `map` = OpenStreetMap asked live, one answer, no pages. The map's word search (Nominatim) refused the word "roofing" on 2026-12-30, so it is not used. "Which source works best" compares them; under 20 looked at it says "too few to judge".

## By hand
- His list: put a CSV or JSON in `$OLYMPUS_HOME/import`, then `lead_import` (only looks) and again with `go`.
- Reviews: `lead_proof` with the page, the number, the stars and the exact day of the newest one.
- A second opinion: `mail_second_look` lets GPT look for unsupported claims, when GPT is connected and he says yes.
- Copy: `agency_export`, `agency_restore` (same ids, newer records here win).
- `agency_replay`: the bad nights with invented businesses in a throw-away folder.

## Only seen with samples so far
Delivery, uncertain delivery, follow-ups, replies, opt-outs, restore on another computer. The search, the website looks and the drafts ran for real on 2026-12-30 (results are private). The connected agency mailbox was never read: none is connected.
