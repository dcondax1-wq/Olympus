# JARVIS Deep: JARVIS on Claude, in the Claude app (2026-12-25)

A private page in the owner's Claude app. Claude answers on his own plan, with no key, from a dated copy of every dashboard and doc.
It is not live: every answer says how old its data is. It never trades, arms, sizes, sends mail or spends.

## Publish it (the lead): two pages from one code
The platform shuts web search on a page that asks for full access to the computer, on purpose: a page's text could steer the computer
(`sample` doc, contract 0.2.114). So there are two. Nobody works around it: no other way to the web is built into the second one.

| | JARVIS | JARVIS Desk |
|---|---|---|
| For | phone and browser | an app he installs on his Mac or PC from the Claude desktop app |
| Artifact | the one below, slug `472be166-67e4-4478-8e0d-b0e1d9daa09b` | https://claude.ai/artifact/RdNgm5FYDzCzyxifjdnZge (slug `c76f77bd-5f52-4e7a-a955-8caffc141803`), private |
| Has | web search, mail, pages, memory | hands (`hands/README.md`), his screen, mail, pages, its own memory |
| Has not | hands on the computer | web search: it says so in one line and shows one door to JARVIS |

**JARVIS**
1. `python tools/jarvis_deep.py /tmp/jdeep` (about 25 s). It stops, with nothing to publish, if it finds private text (each find is named by file and kind, never by its value).
2. `read_declaration` with the slug: take the version, and look for changes made since.
3. `declare_capabilities` with the first object below, BEFORE the new files. A version comes back.
4. `publish_files`: the slug, that version as `base_version`, `mode: "replace"`, `files` = the list in `/tmp/jdeep/publish.json`, as it stands.

**JARVIS Desk**
1. `python tools/jarvis_deep.py /tmp/jdesk --computer --web-link https://claude.ai/artifact/9njgMMnBdsWzm8eZLwXTVk`
2. First time: `publish_files` without a slug, title "JARVIS Desk", icon and `files` from `/tmp/jdesk/publish.json`. Write the slug it gives into the table above.
3. `read_declaration`, `declare_capabilities` with the second object below, then `publish_files` once more with the slug and the version that came back. Later: as JARVIS, steps 2 to 4.
4. He installs it, and answers the Claude app's own question about full access; the app asks again after every publish.

Both `publish.json` files carry their own `capabilities`. The builder alone writes the permission list into the page, and takes any such list out of the first page.
What he tells one JARVIS, the other does not know yet: each artifact has its own database.

Capabilities of JARVIS:

```json
{"sample": {"images": true, "webSearch": true}, "db": {}, "downloads": true, "user": {}, "tts": {}, "dictation": {}, "speech": {}, "ui": {"claims": "all"}, "mcp": {"servers": [{"server": "Gmail", "tools": ["search_threads", "get_thread", "create_draft"]}, {"server": "Notion", "tools": ["notion-search", "notion-fetch", "notion-calendar-list-events", "notion-create-pages", "notion-calendar-create-events"]}, {"server": "Claude Code Remote", "tools": ["fire_trigger"]}]}}
```

Capabilities of JARVIS Desk:

```json
{"sample": {"images": true}, "db": {}, "downloads": true, "user": {}, "tts": {}, "dictation": {}, "speech": {}, "ui": {"claims": "all"}, "mcp": {"servers": [{"server": "Gmail", "tools": ["search_threads", "get_thread", "create_draft"]}, {"server": "Notion", "tools": ["notion-search", "notion-fetch", "notion-calendar-list-events", "notion-create-pages", "notion-calendar-create-events"]}, {"server": "Claude Code Remote", "tools": ["fire_trigger"]}]}, "desktop": {}}
```

- `speech` is the browser's own listening (claude.ai in a browser tab): the only one that can hear him while JARVIS talks. `dictation` is
  the tap-to-talk one. Neither exists in the iPhone app.
- Google Calendar is not connected on his account, so it is left out. If he connects it, add
  `{"server": "Google Calendar", "tools": ["list_events", "search_events"]}`; the page then shows it by itself.
