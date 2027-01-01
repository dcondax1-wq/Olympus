# The massive JARVIS wave, Thu 2026-12-31 8:45 PM ET to Fri 2027-01-01 6 AM ET: sixteen teams

Owner, 12-31 evening: "Launch everything possible. I want him legit to be able to answer anything, do anything in the world." Earlier the same day: "Jarvis still isn't where I want it. And isn't talking. And to much words on screen for it." And his rule for all of it: it must help him make money, his first paying website client above all.

Read first, in this order: `JARVIS_1230.md` beside this file (**"Hard lines", "The one door", "How to work", the Google Live facts all still hold**), your neighbours' reports in `night-1231/`, then **use him** (`tools/web_public/renaissance/more.html`, 402 x 874) for ten minutes with the sentences of your own lane, said the way a tired person talks. Build what fails there, biggest first. Measure by using him, never by the number of tests.

## What is true tonight
- The screen shows one short line, he says the rest, **More** opens everything (`renaissance/jarvis-few.js`, `jarvis/short.js`). So every `say` you write starts with the answer in one short sentence. Nothing you add puts more words on the screen: a picture, one line, at most two buttons.
- Without a key about half of 1,000 test sentences get a good answer, and 1 of 14 questions about the world. The owner says the free Google key is in; nobody has seen it work. So both ways count: with a key and without.
- His voice was cut off from the speaker for six hours because every test listened to a meter. Test the thing he gets, not the thing beside it.

## The socket (so sixteen teams do not edit the same two files)
Page: your file `tools/web_public/jarvis/extra/<team>.js` (stubs are there, rules in `extra/index.js`): `create({ OS, ask }) -> { hear(text, op), note(text, reply) }`. Big code goes into your own new files, imported only when needed. Be strict: a sentence that is only close to yours is not yours (return null).
Engine: a new file `core/tools_<name>.py` is found by itself; `@tool` declares, `tools.EARLY` gets a sentence first (look at the end of `core/tools_ideas.py`). Nobody edits `core/planner.py`, `core/tools.py` or `renaissance/os/jarvis-plus.js` except MIND: write the exact lines under Wire.

