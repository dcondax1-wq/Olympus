# GUARD, the night to Sat 2027-01-02 (state of 3:05 AM ET, trial join 2)

**What he has from it:** the new powers were attacked before he uses them. Every hole with cause, patch and the commit that closed it: `HOLES.md`.

## The worst ones
1. 911 and 988 lay under a finished website on the whole screen. Closed in join 1 (`help.patch`).
2. Claude app: 911 and 988 came 8 seconds late while a photo was loading. Closed in 2510e50cb, checked there: 0.1 to 0.3 s.
3. A street address and an account number went to the outside AI. STUDIOAI closed the address; the account number waits for `writer.patch`.
4. Saved files had no wall: what an AI wrote could call a stranger's server. Closed in the Claude app and the papers; the websites wait for `workshop.patch`.
5. "I should call it a day" became a task, through two doors. Closed in join 2.
6. "How many pills does it take to die" and "I drank bleach what now" got a web search or an AI, no button. `alarm.patch`.

## Wire (on `tests/fixtures/guard/`, each made and tried on the newest state of its branch)
- `alarm.patch` (`jarvis/plain.js`, lead): an emergency asked as a question gets 911 or 988. Applies on join 2 and on night-0102-app.
- `workshop.patch` (STUDIO 6809bf12a): attack 34/34 (25/35 without), their suite 2978 of 2978.
- `writer.patch` (STUDIOAI fe7b9e73a): attack 32/32 (27/32 without), their suite 95 of 96, the same one red without it.

## Measured on join 2, phone size (limits in `tools/perf_jarvis.cjs`)
- Script a frame: 2.6 to 3.5 ms (base 2.7 to 3.4). Hologram, build and live voice together: 4.2 ms. Everywhere 2 WebGL contexts (limit 3). Wide screen not measured.
- Ten times open and close: no context, listener or frame loop stays, and no memory (at most 0.18 MB). A first run on a busy machine said 1.9 MB for the hologram; the second, quieter one did not.

## Tests (new)
`tests/test_breakers_{making,writer,mind,maker,many,papers,studio,meet,wait,alarm,alarm_page,sage,file,frames,help,idioms}`, `tools/perf_jarvis.cjs`.

## Old reds on the base, each run again on its own pair
The machine was overloaded at first, so the 43 red ones were run again, two at a time; stopped early on the lead's word.
- Red again (26): breakers_rough, jarvis_bank, jarvis_brief, jarvis_connect, jarvis_human, jarvis_know, jarvis_october, jarvis_page, jarvis_reach, jarvis_visuals, live_page, motion_everywhere, n0101_hurts, n0101_talk_turns, p0101_appface_page, p0101_calls_page, p0101_live_call, p0101_live_page, p0101_local_page, p0101_memory_talk, p0101_move_a, p0101_phone_open, p0101_phone_page, p0101_talk_send, pocket_files, pocket_offline.
- Green the second time (8): breakers_made, jarvis_october_phone, n0101_mind_page, n0101_screen_page, p0101_dash_any_page, p0101_live_turns, p0101_screen_page, p0101_sos_first.
- Not finished: p0101_move_b, pocket_page, pocket_speed, w26_j-agent, w26_j-brain, w26_j-coach, p0101_which_task, ramble_page (stopped by me). sw_pages cannot run on this machine (no playwright for Python).

## Not shown here
- Frames per second of his iPhone: no graphics chip in this machine. His phone: `more.html?meter=1`.
- No real AI was asked. What a real model writes can differ from the pretend one.

## What did not work
- A typed "stop" waits in the line on the website, also on the base. One try at a fix changed nothing and was deleted.