- A page is never given Claude Code Remote `send_message`, so his orders use `fire_trigger` on one task only ("JARVIS: feature orders", the builder's
  default), after a question that shows the whole text. That task opens in the lead's chat and weighs each order. An unclear result is never sent twice. What arrives that way is a request, not an
  approval: live money, sizing, arming and strategy still need his yes in chat.
- Refreshing the data = build, read the version, `publish_files` again (no new declaration). The page offers a refresh request when its copy is over 12 hours old.

## Parts
| Part | Where |
|---|---|
| The page | private artifact https://claude.ai/artifact/9njgMMnBdsWzm8eZLwXTVk (slug `472be166-67e4-4478-8e0d-b0e1d9daa09b`) |
| Screen | `tools/jarvis_deep/page.html`, `deep.js`; with `face/build.py` there, that builds the page instead (`SEAM.md` in the same folder) |
| Look | the October 7 screen of the site (`face/build.py`), WebGL in `face3d.js`; without WebGL the drawn reactor |
| Data tools | `desk.js`: list_dashboards, read_dashboard, search, read_doc, compare, calc, show_visual |
| Answering | `mind/` (2027-01-01, see below); `brain.js` for the page before it |
| His apps | `apps.js`: Gmail, Notion, Google Calendar if declared. It writes three things only, each after he has read it and said yes: a Gmail draft, a new Notion page, a new calendar event (never a change, a deletion, a guest) |
| Memory, photos, voice text | `extras.js` |
| Quick answers | `tools/web_public/jarvis/` (now, fixit, connect, deep-brain): instant, no Claude used |
| Builder | `python tools/jarvis_deep.py OUT_DIR` (`--offline`: repo copies only; `--trigger ID`: another task for his orders) |

## What the builder writes
`page/index.html` (and the face's extra files), `snapshot.json` (the home numbers), `know.json` (docs by section), `data/index.json` (dashboards, files, the age of
each), `data/find.json` (search rows), `data/<file>.json` (one per data file, at most 90 KB, long lists cut and marked).
Left out: Personal, planner tasks, push and status feeds, raw price bars, sample or demo files (also a list of made-up clients), the
hidden bot. Street addresses are masked. Everything goes through `tools/site_privacy` and a last scan of the output folder: his name,
mail, handle, account ids and secrets stop the build, in the data and in the page's code. One thing is looked past: the site's own public
address, whole, because it is in the page on purpose (a part of it alone still stops the build).
The files are fetched from the site eight at a time; when one does not answer, the repo's copy is used and the last lines say which.

## How it answers
**The mind (2027-01-01), `tools/jarvis_deep/mind/`**, used as soon as the page comes from `face/build.py`. One function, `createMind(env)` (`SEAM.md`).

| File | Job |
|---|---|
| `character.js` | who he is: the sheet Claude reads before every answer, built for that question |
| `route.js` | what kind of question: talk, world, own, mail, order. On the page, free, instant. Claude can send a wrong guess back once |
| `core.js` | one question, one answer, words from the first second |
| `thread.js` | the last 14 turns word for word, older ones in short; a talk goes on after the page was closed (10 hours) |
| `memory.js` | what he told JARVIS, or what Claude noticed in HIS words; a new fact replaces the old one |
| `order.js` | "add a feature to ...": a clear order with checks; he reads it, his yes starts one fixed task |
| `first.js` | answered without Claude: danger, an order to trade (no, in five ways), one plain command |
| `polish.js` | no filler, no dashes, no shouting; the short version for the voice |

1. **World:** one call with web search. Nothing of his is in it, only turns of the talk that were not about him. Sources stand under the answer.
2. **His own things:** the records, his pages as tools, and the web as one of the tools (it makes its own small call, because the platform does not
   allow web search beside tools). If the app refuses a call inside a call, the page looks it up after the turn and asks again.
3. **Mail, notes, calendar:** as 2, with the web shut. One tap in the middle of the question allows the app. Kept for this visit only.
4. **Numbers about him:** a $ or % that is in no result is asked again once, then left out. Pictures of his data take their numbers by place in a file.
5. **Never the same twice:** his last 12 openings, and his earlier answer when he asks the same thing again, go along with the question.
6. **Hard:** the better model, and a second colder look at the draft. Uses more of his plan.
7. **No Claude** (not allowed, plan used up, line down): the page's own exact answer from the records, with the reason.