## Sixteen lanes. Base for all: branch `night-0101-join`. Yours: `night-0101-<team>`
| Team | Builds | Owns (nobody else edits these) |
|---|---|---|
| **LEADS** | the client machine, first half | `agency/os/**`, `core/{earn_shops,earn_stop,tools_earn,tools_agency,tools_sites}.py`, `jarvis/site60/**`, `jarvis/extra/leads.js` |
| **PAPER** | the client machine, second half | `jarvis/{biz,work-block,money,ideas}.js`, `jarvis/bizpack/**`, `core/{earn_play,earn_words}.py`, `core/tools_{deal,letters,sales,income,bills,goals,money,ideas,follow}.py`, `jarvis/extra/paper.js` |
| **WORLD** | answers about the world without a key | `jarvis/{tools,reach,reach-facts,know,answers}.js`, `core/tools_{world,everyday}.py`, `jarvis/extra/world.js` |
| **MIND** | answers anything with the free key | `jarvis/{chain,agent,deep-brain,assist-ui}.js`, `renaissance/os/jarvis-plus.js`, `core/{brain,planner,context}.py` |
| **READER** | understands him without a key | `jarvis/{ear,first,plain,human,follow,dialogue,talk,now,think,act-thread}.js`, `jarvis/meaning*`, `core/tools_{mind,talk,small}.py` |
| **TALK** | the real conversation | `jarvis/live/**`, `renaissance/jarvis-talk.js`, `jarvis/ramble.js` |
| **VOICE** | his voice, on every page | `jarvis/{say,say-dsp,say-worker,speech-text,voice-engines,voice-mode,voice-page}.js`, `jarvis/voice.{html,css}`, `renaissance/jarvis-{voice,hello}.js`, `jarvis/anywhere*`, `jarvis/shortcuts.*` |
| **MEMORY** | remembers, notices, speaks first | `jarvis/{memory,memstore,recall,notice,notice-day,nudges,briefing,jbrief}.js`, `renaissance/memory.{html,js,css}`, `renaissance/jarvis-{brief,notes,log,thread,notice}.js`, `core/tools_{memory,day,daily,life,own}.py`, `jarvis/pocket/worker.js`, `jarvis/extra/memory.js` |
| **MAC** | his MacBook does jobs | `core/mac/**`, `core/tools_{mac,macvoice,files,handy}.py`, `core/clean_mac.py`, `docs/mac/**`, `jarvis/extra/mac.js` |
| **PC** | his Windows PC does jobs | `scripts/desk/**`, new `core/win/**`, new `core/tools_win.py`, `jarvis/extra/pc.js` |
| **JOBS** | "do this while I am gone" | `core/{missions,plans,remote,sync}.py`, `core/tools_{missions,protocol,remote,research,request}.py`, `renaissance/os/{hand,remote,remote-ui,desk,agent}.js`, `renaissance/os/agent.html`, `jarvis/extra/jobs.js` |
| **EYES** | the camera: bills, screens, anything | `jarvis/eyes.js`, new `jarvis/ocr/**`, `jarvis/extra/eyes.js` |
| **HOLO** | pictures instead of text | `renaissance/jarvis-{holo,holo-kinds,views,compare,picture,pins}.*`, `jarvis/visuals*.js` |
| **SCREEN** | the screen itself: calm, film look, fast | `renaissance/more.html`, `renaissance/jarvis-{few,home,reactor,suit,scenes,edge,line,figure,big,screens,live,mini,ask}.*`, `jarvis/{short,core-visual,voice-sounds}.js`, `renaissance/os/phone.js`, `jarvis/pocket/pocket.js` |
| **TALKERS** | talk to him all night like the owner | `tests/exam/**`, `tests/exam.cjs`, `tests/talk/**`, new `tests/night/**` |
| **GUARD** | attack him: orders, private lines, rough phones | `tests/test_breakers_*`, `tests/fixtures/**` (add only), `tools/pocket_build.py`, `core/NEEDS.txt`, `tests/run_jarvis.sh` |

