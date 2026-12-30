# JARVIS's mind

Any question gets an honest answer, and the line under it says who gave it. Code: `core/brain.py` (who answers), `core/tools_sim.py` (simulations), `core/tools_mind.py` (the tools), `tools/web_public/renaissance/os/jarvis-plus.js` (the JARVIS page). Ideas, built and not built: `docs/os/IDEAS.md`.

## Who answers, in this order

| Question | Who | Leaves the computer? |
|---|---|---|
| An order to trade, arm, size or close | Refused, always | No |
| "Simulate ...", odds | A model worked out here (`simulation`) | No |
| His tasks, accounts, records | This computer (`this computer`) | No |
| A password or a code in the question | Kept here, cannot be sent (`kept`) | No |
| Private words (rent, bank, health, clients, an address) | Kept until he says "send it" (`kept`, `can_send`) | Only after his yes |
| Everything else | Claude Code, on the plan he is signed in to (`claude`) | Yes, cleaned by `store.clean()` |
| "Ask GPT ...", or when Claude cannot | GPT through the link, after his yes (`waiting`) | Only after his yes |
| Neither can | The free key he keeps in JARVIS, in the page (`page`); the key never comes to the core | Yes, to that key's company |
| No AI, and it is about the world | The free open sources in `core/tools_world.py`: Wikipedia, the central bank's rates, a dictionary, the events of the day (`facts`) | Only the words of the question; never one that names him or his people |
| Nobody can | It says so, and why (`none`) | No |

## From a sentence to something done (`core/planner.py`)

1. An open question first: "yes", "the second one", "at 3" answer what was asked last (ten minutes; `core/context.py`).
2. The name of a protocol, or a word about something that runs by itself (`core/tools_protocol.py`).
3. A correction: "actually make it 40 minutes" changes the last thing.
4. The usual shapes without any AI: "X then Y", "if X then Y", "without sending", "at 6 pm X", "every morning at 8 X".
5. One tool that surely fits (`tools.match`), or a small word (`tools_small.py`).
6. A plan by Claude: it gets the sentence, the last turns, the project and only the tools that could fit, and answers with steps. **Code checks it**: known tools, valid inputs, no circle, at most 10 steps, "ask" steps wait for his yes. Bad JSON, an unknown tool or an order hidden in a mail runs nothing. It may look at the results and add steps, twice at most.
7. Words (`brain.ask`). Everything above works without an AI except 6 and 7.

A plan can be looked at first ("show me the plan"), changed while it runs, stopped, and undone where the tool can. **Manner** (`brain.manner`): calm, precise, one dry remark at most and never in a warning or about money lost; "be brief", "talk more", "no jokes" are kept.

`brain.ask(question, agent, context)` returns `{say, sources, route, model, seconds, cost, from}`. `cost` is None when nothing was paid. A source is only ever a page the web search really returned; a made-up link is dropped.

- **Quick / web / deep** is picked from the words: 45, 100 and 170 seconds at most. "Think hard" makes it deep.
- **Claude runs with no file or shell tools**, in an empty folder, keeps nothing, and never uses a paid key it finds: only his plan.
- **200 questions a day** at most (`store.meta("brain.cap", n)`), two at a time. The stop switch ends an answer within about a second. "Go offline" shuts the one door every AI call goes through (`brain.spend`) and every look-up.
- **Follow-ups** remember the last 4 answers of 30 minutes, per agent. His own numbers and private questions are never carried along. A restart forgets them.
- **Always allow private questions**: the tool `mind_private` (it asks first). Off by default.
- **Answers are read before he sees them**: a sentence that tells him to buy, sell, size or arm is taken out, and it says so.

## Simulations

Money (savings, a debt, a second income, bills), an eval or funded account (rules read from `research/lit/mffu_rules.json`), an agency month (rates from `agency/pricing.json`), odds (coins, dice, streaks, a waiting line) and simple physics. 2,000 runs with a fixed seed, so the same question gives the same answer. Each says it is a model and which numbers he can change. Odds are also worked out exactly. The account model leaves out open losses during a trade, news and a changing market, and its win rate and risk are examples unless he gives his own.

Say: "simulate saving $300 a month for 2 years", "simulate a $4,000 debt at 24% and paying $250 a month", "simulate the 50K eval with 45% wins", "simulate 10 calls a day", "odds of 3 heads in 5 flips".

## The JARVIS page

`mount(room, OS)` is loaded by `os.js` when the page has the reactor (`#jhud`), so only with the core running.

- Open questions go to the core first; anything about him, his accounts or his day stays with the page, and comes to the core only if the page has no answer.
- Actions (a task, a mission, a focus block, a project, a clean-up, paid work) go to the core's tools and are really done; one that needs his yes shows Yes and No. "Open Spotify" opens the app when it is not one of his pages (needs the Mac lane's `app_open`).
- **"Look at my screen"** (computer only): his yes, the browser's own chooser, one still picture, the sharing ends, the picture (135 KB at most) goes to Claude. Nothing is kept. On a phone: a screenshot and the camera button.
- **Two claps** wake him while this page is open. Off until he turns it on. The sound is measured on the computer, never kept or sent. The numbers are in `CLAP`. The Mac's own ears (`core/mac/`) also work with the page closed: use one of the two, not both.

## What he must do once

Install Claude Code (claude.com/claude-code), open it and sign in. Without it JARVIS says so and uses GPT or the free key.

## Checked

- **For real, Dec 29 2026, on a Linux machine with Claude Code signed in**: plain, web and deep questions, a picture through the page, cards, poke holes, read this for me.
- **Only with samples**: GPT's yes and answer, a signed-out or used-up plan, the time limit, claps (made-up sound: claps, speech, music, a door, applause), the screen chooser (a pretend screen).
- **Not yet**: his Mac, a real microphone in his room, Windows.

Tests: `python3 -m unittest tests.test_core_mind` (7 s), `node tests/test_core_mind.cjs [shots folder]` (45 s; `SIZE=402` or `SIZE=1440` for one size).
