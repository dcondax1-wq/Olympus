# TALK: a real conversation (branch night-0101-talk)

## What he can do now
- **Tap the microphone once and talk.** No key: he asks "what time is it", hears the answer, and JARVIS listens again by himself until "that's all" or End. Buttons: Cut in, Send, Go on, End.
- **With the key:** 0.4 s from tap to open (pretend server on this machine; Google's own time comes on top). What he says while it opens is kept.
- **Cut him off:** silent 0.4 s after he starts to talk, before Google reacts. A cough or "mm-hm" and JARVIS goes on from the same word.
- **A long thought:** a quiet "mm-hm" at a breath, at most every 9 s (switch under Voice). Silence is left alone.
- **"Find ten shops with a bad website":** goes to the other teams' tools, three words on the screen ("Finding them now"), the talk goes on and the result comes by itself. Only his own words start it; anything else waits for his yes.
- **It cannot start:** the true reason in one sentence, at most two buttons, and the talk without the live voice takes over in the same moment (key wrong, free talks used up, Google down, slow, any unknown refusal in Google's words).
- **"Why aren't you talking?"** typed or said: he checks the voice, the microphone and the key right then and says what it is. "Let's talk" typed opens the talk.
- **A break:** no signal = he waits up to 2 minutes and goes on; a call or a closed page = "Go on with our talk", 12 minutes long, and he knows what was said.

## Wire (files I do not own)
1. `jarvis/extra/index.js`: `import * as talk from './talk.js';` and `TEAMS = { talk, memory, ... }` ("why aren't you talking" from every page).
2. Version tags, all together: `renaissance/more.html` jarvis-talk.js `?v=6` to 7; `renaissance/jarvis-talk.js` live/talk.js `?v=5` to 6; `jarvis/live/talk.js` its four imports live, ask, sound, who `?v=2` to 3. New file: `jarvis/live/turns.js?v=1`. Then rebuild the pocket (built and tested here, 15/15, restored).
3. `jarvis/voice-mode.js` (VOICE), `tap()`, "send it now": `vad.reset(); heardAll();` forgets how long he talked and drops his words. Swap: read `vad.talked()` first. I go around it in turns.js; other users of it still lose the words.
4. `renaissance/jarvis-voice.js` (VOICE): `service-not-allowed` is not "the microphone is blocked", it is dictation refused. My card shows the true reason over it; the old text is still in the file.
5. `renaissance/jarvis-ask.js` (nobody's): the chip "Keep talking, no taps" is no longer needed. It still shows during the first question.

## Changed files
`jarvis/live/` live, talk, sound, worklet, who, ask, turns (new); `jarvis/extra/talk.js` (new); `renaissance/jarvis-talk.js`; `tests/test_live_page.cjs` (the chip "Talk" now talks instead of opening the key form; reasons are read from the new card).

## Tests
- New: `test_n0101_talk_core.mjs` 105/105, `test_n0101_talk_turns.cjs` 86/86.
- Again: live_core 105, live_ask 53, live_sound 22, live_page 134, ramble 47 + 33, jarvis_page 47, few_words 31, say 28, say_heard 5, extra 5, n1230_page 14, catalog/voice 20, catalog/screen_rooms 32, pocket 15, gold + Greek + theme + guards green.
- Red before and still red, same lines on the base: `test_core_mind.cjs` 6 or 7 (not mine), `test_jarvis_talk.cjs` 348/351 (three answers).
- Red before, green now: `test_small_phone.cjs` (the chip "Talk" was 37 px wide).

## Only a real phone or key can show
- How fast Google opens, how the voice sounds, and whether JARVIS's own voice from the iPhone speaker stops him by mistake (the leak is learned; levels here are made up).
- Whether his iPhone allows dictation inside the installed app. If not, he now reads exactly that, and only a key or the keyboard's microphone helps.
- After a turn iOS may want one tap more; then the button says "Go on".

## What did not work
- Google's new full-duplex model hums and overlaps by itself, but its free tier is 5 talks a day, it takes no typed notes in mid-talk (our yes and privacy rules need them) and has no British voice. I stayed with the current one.
- The first "mm-hm" exists only after his first talk with the key: three tiny sounds are fetched once, 4 s after it ends.
- When JARVIS answers without the key, his voice cannot be talked over on every phone; the Cut in button always works.
