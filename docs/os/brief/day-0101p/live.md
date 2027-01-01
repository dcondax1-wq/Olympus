# LIVE: talking to him (Fri 2027-01-01, branch `day-0101p-live`, `day-0101p-all` merged in once)

**What he can now do, and what to say** (live voice = with his free Google key)
- Tap the microphone: a word is there at once ("Here, sir."), kept on his device, before Google's line is open. Only the very first talk waits for Google.
- **"Hey"**: one to three words back, never the same twice in a row. A finished sentence is answered without the old wait; one that hangs ("so I was thinking that...", "what time is it in...") gets time.
- Cut him off mid-word. A cough does not stop him: he goes on from the same place (without a key: on a computer; on an iPhone a tap cuts in).
- **"Call Nova on Discord"**: rings on his own sentence, no second yes, and JARVIS lets go of the microphone. "Go on" and the call's button stay on the screen. A model that wants to call by itself only gets a card with Yes and No.
- Everything the other teams built works while they talk (music, panels, pages, memory), also tools that wake up after the talk began.
- **"What is on my planner?"**: read to him by his own device; Google learns only that there was an answer. Switch: Voice, "Read my own things to me".
- Silent for 2.5 minutes: the line closes ("Resting. Just talk."), his first word opens it again and is not lost.
- **"What should I do now?"**: the one move that pays most, with the reason.
- No key: the same talk with the phone's dictation: a small fitting line while he thinks, "thanks" gets silence, "more" gets the rest.
- The call screen wears the October frame: state, clock, a line that moves only with real sound, his words small, JARVIS's large, Mute / Camera / Voice / End.

**Wire (files that are not ours)**
- `jarvis/live/talk.js`: `live.js`, `ask.js`, `who.js` `?v=3` -> 4; `jarvis/agent.js` line 838 `live/live.js?v=3` -> 4. `renaissance/jarvis-talk.js`: `live/talk.js?v=6` -> 7, `live/turns.js?v=1` -> 2. `renaissance/more.html`: `jarvis-talk.js?v=7` -> 8, `jarvis-voice.js?v=8` -> 9.
- No `sw.js` lists `jarvis/live/` (checked), so `endings.js` needs no line. `jarvis/sw.js` keeps `say.js`, `voice-mode.js` and `voice-engines.js` without a tag: raise its version. Rebuild the pocket.
- GUARD's `live.patch` is in by hand: do not apply it again.

**Two things for the lead to know (say no and they go)**
- No JARVIS key but a Google key on the videos page: the talk uses that one, to Google only, and says so once. Off with the smart brain. (`lent` in `jarvis-talk.js`)
- "Hey JARVIS" for ten minutes after a talk, computers only: opens only after his yes, asked once; a sign with Stop stands there. (`createStandby` in `turns.js`)

**Files**: `jarvis/live/{live,talk,ask,who,turns,endings}.js`, `jarvis/{say,voice-mode,voice-engines}.js`, `renaissance/{jarvis-talk,jarvis-voice}.js`, `tests/test_p0101_live_{core,endings}.mjs`, `tests/test_p0101_live_{page,call,turns}.cjs`.

**Measured with a pretend Google** (thinks 250 ms): last word to first sound 0.56 s, 1.03 s when the sentence hangs (before: about 1.1 s always). Without a key 0.67 s (before 1.0 on a computer, 1.7 on an iPhone); "maybe more to come" 1.3 s. "Call K1 TRX9" with the real phone engine and all teams joined: 60 ms to the ring.

**Tests on the joined tree**
- Ours: live_core 95, endings 128, page 43, call 120, turns 114: all green. Old talk tests: live_core 105, live_ask 53, live_sound 22, talk_core 105, talk_turns 86, ramble 47 + 33, say 28 + 5, senses 100, skills 281, w26_j_voice 98, few_words 32, october 62 + 58 (with the patch below), no_gold, no_greek, theme_switch: green. GUARD: live 10/10, memory 5/5, calls 11/11. BREAKERS: page 115/115, tricks 28/28, rough 11/12.
- Red, named: test_live_page `talk` 42 of 43: "line open" 4.9 s, limit 4 s. Red under load before today too: from asking for the microphone to an open line it is 0.5 s, the rest is this machine drawing the ball without a graphics card.
- Red because the tap on the ball now IS the talk: 2 checks in test_jarvis_october(_phone).cjs count clicks on the old microphone. Apply `tests/fixtures/p0101_live_october.patch` (not our files), then green.
- Red, for all teams: BREAKERS `rough slow` (6 times slower processor). The first two answers after opening take 7.6 and 10.2 s on the joined tree (limit 3). With our files as they were yesterday: 6.9 and 14.7 s, so not ours. The code before the wave: one late answer, 5.5 s. One run each on this machine: something the wave loads at the start keeps a slow phone busy.
- Red, not ours: test_n0101_voice_pages `siri` wants four steps, PHONE made the page three pictures (1bbfa63da). test_jarvis_page.cjs (7) and catalog/test_voice.cjs check the old screen, red before.

**Only a real phone, key, Mac or PC can show**: Google's own speed and voice, echo on a loud speaker, whether the iPhone opens the call sheet by itself (if not, the button is there), whether Google takes a longer tool list on a resumed line.

**Did not work / not done**: on a first visit his engine needs some seconds; until then calling and music are not there (an open talk learns them when they arrive). The call screen was not looked at in the December look.

**Next**: one real talk with his key on his iPhone, and listen to where it still waits.
