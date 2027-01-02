# The Claude-app JARVIS, joined (branch `night-0102-app`)
**State: TRIAL JOIN. Not for publishing yet: APPMAKE's real maker is not in it, `make/index.js` is a stub, so "build me a website" makes nothing.**
| Part | Joined at |
|---|---|
| APPMIND | 31e7dae1c |
| APPFACE | c1c1a90a1 |
| APPMAKE | 64f687d89 (ground, looks, seam; maker still a stub) |
| HANDS | fb7747969 |
| GUARD | only its app tests: `test_breakers_app.mjs`, `test_breakers_frames.cjs`, `test_breakers_file.cjs` and their fixture |
## Tests
Green: mind 23 + 64 + 132 + 66 + 133 + 39, brain 52, hands 91, kit 1, face mind 65, face voice, face page 70, answers 55, workshop 99 (alone; under load 1 or 2 of its waits run out), breakers 65, closed frame 11 of 11, `test_jarvis_deep.py` 44.
Red: `test_breakers_file.cjs`, 1 of 2: with the policy line in, a saved page can still send the visitor away (`<meta refresh>`, `location`, `window.open`). No policy stops that; APPMAKE's cleaner has to.
Known red, not from tonight: `test_jarvis_deep_page.cjs` runs out of time on the base too; it is for the old face and `--build` skips it.
## Built
Phone and browser: 158 files, 8.3 MB, page 1,253 KB. Computer: 8.6 MB on disk. Both privacy checks clean.
## For the publish
Capabilities changed in both pages: Notion gains `notion-create-pages` and `notion-calendar-create-events`, so the declaration must be made again. Nothing else changed.
