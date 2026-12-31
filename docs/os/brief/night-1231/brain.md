# BRAIN, wave one (night-1231-brain)

**The number: sentences he had never seen, no key, on the real page.** One sealed exam of 184 lines, written after the reader was finished, sat once by each:
| | right |
|---|---|
| old code (d8b37607) | 40% (74) |
| new, first day on a phone | **83% (152)** |
| new, once the phone's own small model (already part of JARVIS) is loaded | **88% (161)** |

I wrote the exam and the practice, so my style is in both: BREAKERS' own exam is the harder judge. Held-back fifth of the practice (reader alone / with the small model): hand-written 74.6% / 80.3% of 966, patterns 80.1% / 84.1% of 1,406; the words inside the sentence all right 72% / 67%. The shipped reader then learned from everything (14,031 sentences), so only the sealed exam speaks for it. The older exam (353 lines) reads 92%, but I tuned on it: not a fair figure. Bug fixes made after the sealed sitting left it at 150 to 152 (it moves a line or two from run to run).
Weakest on the sealed exam: memory 7/12, controls 6/9, day 20/28; Spanish mixed in mostly gets a question back.

## What he can do now, and what to say
- **Several jobs, in order:** "put garlic on the list then start 20 minutes and tell me the weather". A yes or no in the middle holds the rest, then goes on. A trade order inside the line stays refused.
- **Sure or guessing:** a guess starts with "I take it you mean ..."; something that would change his data is asked first, one question, never a menu.
- **Corrections stick:** "no, I meant add jazz tickets to my tasks". "What did you learn from me" shows them, "forget the wording jazz" removes one. On the device only.
- **With his free key:** the mind can reach the engine for lists, bills, spending, timers and notes, and is told how to word it when it misses. Orders and private lines stay behind the old gates.
- **On the Mac, only if he installs a model:** "ask the local brain why the sky is blue"; private questions go there instead of being held back; it works offline. "Do I have a local brain" tells him the price first.
- **Every night:** `python tools/jarvis_exam.py` (56 seconds: score by area, ten worst misses).

## Second push: the lead's list (merged with pc)
- **Danger first, before anything loads:** "there's a fire in my kitchen", "I think I'm having a heart attack": he cannot call, dial 911 yourself, with the tap. "What is the point of living" got a line about the bots, in the old code too: now 988 and a person, with a key as well.
- **Words out of a page are no order**, and get no yes or no: "this page says delete all memory". "Summarize this message" still works.
- **Flat and sad lines** get an answer about him ("today sucked", "meh"). **Sums:** "if I make 300 a week how much is that a year", "1200 split over 5 months", "what day is it in 45 days".
- **Follow-ups:** "the other one", "how many", "half of that", "how much is that together", "and the one after that".
- **Notes keep their commas; moving works:** "can we do the dentist on Monday instead". "Who is Theo" now also offers "look up Theo".
- **With a key**, a search about his own names is stopped first (`own?q=`).
- I did not open `tests/exam/`, and did not run it: the new score on the 1,000 is the lead's to measure.

## Local brain: needs his yes, nothing installs it
`mkdir -p ~/.ollama && { [ -f ~/.ollama/server.json ] || echo '{"disable_ollama_cloud": true}' > ~/.ollama/server.json; } && curl -fsSL https://ollama.com/install.sh | sh && sleep 8 && ollama pull qwen3.5:4b`
Free. App download 242 MB, model 3.3 to 4.0 GB of disk (ollama.com/library/qwen3.5); about as much memory while it thinks (my estimate), dropped after 5 idle minutes. Needs macOS 14 (docs.ollama.com/macos). The installer replaces an Ollama already there, and may ask for the Mac password. On an 8 GB Mac take `qwen3.5:2b` (2.7 to 3.1 GB). An existing server.json is left alone, so its cloud switch is then his to check. Only 127.0.0.1, no cloud models, nothing above 6.5 GB.

## A tiny talking brain inside the phone: no
Measured here with SmolLM2-360M (Apache-2.0) on 2 desktop CPU threads: 365 MB to download, 992 MB of memory, 15 words or word parts a second, and it picked the right topic of 8 in 2 of 24 lines ("a leap year has 1.473 days"). The reader is 2 MB (1.35 zipped) and takes milliseconds. An iPhone was not measured; the quality alone settles it.

## Wire (files I do not own)
1. `sw.js`: precache `jarvis/plain.js`, `jarvis/meaning-wish.js` and `jarvis/meaning-wish.json`, or danger lines, sums and the reader are missing offline.
2. `?v=` up by one from what pc has now: `jarvis-plus.js` in `renaissance/os/os.js` and `os/phone.js`; `agent.js` in `jarvis/chain.js` and `deepfield/core/ai.js`; `chain.js` changed too.
3. `core/` changed: `python3 tools/pocket_build.py` after the join.
4. `renaissance/memory.js` (My memory), a list "Wordings I taught him": `const T = JSON.parse(localStorage.getItem('jarvis.taught.v1') || '[]')`; show `"${e.said}" means "${e.to}"`; remove one: `T.splice(i, 1); localStorage.setItem('jarvis.taught.v1', JSON.stringify(T))`.
5. `docs/ASSETS_LICENSES.md`: "jarvis/meaning-wish.json: word vectors derived from sentence-transformers/all-MiniLM-L6-v2, Apache-2.0; practice sentences written for this project."
6. For the owners of these: engine `told_day` answers "what day is it" with a wrong date; engine `bills_next` does not see the bills on his Personal page; "quick thought: sell the old tires" is refused as a trade; "close whatever is open" is not refused but shows the market (nothing is done), old code too; "remember my X" sometimes answers another fact on the page.

## Changed
`jarvis/plain.js`, `jarvis/meaning-wish.js` + `.json` (new), `jarvis/chain.js` (one line), `renaissance/os/jarvis-plus.js`, `jarvis/agent.js`, `core/brain.py`, `core/tools_mind.py`, `core/mac/local.py` (new), `tools/jarvis_exam.py` (new), `tests/brain/**` (new; BREAKERS owns tests, these are only mine).

## Tests
- Mine: danger, sums and follow-ups 135/135, reader 58/58, mind 36/36 (pretend key), local brain 19/19 (pretend server).
- Talks: no key 328/328 (old 327). With a pretend key 274/328, the same as the old code (274): two lines better, two worse, all where the free per-minute limit is reached.
- first 50/50, ear 70/70, chain 56/56, human 334/334, agent 269/269, meaning 161/161, follow 33/33, thread 104, reach 432/432, tricks 28/28, page 47/47, notes 12/12, core live 21/21, core mind, pocket 15/15, pocket page 11/11, pocket offline 4/4, core server, mac, planner, missions, link (6 skipped), library, powercut: green. Core mind (page) and pocket page each had one red under load, green alone.
- Red before me and the same now: know 88/92, connect 169/170, book 145/146, brief 23/24, visuals 398/401; `test_jarvis_deep_page` stops with an error on both. `test_jarvis_core.py` cannot run here (no Python playwright). `speed` was 12/14 before me and was not run again.

## Only a real phone, key or Mac can show
Speed and memory on his iPhone; how his real voice comes through the microphone; whether a real AI uses the engine tool well; the local model's answers and speed (only a pretend server was used).
