# JOBS: "do this while I am gone" (night 0101)

## What he can say now
| Say | What happens |
|---|---|
| "research the ten best standing desks while I sleep" | Three questions, looked up one by one, one page with its sources |
| "what are the best headphones", then "do that while I am gone" | the sentence before becomes the job |
| "every Monday make me a list of what I have to do this week" (also "every month on the 5th compare ...") | a page each time; a time he missed runs once, not three times |
| "when the Mac is on, tidy my downloads" | goes sealed to the paired Mac, waits up to 7 days; only the plan is made, nothing moves |
| "what jobs are waiting" / "what did you get done while I was gone" / "show me the result" / "cancel that job" / "do it again" | the list, the news, the page, stopped, once more |

Page: `renaissance/os/jobs.html` (list) and `?j=<id>` (one job). It only reads the copy on the device; no address starts, stops or changes anything.

**Honest on the phone:** a closed page cannot work, so a research job starts at once and he hears "Keep me open about two minutes." The screen stays on meanwhile. Closed in the middle: it goes on at that piece when he opens JARVIS again. So "while I sleep" on the phone means "before you put it down". No key, no Mac, no line to the PC: each is said in the first sentence and stands in the list.

**Never in a job:** send, post, pay, trade, delete, install. Three locks: his sentence, the list of allowed tools (looking, plus 8 named plan-makers), and a guard before every tool call of a job's mission. An answer from the web is only text. A question with a name, a bill or a note of his in it goes to nobody. His paid Anthropic key is never used for a job.

## Wire (files that are not mine)
1. **MIND, `renaissance/os/jarvis-plus.js`, function `line`.** The reader rewrites "show my jobs" to "find remote jobs" and "what did you do while I was gone" to "brief me" before the teams hear it. Replace `const X = await ideas, h = X && g.wish !== 'taught' && g.wish !== 'fix' ? await X.hear(t).catch(() => null) : null;` with
   `const X = await ideas, M = await teams, own = g.wish !== 'taught' && g.wish !== 'fix', j = M && own && /\bjobs?\b|\bwhile i was\b/i.test(t) ? await M.hear(t, op).catch(() => null) : null; if (j) { M.note(t, j); return j; } const h = X && own ? await X.hear(t).catch(() => null) : null;`
   Tried on the real page: both sentences work, "find remote jobs" and "good morning" stay as they were. Then put back.
2. **READER, `jarvis/first.js`.** "cancel that" right after a job says "nothing to take back". `function note(q, r) {` becomes `let team = -9; function note(q, r) { if (r && r.team) team = turn;` and in the "take back" line `(!change || turn - change > 12) &&` becomes `turn - team > 2 && (!change || turn - change > 12) &&`. Tried, works, put back.
3. **Lead:** rebuild the pocket (`python3 tools/pocket_build.py`) or nothing of this is on the phone. New files for the page list and `sw.js`: `renaissance/os/jobs.html`, `renaissance/os/jobs-page.js`, `jarvis/extra/jobs-brain.js`. Changed: `jarvis/extra/jobs.js`, `renaissance/os/remote.js` (new export `hand`): their `?v=` need a bump.
4. **MAC, PC:** a tool of yours that only makes a plan may join with `from core import jobs; jobs.SAFE.add("name")`. Tools that only look are allowed already.
5. **LEADS:** "overnight find me 10 plumbers in Salem" is a job that calls `extra/leads.js` `hear("find me 10 plumbers in salem")`. On this branch that file is a stub, so the job says "The search for businesses did not answer" and tries again.

## Changed files
New: `core/jobs.py`, `core/tools_jobs.py`, `jarvis/extra/jobs-brain.js`, `renaissance/os/jobs.html`, `renaissance/os/jobs-page.js`, three tests. Changed: `jarvis/extra/jobs.js`, `renaissance/os/remote.js`. Pocket not committed.

## Tests
- `tests.test_n0101_jobs_core` 25/25, `test_n0101_jobs_page.mjs` 24/24, `test_n0101_jobs_screen.cjs` 20/20 (real page and engine, closed in the middle, 402, 320 light and 1440; needs the pocket rebuilt).
- 6,348 sentences from the exam, the talks and older tests: 5 are read as a job, all five rightly.
- Green after my change: 32 `test_core_*` suites, pocket files, private and page, extra 5/5, jarvis_jobs 64/64, jarvis_work 32, no gold, no Greek, theme switch.
- `tests/smoke.py` 11/11. Not run: `tests/exam.cjs`, the pocket offline and speed tests.

## Only real things can show
- His Google key: whether the free plan still allows the web search. If not, the page says "From what the AI knows, not checked on a web page." All AI answers in my tests were stand-ins.
- A paired Mac: the letter to it is tested on both ends, not over GitHub. An iPhone: whether the screen really stays on.

## What does not work
- The PC: there is no line from the phone to it unless the paired computer is the PC. The job is kept and he is told so.
- A phone cannot finish a job while JARVIS is closed. Nothing free changes that; a paired Mac that is on does.
- "What did you do while I was gone" and "show my jobs" need Wire 1.
