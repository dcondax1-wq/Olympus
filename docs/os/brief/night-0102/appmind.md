# APPMIND, night to Jan 2: the mind of the Claude app
## What he can now say
| He says | He gets | Calls of his plan |
|---|---|---|
| "should i quit my job and go freelance" | a plan, up to 3 look-ups, a draft, a colder reader who corrects it or lets it stand | 3 to 6 (a plain question stays 1) |
| "research electric bikes deeply" | 4 to 6 searches, 1 or 2 for what is missing, a report with numbered sources, kept on his shelf | 7 to 11 |
| "plan my week", then "make Tuesday lighter", "show me my week" | real days from list, records and calendar; no overlap with fixed events, no trading | 1, 1, 0 |
| "add milk to my list", "remind me tomorrow morning to email Ana", "tick off milk", "undo that", "put it on my list" | done at once | 0 |
| "put the dentist on my calendar friday at 3", "save this to Notion", "save it as a Gmail draft" | he reads the exact text, his yes writes it, one try | 0 or 1 |
| "am i free friday at 3", "what's on my calendar friday" | read by the page (Notion switched on) | 0 |
| "make me a flyer, put buy paper on my list and tell me who won the Lakers game" | each job done, one answer | 1 + the maker |
"It" is said outright: the thing on the screen, or the last answer. Nothing is ever changed or deleted in Notion or a calendar, and no guest is ever invited.
## Wire
1. **`tools/jarvis_deep.py` line 71 (APPMAKE or lead), and the same in both objects of `docs/JARVIS_DEEP.md`:** without it nothing can be written:
   `{"server": "Notion", "tools": ["notion-search", "notion-fetch", "notion-calendar-list-events", "notion-create-pages", "notion-calendar-create-events"]},`
2. **`tests/test_jarvis_deep.py` lines 123-124:** add `"notion-create-pages", "notion-calendar-create-events"` to the set; text: "no declared tool sends mail, changes or deletes; Notion only gains a new page or event, after his yes".
3. **APPFACE, `deep.js`, several jobs with a making among them** (the reply has `many` and no `job`; now its text only shows as a passing note): in `ask()` `if (made === me || (r && r.job))` -> `if ((made === me && !(r && r.many)) || (r && r.job))`; in `words` `|| made === me` can stay. Tried on the joined page with your pretend maker: all three answers stand in the pane while the site grows.
4. APPFACE, wishes: `visual.kind 'week'` = `{ data: { days: [{ date, focus, blocks: [{ from, to, what, why }], fixed: [{ time, end, title }] }] } }` (the text already says it all); `r.calls` as a small count; a source number glued to its word (now "35 ¹ ³" can break the line).
5. APPMAKE: the mind reads `job.text` or `job.said`, `job.done` -> thing or `{ text, say, thing }`, `job.reply`. It gets `measure: env.measure` (the closed frame of the face). `maker.open(id)` must give `sections[].html`: "save this page to Notion" and questions about it read from there.
## Files
`mind/{index,core,route,thread,polish,character}.js`, new `mind/{think,when,jobs,todo,week,write}.js`, `apps.js`. Tests: new `test_night0102_appmind_{maker,think,jobs,write}.mjs`, helpers `_appmind_{page,claude}.mjs`, `_appbrain_mount.mjs` (`load.dir`), one check of `test_p0101_appbrain_mind.mjs` moved to the new road.
## Tests
maker 23, think 64, jobs 132, write 66, old: mind 133, index 39, brain 52, breakers 67, `test_jarvis_deep.py` 44: all green. Wire 1 to 3 were applied in a joined copy: 44 of 44. Real page joined with APPFACE, pretend Claude, 402 x 874 and 1440 x 900: looked at, no overflow. 4,535 lines of the old exams run through the new ears: wrong hearings fixed. Five real prompts answered by a stand-in model: the plan passed every check, the colder reader found a wrong sum, the report ignored a planted order.
## Only his phone can show
- Answer quality and real speed with his Claude; whether Notion takes the page and the event. I never wrote to his real Notion.
- **His Notion has no calendar connected** (asked once, read only). Until he adds one (Notion, Settings, Mail and Calendar), an event comes as a button that opens Google Calendar filled in; he presses Save.
- How long an all-day event shows in Notion Calendar (sent as ending the next day).
## Not there
- This page cannot ring: a reminder stands on his list and says so. Repeats end by themselves (12 weeks, 30 days). The computer page has no web, so no research there.
- APPMAKE's maker was still a stub at my last push: tested against a pretend one.
- The skill `artifact-capabilities` is not in this session; I read the same type files through `describe_capabilities`.
## Decisions
A plan that used his calendar is kept for the visit only, not stored. A list line found by more than one match is never touched. "the list" while a made thing is open belongs to the thing, "my list" is his. Unclear end of a write = said, never repeated.
