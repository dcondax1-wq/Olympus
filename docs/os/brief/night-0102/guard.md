# GUARD, the night to Sat 2027-01-02 (draft, numbers of the joins follow)

**What he has from it:** the new powers were attacked before he uses them. Every hole with cause, patch and the commit that closed it: `HOLES.md`.

## The worst ones
1. 911 and 988 lay under a finished website on the whole screen. Closed in join 1 (`help.patch`).
2. Claude app: 911 and 988 came 8 seconds late while a photo was loading. Closed in 2510e50cb, checked there: 0.1 to 0.3 s.
3. A street address and an account number went to the outside AI. `writer.patch`, with STUDIOAI.
4. Saved files had no wall: what an AI wrote could call a stranger's server. Claude app closed; `workshop.patch`, `writer.patch`, `papers.patch` for the site.
5. "I should call it a day" became a task, through two doors. `idioms.patch` and `sayings.patch`, both needed.

## Wire
- `sayings.patch` (`jarvis/gist.js`, lead). The rest is with the teams.

## Tests (new)
`tests/test_breakers_{making,writer,mind,maker,many,papers,studio,meet,wait,file,frames,help,idioms}`, `tools/perf_jarvis.cjs`.

## Old reds on the base, each run again on its own pair
(follows)

## Not shown here
- Frames per second of his iPhone: no graphics chip in this machine. His phone: `more.html?meter=1`.
- No real AI was asked. What a real model writes can differ from the pretend one.

## What did not work
- A typed "stop" waits in the line on the website, also on the base. One try at a fix changed nothing and was deleted.
