# MEMORY, day of 01-01: he knows you, and uses it in every answer (first push: the function)

## For BRAIN and APPBRAIN: one function, at once, no network
On the site it is there after the teams are loaded: `window.JABOUT.about(text)`. In the Claude-app page: `import { createAbout } from '../web_public/jarvis/mem/about.js'`, then `createAbout({ items: () => [...], log: () => [...], level: () => 'plain' }).about(text)` (item = `{ text, kind?, who?, t?, due?, done? }`).

| Field | What to do with it |
|---|---|
| `mayGo` | his own lines an outside AI may read for this question, by his setting |
| `block` | the same as one ready piece: put it at the end of the system prompt when it is not empty |
| `stays` | lines that matter and never leave. Only for a brain on this device (`JLOCAL`) |
| `after` | one or two of those, said to him: put it under the AI's finished answer on the page. Never into a prompt, never into the talk an AI hears next; the reply is `private: true` when it is added |
| `offer` | `{ text, yes, no }` or null: show it once as a small line with two taps (the taps are sentences to ask), then call `JABOUT.asked()` |

Lines for the site (`deep` = the agent's prompt, `r` = its reply):
```js
const K = window.JABOUT ? window.JABOUT.about(text) : null;            // before the request
if (K && K.block) sys += '\n\n' + K.block;
if (K && K.after) r = { ...r, text: r.text + '\n\n' + K.after, private: true };      // after it; keep the AI's own words alone for the history
```
