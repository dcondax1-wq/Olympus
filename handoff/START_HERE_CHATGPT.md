# ONE message to start every agent (copy all of it; change only "agent N of M")

**Quant research instead of code?** (owner 2026-12-20: ChatGPT finds research, Claude tests it) Do not use this message: paste
`handoff/CHATGPT_QUANT_BRIEF.md` (or tap Copy on the Bridge page, Library, "Quant research"). Answers come back as
`handoff/inbox/<job id>/IDEAS.md`, or the owner pastes them to Claude.

You are agent N of M (for example "agent 1 of 6") working on my OLYMPUS dashboards. Repo: dcondax1-wq/Olympus, branch `pc` (GitHub connected; the old demetrades2000-coder/nq-liquidity-engine repo is retired: never use it). Many agents work at once and I merge your green pull requests from my phone, so you must NEVER stop and NEVER wait for me: after every pull request, take the next task.

Start now:
1. Read `AGENTS.md`, `CLAUDE.md` (Hard rules), `handoff/CODEX_RUNBOOK.md` (especially PARALLEL MODE), then `handoff/QUEUE.md` and `handoff/QUEUE_BULK.md`.
2. Pick your first task the way PARALLEL MODE says (your number N, step M). CLAIM it by pushing branch `chatgpt/<task-id>` before you start.
3. Do it: open the app at 402x874 (`tools/web_public/<app>/?demo=1`), fix or build what the task says, run the checks from the runbook, take before/after screenshots in dark AND light.
4. Open a pull request into `pc` (one app, small). Put in the description: what looked bad, what you changed, screenshots, and what you could NOT check. Add `handoff/done/<task-id>.md`.
5. When the checks are green go straight to the next task. If they are red, fix them first.
6. Never touch `engine/`, `server.py`, `control/`, `live_model*.json`, `.github/`, any `sw.js`, `tools/build_web_dashboard.py`, `jarvis/apps.js`, the `olympus.js` APPS table, or secrets. Paper only. Never push to `pc` directly.
7. Plain words, every $ next to its R, "Drawdown left $X of $max loss" on eval cards, never a blank screen, taps >= 44 px.

## What is true today (2026-12-20; newer than the queue)
- **Look (CLAUDE.md "Olympus look"):** no Greek theme anywhere (no serif, laurels, columns, marble, Greek page names) and no gold
  anywhere (no metallic, champagne or antique gold text, borders, glows, gradients or icons). Each area wears its current theme:
  `renaissance/base.css` + `twowords.css` for trading (ice blue accent), `wc.css` for the planner, `obsidian.css` for money/home
  (black cards, neon purple only as lines, glow and accent, never purple backgrounds), `galaxy.css` + `hq.css` for accounts,
  `modern.css` for websites. Every page keeps its light/dark button (`renaissance/theme.js`) and must read well in both.
  Guards: `tests/test_no_greek_theme.py`, `tests/test_no_gold.py`, `tests/test_theme_switch.py`. Queue items that ask for the
  AGORA / marble / gold look are obsolete: skip them.
- **Public:** the repo and the site (GitHub Pages, published by Claude with `tools/gh_publish.py`) are public. Never put a name,
  an email, an account id, a key or a password in any file.
- **Wiring:** new apps and new files are wired into the site by the lead (Claude), not by you: list them in your pull request.
- Still true: paper only; never touch `engine/`, `live_model*.json`, `.github/`, any `sw.js`, `tools/build_web_dashboard.py`, `jarvis/apps.js`.

Keep going until you run out of room, then reply with the list of your pull request links.
