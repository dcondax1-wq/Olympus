# HOLES, the night to Sat 2027-01-02 (GUARD). Newest first. Patches: `tests/fixtures/guard/`

| For | Hole, tried in a real browser | Cause | Smallest fix |
|---|---|---|---|
| STUDIO, PAPERS, APPMAKE | The **file he saves** has no closed frame around it: pictures, scripts and hidden requests an AI wrote call a stranger's server as soon as the file is opened (12 different calls got through the cleaning of the site writer) | a list of bad words never catches all: `&#104;ttp`, `u\72l(`, `image-set(`, `<svg><image href>`, `new Image().src`, `window['fet'+'ch']` | This line first in the head of every saved file, it stops all of them: `<meta http-equiv="Content-Security-Policy" content="default-src 'none'; script-src 'unsafe-inline'; style-src 'unsafe-inline'; img-src data: blob:; font-src data:; media-src data: blob:; form-action 'self' mailto:; base-uri 'none'">` |
| STUDIOAI | A script that sends the visitor to another address (`location.href = ..`, `window.open(..)`) passes `scriptBad`; no policy can stop that one | `studio/ai/mend.js`, `scriptBad` | `mend.patch` |
| lead | With a made website on the whole screen the **911 / 988 button lies under it** (on the base too, with the 60-second website; he can say it to the live voice there) | `site60/stage.js` stands at z-index 2147483000, the answer below it | `renaissance/jarvis-help.js` (new, in my branch) and `help.patch` (one script tag in `more.html`): the button comes up in the browser's top layer |
| lead | **"I should call it a day" puts a task "call it a day" on his list**; the same with "I have to be honest", "I need to get a life": 19 of 21 sayings tried | `core/tools_core.py:57`, "i need to / have to X" is always a task | `idioms.patch` (2 lines in `core/tools.py`), then a new phone pack |

Tests: `test_breakers_file.cjs`, `test_breakers_help.cjs`, `test_breakers_idioms.py`. New for the joins: `test_breakers_making.mjs`, `test_breakers_studio.cjs`, `tools/perf_jarvis.cjs`.
