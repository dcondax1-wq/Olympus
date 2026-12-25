# JARVIS: the book and the meaning finder (Fri 12-25, 18:30 ET)

**Why.** Exam 4 (blind, `docs/JARVIS_PROOF.md`): 53 of 150 by hand without a key. A day of fixing single questions bought +5. Rules on wording do not
carry over to new wording. 45 answers were beside the question, 30 said "not in your files" about something the files hold, 11 gave a wrong number.
The owner wants JARVIS "as smart as possible". So: stop adding question rules. Two new parts, one contract.

**Tested idea (scratch, node):** a 23 MB sentence model (Xenova/all-MiniLM-L6-v2, q8, transformers.js 3.5.0) puts new wordings next to the right topic in
0.6 ms a question. It is weak at who / which day / pass against lose. So: meaning finds the topic, hard slots (account, day, polarity) decide the line.

## The contract
`tools/web_public/jarvis/book.js` -> `createBook(C)` (C = reach.js's own readers, as know.js gets them) -> `{ lines(now) -> Promise<Line[]> }`

Line = `{ id, topic, say, acct?, day?, week?, month?, pol?, area, page, private? }`
- `topic`: a short plain question-like description WITHOUT numbers ("how much more Rapid #2 needs to pass its eval"); stable from day to day, so its
  vector can be built once and shipped. 1 to 4 other wordings allowed in `also: []`.
- `say`: the full answer as a sentence that NAMES what it is ("Rapid #2 needs $1,614 more to pass its eval, as of the last report Wed Dec 23.").
  Read alone, it can never mislead: the subject, the period and the as-of day are inside the sentence.
- `pol`: 'pass' | 'lose' | 'up' | 'down' | 'min' | 'max' where the opposite line exists. `private: true` for anything saved on the phone.
- `page`: a valid page id (reach.js PAGES). A wrong id makes a line vanish: test it.

`tools/web_public/jarvis/meaning.js` -> `createMeaning({ book, ... })` -> `{ ready, find(question, {n}) -> [{ line, score, sure }], pack(question, maxTokens) -> string }`

## Lane A: the book (branch `night-1225-jarvis-book`)
Every number the dashboards show, as lines, built by loops over the data files, not typed: accounts x (balance, up / down since start, to pass, room, floor,
what drop kills it, contracts, daily loss and what it does, days left, last day, needs a trade before X, odds pass / lose / payout in both markets, rules, price),
sums and comparisons across accounts (all evals together, least room, closest, order by deadline), payouts (first, min, max, after the split, after the tax pot,
what stays behind, how often, best-day rule, how many before live), every day and week and month on file x (all, each account, each bot, trades, won, lost,
long / short, first and last entry), setups and rejects, all ten hubs (value, usual, high / low, how many days in a row, gaps by size, trend days, 5-day against ES),
earnings and releases (who else that day, first five minutes), planner, agency (every offer x price, deposit, monthly, days, what is in it, first-year
value, who owns what, objections), plan and decisions (what happens without an answer), research verdicts (`docs/TESTED_AND_REJECTED.md` / the mnemosyne index the
site already ships: "Power of three failed 3 checks"), the PC (since when off, by choice, next click), how the odds are made (how many runs).
Goal: 700+ lines, each number read from a file at run time. `tests/test_jarvis_book.mjs`: every `say` holds its subject; every number in it is found in, or
computed from, a site file; no line without a page; nothing private in a non-private line; the count per area. Read the data files, NOT the exam banks:
the banks are how we measure, and a book written from their questions proves nothing.

## Lane B: the meaning finder (branch `night-1225-jarvis-meaning`)
- The model runs on the phone in a worker: files from the site itself if the size is fine for GitHub Pages (say how big), else from the public CDN; downloaded once
  after the first question or on Wi-Fi, kept in the browser's cache, never blocks an answer; no question ever leaves the phone. iPhone 16 Pro, Safari 18+, in an
  installed web app. Pick the model by test (MiniLM, bge-small, gte-small; a small cross-encoder for the last 20 if it earns its size). Fallback: know.js's own word index over `topic`.
- Slots first: account, day / week / month, polarity, yes-no / how-much / when / who must agree, else the line is out (know.js `slotsOf`, `canon`, `kindOf`).
- Without a key: `sure` = say the line. Not sure = "Closest I have:" plus the line (it names itself, so it cannot mislead), max 2 lines. Nothing near = say so plainly.
  Yes-no and "which is closer / more likely" questions: answer yes / no first when the line decides it. An order to a bot or a trade = the plain no (z_order in reach-facts.js).
- With a key: `pack()` gives the AI the 20 to 30 nearest lines (about 1,500 tokens; Groq free allows 8,000 tokens a minute) in place of the few facts it gets now.
  Every number in its reply must be in the pack or be exact maths on it, with or without a $ sign (exam 4: a made-up "VIX 33.3" got through).
- The "looks private" hold is too wide: it held six ordinary questions ("what is a zip code"). Hold statements about himself and questions that name his own saved words; let ordinary questions go. The privacy rules in the chain's tests stay: 0 private statements out.
- Wire it in `chain.js` after the exact rules and in place of the "beside the question" answers: a rule answer whose subject does not match the question loses to a sure line.
- Until lane A lands, work on a small book of your own; then merge `night-1225-jarvis-book`.
- Measure: hold out wordings you write yourself; banks 1 to 4 may not get worse. With-key proof: no real key exists here, so use a small Claude model through your Agent tool as the stand-in AI (exact system prompt + pack + question, 126 questions
  in batches) and grade by hand; call it a stand-in in the report.

## Rules for both
Read `CLAUDE.md` first. Base = `night-1225-jarvis-land` (this file is on it); push only to your own branch; no force. Never touch engine/, live_model*.json, sw.js, apps.js,
olympus.js, tools/build_web_dashboard.py: write "WIRE:" notes in your report instead. The repo and the site are PUBLIC: no names, emails, account ids, no keys, never the hidden bot's
name ("the paper scalper"). JARVIS never tells the owner to arm, trade, type the live phrase or change a size. No paid service. Plain words, no em dashes, no gold.
Tests green: the node suites (chain, follow, agent, act, reach, know, connect, 30, brain3, skills, senses, visuals, biz, fixit) and `python -X utf8 -m tests.test_jarvis_full`.
Commit and push every hour. When done (or by 23:30 ET at the latest) send the lead one message: branch + commit, what counts, what does not work.
