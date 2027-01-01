# GUARD, night 2027-01-01

**In one line:** seven holes that only show when all teams are joined are closed, each with a test; after the fixes all my tests are green.

## What he notices (say it)
- "i cant breathe": the 911 button, also in the middle of a shop hunt or a practice call.
- "practice a sales call with me", then "they said yes": stays practice, no real client is touched.
- "what did i say about nora": about Nora, or nothing.
- "yes": only for the question he just heard.

## Wire
Nothing. Version tags and the phone pack: see HOLES2.md, last part.

## Changed
`core/{earn_play,tools,tools_win,web}.py`, `jarvis/knows.js`, `jarvis/extra/{eyes,leads}.js`, `jarvis/leads/index.js`, `jarvis/ocr/talk.js`, `jarvis/live/ask.js`; tests `test_breakers_{hands,data,pc}.py`, `test_breakers_extra.mjs`, `test_breakers_page.cjs`, `tests/run_jarvis.sh`; `tools/pocket_build.py` (part one).

## Tests
| Test | Result |
|---|---|
| `test_breakers_hands` / `_data` / `_pc` | 4/4, 8/8, 9/9 |
| `test_breakers_extra.mjs` | 49/49 |
| `test_breakers_page.cjs` draw flag photo / teams / joined | 13/13, 92/92, 10/10 |
| `test_breakers_tricks` / `_rough` | 28/28, 12/12 |
| of the teams: earn, practice, ideas, planner, pc, mac, jobs, paper, eyes, leads, knows, talk, live ask, parse | green |

## Only a real device can show
A real iPhone, a real key, the real Mac and the real Windows PC. Windows and the Mac were pretend ones here.

## What did not work
- **My slip:** the first two runs of `test_breakers_pc` started the real `claude` command of this container, about 44 tries, with two public questions (Eiffel Tower, Mona Lisa). Nothing of his was in them. I did not check whether they were answered; if so, they used his plan. The test now blocks every AI.
- `_rough` had one red under load (4.4 s on a slow phone); alone it is 12/12, slowest 2.3 s.
