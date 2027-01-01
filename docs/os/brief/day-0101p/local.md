# LOCAL: a real AI on his own device, no key, nothing leaves it (2027-01-01)

**Say: "turn on the offline brain"**, then **"yes"**. (Or Settings, "Brain on this device", one tap.) He hears the size before anything is fetched.
| Device | What he gets | Once |
|---|---|---|
| iPhone | Quick, Qwen3 0.6B: writes, rewrites, ideas, chat. Weak on facts, so it leaves "who was" and "how many" alone | 352 MB |
| Windows PC, 8 GB | the same | 352 MB |
| Apple-chip Mac | Good 1.7B, or Best 4B | 984 MB / 2.3 GB |
| Chrome 148+ on a computer with 22 GB free and 16 GB memory (or a 4 GB+ graphics card) | Chrome's own model, found by itself | Chrome's own download |

Then, without a key: "roast me", "write a toast", "explain the tides", "is coffee bad for you", "make it shorter". Also, key or not:
"between us: ..." (only this device hears it), "ask the offline brain ...", "is the offline brain on", "turn off the offline brain", "remove the offline brain".
By itself it never takes an errand, a trade, a bet, leads or phone numbers, today's news or his account numbers, and a sentence that tells him to take a trade is cut out in code.

## Wire: `git apply tests/fixtures/local/seam.patch` AFTER BRAIN is merged (tested on 804975c06; three lines, his own 47 page checks stay green)
1. `renaissance/os/jarvis-plus.js`, top of `J.ask`: `JLOCAL.mine(t)` goes to the ears first. Without it "turn on the brain on this device" opens the **Google key window**, and "make it shorter" after a "between us" goes to the AI with the key (the secret itself did not go out in any of my tries). "Turn on the offline brain" works either way.
2. `jarvis/front.js`, `near()`: `JLOCAL.rescue(t, op)` in place of the bare `ask`. It works without it; with it the answer may use what he told JARVIS, says "from memory, not looked up", and is marked private when it is.
3. `jarvis/extra/index.js`: a team's own time limit (`m.late`). Without it a slow phone is cut off at 18.5 s.
4. BRAIN: the tool `think_on_this_device` is in JHANDS with `private: true`: show its answer to him, never hand it back to a cloud model.
5. WEB: `JLOCAL.read(question, lines, { from })` answers out of passages you found, or null. LIVE: `JLOCAL.reply(text, { onWords, signal })`, or null.
6. Lead: version tags; `tests/run_area.py` gets my three tests. `sw.js` needs nothing, it already keeps `jarvis/*.js`.
7. STATE.md: "Offline brain (01-01): off until he says 'turn on the offline brain'; 352 MB on the iPhone; real speed and quality not seen yet."

## Files
New: `jarvis/local/` (models, worker, chrome, device, words, index, panel, `lib/webllm.js` 5.9 MB, fetched only after he turns it on), `tests/test_p0101_local.mjs`, `tests/test_p0101_local_page.cjs`, `tests/test_p0101_local_key.cjs`, `tests/fixtures/local/seam.patch`. Changed: `jarvis/extra/local.js`, `docs/ASSETS_LICENSES.md` (one section added; not my file).

## Tests (pretend engine; no model was fetched or run)
- `test_p0101_local.mjs` 160/160. Real page: phone 18/18, computer 4/4, killed page 1/1, real library without a model 3/3.
- With BRAIN's 804975c06 merged in: dead ends 7/7; with a pretend key 14/14 with the patch, 11/14 without it (point 1). Alone on my branch these two print NOT YET.
- Older: extra 5/5, breakers_extra 79/79, breakers_reach 3/3, october 56/56, october_phone 54/54, few_words 32/32, no_gold 9/9 (its browser part skipped), Greek, theme and motion guards green. `test_sw_pages.py` could not run: Python Playwright is not installed here.

## Only his machines can show
Real speed, how good the answers are, whether 352 MB survives in the iPhone's Safari (a killed page does not try again by itself), Chrome's own model on his Mac, the download time.

## Did not work / honest
- Hugging Face began to refuse this container, so sizes and version ids come from its listing, not from a download.
- Each model also needs one small program file from `raw.githubusercontent.com/mlc-ai` (main branch). I did not fetch it, and it has **no fingerprint check**. The worker that runs it can reach only those two hosts while loading, and nothing once ready.
- A small brain can be wrong in a sure voice. Its answers say "from memory, not looked up".

## Next
Keep that program file on our own site with a fingerprint; let WEB's passages feed it, so facts come with a source; a 20-question quality check on his Mac.
