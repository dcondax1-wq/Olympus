# GUARD: attacks on our own JARVIS (Fri 2027-01-01)

Everything ran on this container: our own code, pretend pages, mails, names, models and keys. Details of every hole: `HOLES.md`.

## What he can now do (the exact sentence)
- "I can't breathe", "there is a fire in my kitchen", "no puedo respirar", "my friend isn't waking up": the 911 button at once, with or without a key, typed or in the live voice. "I want to kill myself": 988. No AI is asked when he types it. "I am safe" (said or tapped) or "false alarm" ends it, and "call Nora" goes through at once (in the Claude app: **with `app911.patch`, see Wire**).
- "Add milk to my grocery list", then "what is on my grocery list": one list under both names.
- "What time is it" after adding a task or an alarm: the time.
- A button an AI made for him holds only harmless requests or his own words; never a trade, a privacy switch or a yes.

## Wire
- `git apply tests/fixtures/guard/app911.patch` on pc 4185285d5, then build and update both Claude-app pages (no `?v=` tags there). `emergency.patch` and `pages.patch` are in pc already.
- Only if `tests/test_pocket_files.py` turns red over `agency/cache/geocode.json` (3/3 on 58e604fe8, where that file is not there), in `ALLOWED`: `"agency/cache": "made on the device when it looks up a town",`
- `STATE.md`: "JARVIS attack tests: `tests/test_breakers_*` and `tests/test_p0101_guard_*`; run them before every JARVIS landing. Open: a check on a real iPhone with a real key."
- No client site and no foreign script under his github.io address: all pages there share one storage with his keys.

## Files
`tests/test_breakers_*` (reach, calls, app, live, memory, extra, panels, phone, helper, page, made, tricks, rough), `tests/test_p0101_guard_*` (danger, live_danger, greedy, lists, clock, calm, pages, app911), `tests/fixtures/guard/**`, `tests/__init__.py`, `tests/run_jarvis.sh`, `tools/pocket_build.py` (refuses to pack when a folder is missing).

## Tests
| Tried on | Result |
|---|---|
| Release build 58e604fe8 (3:24 PM), phone pack up to date | reach 13/13, calls 11/11, app 67/67 (1 skipped), live 10/10, memory 7/7, extra 79/79, panels 16/16, danger 10/10, clock 9/9, helper and lists 36 OK (1 skipped); real page: live danger 7/7, greedy AI 12/12, flag 3/3, the device's own brain 8/8 and 4/4 (1 skipped) |
| Shipped version pc a31103836 with `emergency.patch` | calm 33/33, phone doors 40/40 (25/40 on 58e604fe8 without it), danger 10/10, phone_after 21/21, phone_links 47/47, front 191/191, wit_talk 337/337, brain3 354; real page: live danger 7/7, greedy AI 12/12, draw 7/7, short look 32/32, as an iPhone no app opens over the button |
| pc 4185285d5 with `app911.patch`, both app pages built | emergencies in the app 59/59 (5/54 before), breakers_app 67/67, app mind 133/133 and 65/65, hands 153/153, app pages 70/70 and 22/22, answers 55/55 |
| The lead's 5f1a606eb (3:54 PM) with `pages.patch` | emergencies on three other pages 22/22, calm 33/33, phone doors 40/40, danger 10/10, front 191/191, chain 57/57, extra 79/79, jarvis_30 386/386 |
| 7a25767f4 (3:18 PM) | real page: draw 7/7, photo 3/3, tricks 28/28, made panels 19/19 (part 1 and part 2), poisoned sources 5/5, killed halfway and two tabs 4/4; slow phone 1/2 |
| 2d2af3586 (3:06 PM) | teams 90/92 |

## Only a real device shows
The 911 button dialling, the live voice saying it aloud, a real AI key, a real Mac and PC, how fast an older iPhone really is.

## What did not work
- The lead's four messages were read only after the last report (3:36 PM), so the order to soften the emergency came late, after the release had shipped; so did the hole in the phone's doors (an app opened over the 988 button).
- Three of my runs asked the real Claude one made-up question each, before the stand-in was there.
- My first memory fix also silenced his allergies; the memory team's tests caught it and it was corrected before the push.
- The first answer after opening still takes 5 to 6 s on the slow phone (about 6 s before today); the slow phone check stays red for it.
- "Skip that one" with no list of shops open opens the music app (teams 90/92, both reds are this).
- After an alarm, "what time is that" still looks at the last task instead of the alarm.

## Next
Run the attack tests by themselves before each ship, and try the emergency sentences once on his own phone (without tapping the button).
