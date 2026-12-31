# SPEED lane, 12-30 night: report

**What he can do now:** open JARVIS on a bad signal, or in a plane, and ask "How did I do this month?": the answer is there in under half a second. Same for "How are my accounts?", "What did I miss today?", "Show my tasks".
From the second open on, the engine is awake about a second after the page.

| Measured on this machine, drawing off | before | after |
|---|---|---|
| Good phone signal (12 Mbit, 60 ms): question asked the moment the page opens, first visit | 5.3 s | 2.1 s |
| Bad signal (outside sites never answer): same question, first / second visit | 4.6 / 4.0 s | 1.9 / 1.8 s |
| Bad signal: "How did I do this month?" / "Hey Jarvis, you up?" | no answer in 12 s | 0.33 / 0.21 s |
| Bad signal: 25 questions, middle / slowest / over 0.5 s | run cut off, at least two got no answer in 12 s | 37 ms / 328 ms / 0 |
| In a plane (page opened again without signal): middle / slowest | not measured | 57 ms / 451 ms |
| Engine ready, first visit, good / bad signal | 17.9 / 34.1 s | 15.3 / 14.3 s |
| Engine ready, second visit, good / bad signal | 6.3 / 24.4 s | 1.1 / 1.1 s |
| Engine alone: first / second / after an update | 6.6 / 4.3 / 4.3 s | 7.3 / 0.5 / 2.0 s |
| Download, first / second visit (bad signal run) | 14.3 / 14.3 MB | 9.8 / 3.3 MB |

Honest: the first engine start is not faster to compute, only smaller to load; real phones differ. A first paint comes after 0.1 to 0.3 s, so "within 100 ms" is not reached on a phone signal, and a question asked at once still takes about 2 s there.

**How:** the engine keeps a picture of itself on the phone and wakes from it (no key and none of his words in it, tested); `jarvis/ready.js` fetches the 70 files behind usual questions (1.2 MB unpacked) once, answers from memory, stops waiting for an outside site after 0.7 s;
the 25 MB meaning model waits until the engine is up. The engine takes about 92 MB of the phone's storage.

**Answers did not change:** 25 questions on the real network before and after: the same words, except the clock time and "4 h ago" / "5 h ago". Answer bank: 373 right before and after (its floor of 385 was already missed).

## Wire
1. Lead: `python tools/bump_versions.py --apply` (pocket.js, phone.js, meaning.js, meaning-phone.js; `jarvis/ready.js?v=1` is new). `jarvis/pocket/files.json` is gone, `python_stdlib.zip` moved to `tools/pocket/`.
2. Lead, `sw.js`, just before `e.respondWith(appNetFirst(req));` (not tested; saves one wait per wave of files on every open):
   `if (brain && url.searchParams.has('v') && /\.js$/.test(rel)) { e.respondWith(caches.match(req).then((hit) => hit || appNetFirst(req))); return; }`
3. MIND, `jarvis/now.js` `live`: `setTimeout(ok, 2500)` -> `setTimeout(ok, 900)`: a question asked at once can wait there for the PC's report. It then uses the saved numbers, so check the wording of old data.
4. COMMANDS, `renaissance/jarvis-voice.js` `begin`: 2.5 MB of voice competes with his data on the first visit:
   `const begin = () => { const go = () => (window.requestIdleCallback || ((f) => setTimeout(f, 1200)))(() => { if (V.isOn()) V.ready(); }); Promise.race([window.JREADY && window.JREADY.ready, new Promise((ok) => setTimeout(ok, 5000))]).then(go, go); };`
   (first spoken word was not measured; the ready-made lines are one 2.5 MB file, a Range request for one line would need a few KB).
5. DESIGN: with drawing on, this machine's main thread stalls up to 1 s at start while the reactor's shaders are built (software drawing here; look at it on his phone).

## Tests
New: `tests/test_jarvis_ready.mjs` 17/17, `tests/test_pocket_speed.cjs` 14/14 (counts files, bytes, calls; no seconds). Measuring: `node tools/speed/jarvis_speed.cjs [--net 4g] [--far hang] [--plane] [--real]`.
Green: pocket 15/15, pocket_page 11/11 (one check changed: the site's to-do list now reaches the engine without the network, so an earlier task may be named first), pocket_offline 4/4, pocket_private, meaning 161/161, chain 56/56, agent 269/269, follow 33/33, jarvis_30 349/349, page 46/46, reactor 42/42, notes 12/12 (11/12 once with the machine busy), no_gold, no_greek, theme_switch, 21 of 22 core suites, `pocket_build.py --check`.
Red before and after: test_jarvis_bank (373, floor 385), test_jarvis_book 145/146, test_jarvis_brief 23/24, test_jarvis_know 88/92, test_core_org (second-brain.html not in rooms.json), test_w26_q_speed (2). Not run: test_fast_tabs.py, test_oly_perf.py (no Python Playwright here).

## Only his phone can show
Seconds on the iPhone; whether Safari keeps the 92 MB picture (if not, it starts the old way by itself); battery. A hidden page asks for no data (tested in Chromium).

## Left
A question in the first second on a phone signal (2 s); first spoken word; first-ever engine start.