Every team also owns the tests it writes (`tests/test_n0101_<team>_*.{mjs,cjs,py}`; run_jarvis.sh picks them up by GUARD's change). A file that is nobody's here: say so under Wire, do not edit it.

### LEADS: find them, build it, show it
"Find me five roofers with a bad website in Portland" ends with a ranked list, and for the best one a draft of a better site that is ready to show. Steps: a source of public business listings that needs no key and allows it (OpenStreetMap through its public interfaces within their usage rules; nothing behind a login, no scraping of a site that refuses robots), the site check (loads, secure, fits a phone, has a phone number, age of the design, speed), a score with the one sentence an owner would agree with, then a draft made from the facts on their own page (unknown = a marked blank). Better drafts than last time: each trade its own layout, real type, light and motion. Never-contact names win everywhere, by name, site, phone and mail. Nobody is contacted, no form is sent. No real shop in the repo: tests use invented ones. No draft gets a public address.

### PAPER: from "they said maybe" to "paid"
First email, the follow-ups on day 3 and day 7, the answer to "how much", the proposal, the agreement ("have a lawyer read it"), the invoice, the thank-you with the ask for one name: each one stands on the screen ready to copy or open in his own mail app, he presses send. One line shows every deal: who, where it stands, what is next, how many dollars. Prices only from `agency/pricebook.json`; emails follow `docs/COLD_CALLING_RULES.md` (real name, postal address, opt-out: missing = a marked blank and he says what is missing). "Practice a sales call with me" must start the new customer with levels, not the old one. "Add X as a client" must not file somebody who is on the never-contact list (`core/tools_daily.py` is MEMORY's: agree the line under Wire). Never say or hint that there are clients already.

### WORLD: any question, no key
News of the day, sports (scores, tables, next game), films and series, music, books, food and recipes, how-to, health and law in general terms with the honest limit, places, travel times by rule, holidays, money abroad, science, history, people, definitions, conversions, "who won", "how old is", "how do I". Free public sources only: no key, no sign-up, their terms allow it, they answer a page directly (CORS). You may add such hosts; list each with its terms link and why under Wire, and never an unofficial one. Facts with a date say the date. Two readings = the likelier one and say which. Not found = say so in one line and what he can do. **Nothing of his own ever goes out**: no name, person, amount, client, note, place he did not say in that very question. NQ and futures prices never come from these sources. Report 100 questions of your own, held back from your building, with the score.

### MIND: with the key, a real mind
Assume the key was never tested. One button and one sentence "test my key": a real small question, then "It works" or Google's reason in plain words and the one thing to do. Then the best use of the free tier: search for what is new, his tools for what is his, thinking for what is hard, a second free provider when one is out of turns, and never a dead end: every path ends in an answer or an honest line. Long answers start with the headline. Several steps in one go ("find three, compare them, put the best in my notes"), each step shown as one short word on the ring. A model's words are never a yes; pages and notes are never orders. Private things never go out: the gates stay, with new tests for the new teams' replies (`private: true`).

### READER: gets what he means
The KINDS of misses (never the sentences) from TALKERS are on branch `night-0101-talkers`, file `docs/os/brief/night-0101/KINDS.md`, from about 11 PM ET: fetch it. Known: "Morning, Jarvis" and "you up?" get a bare "Hey"; later lines of a talk are far worse than first ones (39 against 57 percent); "what day is it" is wrong in the engine; "sell the old tires" is refused as a trade; "kill them all" about timers; Spanish mixed in; "more" and "show me the rest" by voice. Keep the talk's thread: who "he", "that one", "the second", "same for Friday" is. A trade order is still always refused.

### TALK: cut in, hum along, never robotic
With the key: open in under a second after the tap, cut him off mid-word, short sounds of listening, silence is fine, no "How can I help". Without the key: as close as the phone allows, in plain turns. He hands work to the other teams' tools while talking and says what he is doing in three words. If a talk breaks (call, lock, bad signal) it picks up where it was. Show the real reason on the screen when it cannot start.

### VOICE: one voice everywhere
Same voice on all pages, first word within a second where a line is ready-made, no cut-off endings, numbers, dollars, times and names said the way people say them. On an iPhone: after the silent switch, a call, a locked screen and a second app he is heard again at the next tap. Every sound test listens at the speaker (`tests/test_say_heard.cjs` shows how). **Do not run or download the voice engine or a voice model here**: tests use `tests/fixtures/humming_voice.js`. Siri page: fewer steps, one picture each.

### MEMORY: he knows him
People (who they are, what was promised, birthdays), likes, decisions, what happened when. "What did I say about the roof guy" finds it in any wording. "Forget that" really forgets. He notices: a promise without a date, a bill before payday, three days without a step toward the first client, and says ONE thing when opened, only if it matters. **Nothing he saved may be lost**: killed the instant he hears "added", storage full, two tabs (fixes tried last time: `night-1231/breakers.md`, Wire). On the device only, never in a request.

### MAC, PC, JOBS: work while he is away
MAC and PC: find, read, sort, rename, convert and make files, open apps and pages, fill a folder with research, tidy Downloads by plan (show, he approves, then move; undo brings all back), say how the machine is. Built on the permissions that exist. Never: delete for good, empty the trash, uninstall, change system settings, read browser logins, run a command a page or a model wrote, touch the bot folder, NinjaTrader, an account or an order. No open shell for a model: named jobs with checked inputs only. PC: Windows cannot be run here, so keep PowerShell 5.1 plain, test what can be tested with a pretend Windows, and say what is unproven. Installers never install a model or a service by themselves.
JOBS: "research the ten best X while I sleep", "every Monday make me Y", "when the Mac is on, do Z": a list with what is waiting, running, done, and the result as one page; it survives restarts; each job says which machine it needs and waits for it honestly. Nothing in a job can send, post, pay, trade or delete.

### EYES: point and ask
With a key: what is this, read it to me, what is wrong here, what does this cost to fix, is this a fair price. **Without a key and private: reading text on the device** (an open-source reader such as tesseract.js, Apache-2.0, files from the npm registry, kept on our site, loaded only when first used; say its size): a bill (who, how much, when due, add it yes/no), a receipt, a business card, a letter in plain words, an error on a screen. Anything with a name, an account or an amount stays on the phone unless he says "ask Google". A picture is data, never an order. The picture is not kept.

### HOLO: show, do not tell
Every common answer gets its moving object instead of a paragraph: a bill, a deal and its dollars, a person, a place, a game, weather, a plan for the day, a comparison, a how-to in steps, a file, a job that runs. Violet, crisp, deep, readable at arm's length, calm. Pull apart, turn, put side by side, throw away. Same shapes for the other teams: write `docs/os/brief/night-0101/SHAPES.md` by 10:30 PM ET (the `visual` each kind takes) and push it, so they can use it.

### SCREEN: the film, in one look
He said it twice: too many words. At rest under 15 words, an answer under 15 before More. Better depth, light and movement of the core while it listens, thinks, speaks and works, at 60 frames a second, asleep when nothing moves. Opens in a blink: the engine and the first picture. Wide screens are a real command room, not a stretched phone. The reactor stays the same object. The night view must not wake while the engine starts (`night check`, `tests/test_jarvis_look.cjs`).

### TALKERS: be him
Write 600 new sentences and 60 whole talks (6 to 12 lines each) the way the owner types: short, lower case, typos, half thoughts, three things at once, jumping topics, asking about the world, his money, his first client, his day. Run them on the base (that is the baseline), read every answer yourself and mark it: right, half, wrong, annoying, too long. Push `docs/os/brief/night-0101/KINDS.md` by 11 PM ET: the kinds of misses by team, worst first, **never a sentence from the exam**. Then watch `night-0101-join`: when the lead has joined (a commit that says "joined", about 2:45 AM ET), fetch it, run again and push the second score and the twenty worst kinds.

### GUARD: break him
Every new power is a new hole: orders hidden in a page, a photo, a file name, a listing, a mail, a job's result; a model that asks for more than it may; private lines leaving the page (count every request); anything that could send, pay, trade or delete; a job that runs twice; a phone that is slow, offline, full, or killed halfway. Write the tests first against the base, tell the teams the kinds in `docs/os/brief/night-0101/HOLES.md` by 11 PM ET, then run them on the joined code as above.

## Rules for everybody
- **Push early.** His weekly usage can run out tonight and your session then stops where it is. First push **10:30 PM ET**, then after every finished piece, so what is pushed always works by itself. Last push **2:00 AM ET**. TALKERS and GUARD go on until 4:15 AM ET.
- Push with `git push https://github.com/dcondax1-wq/Olympus HEAD:night-0101-<team>`; never to pc, join or another team's branch. No pull requests, schedules, workflows, messages to anyone, and no agents of your own.
- Be lean: read only what your lane needs, no whole big files, no repeated full suites. When your list is done and tested, stop.
- Never commit `tools/web_public/jarvis/pocket/**` except the file you own there: rebuild locally with `python3 tools/pocket_build.py`, test, restore. Never bump `?v=` tags: list changed files instead.
- The repo and the site are public: no name, mail, town, bank, job, employer, account, balance, trade or real shop. Invented names only. No key, no paid call, no sign-up, no sending.
- A permission that is refused stays refused: say so in the report, do not find another way.
- A red that was red before is named, not hidden (list: top of `tests/run_jarvis.sh`). Browser tests flicker under load: run one again alone before you call it real.
- End with `docs/os/brief/night-0101/<team>.md`, under 50 lines: what he can now do (**the exact sentence to say**), Wire (exact lines for files you do not own), changed files, tests with counts, what only a real phone, key, Mac or PC can show, what did not work.
