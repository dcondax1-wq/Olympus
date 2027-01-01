# MIND: the free Google key, tested and used (night 0101)

Built against a pretend Google that refuses like the real one. No real key was used.

## What he can now do (the exact sentence)
- **"test my key"** (also "does my google key work", or Settings, Test): one real small question, then "It works" or the one thing to do, with Google's reason behind More. Told apart: wrong, run out, seen in public, old kind, locked, switched off, blocked, not verified, wrong country, no free use, still waking up, used up today, overloaded, no signal. A new key gets two more tries over 22 seconds.
- **"what is the latest iphone"**, **"google the population of Lisbon"**, **"what is new with Gemini"**: searched, with the pages named.
- **"find three free invoice apps, compare them and put the best in my notes"**: searches, compares, shows its pick, asks once. His "yes" writes the note.
- Out of turns: the second free company answers. Nobody left: the reason and when it is back.
- Long answers start with the headline on its own line.

## Search on the free tier
Google's price page: free search only on `gemini-2.5-flash-lite` (new keys may not get it) and on the live line. Both are tried in that order, a shut door is remembered, and the line with 20 talks a day is never used. Both shut: he says he could not look it up.

## Found and closed
"google" plus a name from his own memory went to the AI. Names and secrets he told JARVIS to remember now stay here (page test 8).

## Wire (files that are not mine)
- `renaissance/more.html`: bump the tags of `chain.js`, `agent.js`, `jarvis-plus.js`, `assist-ui.js`. `chain.js` imports `agent.js` by name.
- `renaissance/more.html`, `#btest` handler, to show the page that helps: after `msg(...)` add `if (r && r.link) { var a = document.createElement("a"); a.href = r.link.href; a.textContent = r.link.label; a.target = "_blank"; a.rel = "noopener"; $("bmsg").append(" ", a); }`
- `jarvis/checkup.js`, `key()`: last `fix:` becomes `fix: (bad[0].r && bad[0].r.fix) || 'Try again when the signal is better.'`, and `why` uses `x.r.line || x.r.error`. Until then its advice can be wrong for a key that needs replacing.
- Ring: `jarvis:step` now has `text` = one word (Searching, Comparing, Writing), `word` the same, `long` the sentence when there is one.
- `jarvis/tools.js`, `web_search`: "there is no free one a phone page can call" is no longer true with a Google key.

## Changed files
`jarvis/{agent,chain,assist-ui}.js`, `renaissance/os/jarvis-plus.js`. Tests: `tests/n0101_mind_google.mjs` (the pretend Google), `tests/test_n0101_mind_key.mjs`, `tests/test_n0101_mind_page.cjs`. `core/` and `deep-brain.js` untouched, no pocket rebuild needed.

## Tests
- New: key 72/72, page 21/21. Old, green: agent 269, chain 56, checkup 52, live core 105, live ask 53, first 50, ear 70, extra 5, n1230 all, parts 42, jarvis_page.
- Talk with a pretend key: 295/351, before my work 297/351. The two lines that differ pass when run alone; the pretend key's minute limit is the likely cause. Without a key I ran hard, ideas and money: 137/138, the one miss is old.
- Red before too: jarvis_connect 169/170, jarvis_know 88/92, w26_j-agent 640/645, w26_j-coach 2, w26_j-brain 1 (not on the list), human 328/334. test_sw_pages could not run here (no Python playwright).
- Not run: the rest of `run_jarvis.sh` (holo, reactor, tiles, notes, anywhere, pocket, core). The last edit (the big line of the key test) was followed by key, page and chain only.

## Only a real key can show
Whether it works, which search door it opens, how long a search takes, and the exact words of some refusals (old kind, blocked and no free use are my wording of Google's documented cases).

## Not done
No new button on the main screen: the sentence and the Test button in Settings do it. Google's own search chips are not drawn; the pages are listed instead.
