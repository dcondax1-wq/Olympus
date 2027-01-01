# What an answer may carry (SCREEN draws it; BRAIN, WEB, LOCAL, APPBRAIN, MAKE fill it)

Everything is optional. Without it the page looks as it does today.

**While it comes** `onWords({ text, md, done })`, each time ALL the words so far (replace, never add).
`text` = plain words as today (the voice, the log). `md` = the same answer as markdown, whitespace and line breaks untouched. The screen smooths it word by word, so send as often as you like, whole words or whole sentences.

**When it is done** the reply:

| field | what | drawn as |
|---|---|---|
| `text`, `say` | plain words, as today | the line, the log, the voice |
| `md` | markdown (below) | the rich answer |
| `sources` | `[{ url, title }]`, https only; `[1]` `[2]` in `md` point at them | small chips, the marks are taps |
| `follow` | `['short question', ...]` | the first two as chips |
| `brain` | one small word: `Gemini`, `Groq`, `This device`, `Wikipedia`, `Claude` (else `provider` is used) | a quiet word under the answer |
| `pictures` | `[{ src, alt, credit, href }]`, hosts below | a picture beside the first lines |
| `visual` | as in docs/JARVIS_FULL.md | the hologram, as today |

**Markdown that is drawn:** `##` / `###` headings, paragraphs, **bold**, *italic*, `code`, ~~struck~~, links (https, mailto, tel), `- ` and `1. ` lists (nested, `- [ ]` ticks), tables, `> ` quotes, `---`, code fences with their language, maths `\( \)`, `\[ \]`, `$$ $$` and `$x^2$` (money like $5 is never maths). Three fences are drawings:
- ` ```chart ` lines: `type: bars | line | pie`, `title: ...`, `unit: $ | %`, then `name: number` per line.
- ` ```flow ` lines: `A -> B: label` (steps of how a thing works).
- ` ```html ` gets a Run button: a closed frame (`sandbox="allow-scripts"`, no network, no storage).

**Two next questions at no extra cost:** a last fence ` ```next ` with one question per line. The screen takes it out of the words and makes two buttons of it, also while it is still coming. Whoever reads the raw words himself (voice, log) cuts it with `nextOf(raw, open) -> { md, next }` from `jarvis/rich/parse.js`. BRAIN's lines: `screen-next.patch`. Without it the buttons come from the answer's own headings.

**Short or whole:** answers of his own pages stay one line with "More". Whole stand: everything with `md`, every AI answer, and without a key the intents `world_*`, `local*`, `look*`, `wit_how*` (or `src` `world` / `local`). A button in `apps`, `openRequest`, `copy`, `file` always stands there; a page link in `links` stands there when the words say tap or he asked to open it. A question with `pending` stands there whole.

**Pictures only from** our own site, `data:image/`, `blob:` and `upload.wikimedia.org`. Any other picture address becomes nothing (a picture address can carry his words away).

**For BRAIN (agent.js), so that it arrives:** `tidy()` takes the marks out and squeezes the spaces; keep that for `text`, and pass the raw words (after `safe`, `honest` and the number check) as `md`. In SYSTEM the sentence "No markdown, tables, links" goes; instead: "Short answers are plain sentences. When it helps, shape the answer in markdown: a one-sentence answer first, then short ## headings, lists, a table to compare things, fenced code with its language, a chart or flow fence for numbers or steps. Never a heading on a short answer." `chain.js` `norm()`: hand `md`, `sources`, `pictures`, `brain` through (`str()` there squeezes spaces: not on `md`).

**For MAKE:** `#octmade` is built with the first panel, in both October screens (an empty one is not in the page: `make/draw.js` builds its own). Append a panel: `window.JOCT.made(id, title)` -> an element in the October look (same id = the same panel again), `window.JOCT.unmade(id)` takes it away.

**For anybody with a canvas of their own (APPFACE):** `tools/web_public/jarvis/rich/index.js` has no page knowledge: `createRich(el, { motion, onGrow }) -> { words(md), done(md, { sources }), clear(), busy }`, styles in `jarvis/rich/rich.css` (variables `--rc-*`). Nothing is fetched, text goes in with textContent only.