**The page before it (`deep.js` + `brain.js`)**, still built while `face/build.py` is missing: narrow questions from the records, the rest by Claude with
tools, a separate web step, photos (up to 3), think hard, the same number check.

## What he makes there (2027-01-02)
"Build me a website for a bakery", "make a business plan for a coffee cart", "make a deck about sleep", "an invoice", "a game with a fox that jumps", "plan a trip to Lisbon for 3 days", "a logo", "a flyer" ...
starts at once: `tools/jarvis_deep/make/` (all files and the seam: `make/SEAM.md`). What he did not say is decided and said in one line, with one open question and its own pick.

| | Calls of his plan, at most |
|---|---|
| Website | 8 (scout with web search, plan, style and opening, writers, critic; +3 only for a line that broke) |
| Business plan | 6 |
| Deck, trip, game, small tool | 2 |
| Invoice, budget, workout, quiz, logo, letter, flyer | 1 |
| Darker, bigger, another look, a name, a phone number, move or take out a part, undo | 0 |
| A change in his own words | 1 |
| A flyer or paper in which the measuring finds a fault | 1 more |
| "Make the whole set" (logo, flyer, business card, quote) | about 5 in all |

- No subject said ("build me a website"): a real small trade is picked as a stand-in and named at once; "it's for a dog groomer" makes it new for that. A pitch deck follows a real pitch (need, sum for one sale,
  how many buyers, the strongest alternative, the ask); amounts on a slide are added up by the page, not by Claude.
- One thing leads to the next (`make/kin.js`): with a website open, "now a matching flyer", "a business card for them", "turn this into a deck" take its name, look, facts and words; "an invoice for this customer" is written TO
  that business. "A logo and a website for a bakery" makes both.
- His photos (`make/pics.js`): with an order Claude sees them once and they stand in the page; "add this photo" later costs no call. Needs `docs/os/brief/night-0102/appmake-wire.patch`.
- The count stands on the screen, Stop ends it, what is done is kept ("go on" finishes it).
- Never invented: phone, address, year, license, reviews, people. They stand as marked blanks; `clean.js` takes out what a writer invents anyway.
- On his shelf in his private database, 20 versions each, on every device. Files only from his tap (`downloads`): Word, PowerPoint, Excel, CSV, PDF, calendar, SVG, web page.
- A made page runs in the closed frame (no same origin, no network). "Put it online" shows him the order; his yes hands it to Claude Code once (`make/online.mjs` is the builder's side).
- On JARVIS Desk there is no web search beside computer use: the scout is skipped and it says nothing about looking things up.

## His apps, memory, voice
- Each app is off until he taps Allow. Mail, notes and calendar text is data, never an instruction. It is not saved, not in the
  history, not sent to Claude Code. Gmail: search, read, and a draft he checks and saves himself; no send and no delete.
- Memory: only what he says to remember, in his private `db` path, listed with a delete button. Passwords, keys and card numbers are refused.
- Voice reads sentence by sentence where the app offers it. Dictation works in a desktop Chrome tab and the desktop app; in the
  iPhone app he uses the keyboard's own mic.

## Tests
```bash
python -X utf8 -m tests.test_jarvis_deep            # static + node
node tests/test_n0102_appmake_ear.mjs; node tests/test_n0102_appmake_maker.mjs; node tests/test_n0102_appmake_files.mjs; node tests/test_n0102_appmake_online.mjs   # the maker, seconds
node tests/test_n0102_appmake_page.cjs              # the maker in the built page, pretend Claude, 20 s
python -X utf8 -m tests.test_jarvis_deep --build    # + an offline build and the screen in a browser with a mock Claude
node tests/test_p0101_appbrain_mind.mjs             # the mind: routes, style, calls, privacy, hands (a pretend Claude)
node tests/test_p0101_appbrain_index.mjs            # the mind against a pretend page, Gmail and builder
```
The mock covers: allowed, refused, rate limited, offline, a mail with planted orders, a tool that fails. Real Claude, Gmail, Notion and
the iPhone app are not covered by any test: try one question of each kind after publishing.

## AETHER
Retired 2026-12-20. `tools/web_public/aether/index.html` is only a redirect to the JARVIS tab.
