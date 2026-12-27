# Mac crew: what is really possible (facts, Sat Dec 26 2026)

**Nothing here was run on a Mac.** Sources: artifact type definitions, runtime contract 0.2.113 (`desktop.d.ts`, `mcp.d.ts`,
`sample.d.ts`, `dictation.d.ts`, `tts.d.ts`, `user.d.ts`; the `claude.use` preamble stands for `claude.d.ts`, no separate file was
returned), [code.claude.com artifacts](https://code.claude.com/docs/en/artifacts), [scheduled tasks](https://code.claude.com/docs/en/routines),
[cloud sessions](https://code.claude.com/docs/en/claude-code-on-the-web), [headless](https://code.claude.com/docs/en/headless),
[costs](https://code.claude.com/docs/en/costs), [Install as app](https://claude.com/resources/articles/install-as-app).
Marks: **SURE** = written in the types or docs. **MAC** = only a test on his Mac can tell.

## The answer in one paragraph
The strip can be built. A page **cannot** start or message a Claude Code session. It can most likely **fire a saved scheduled task**
with his words, and the agent can write its answer back into the page's own small database. That gives three real agents, on his
plan, with no terminal. It is **not proven** until the test page fires once on his Mac.

## a. The strip at the top

**SURE**
- Only in the installed app: "**`frame: false`, `transparent` or `alwaysOnTop`** ... reject `ENOTSUP` while the app is not installed."
- Window options: "`transparent` needs `frame: false`; `alwaysOnTop` not with a hidden title bar (use `frame: false`)"; "`frame: false`,
  `transparent` and `alwaysOnTop` need the `"overlay"` permission. **Sizes are kept inside the screen.**"
- Dragging: "`0` with `frame: false` to have no strip"; the page marks drag areas with `app-region: drag`.
- A changed option set rebuilds and reloads the window: "always pass the same options or the page reloads forever."
- Position: `place` takes only corners or `"center"`. Top centre = `screen.getAllDisplays()` (`bounds`, `workArea`, `internal`) then
  `window.setBounds({x, y})`.
- Permissions: the five are `"notifications" | "shortcuts" | "overlay" | "menu-bar" | "full-access"`, listed in a
  `claude-artifacts-manifest` tag. What each opens: `overlay` = the floating window, all workspaces, screen sizes; `shortcuts` =
  `globalShortcut.register` (two modifiers + a key); `notifications` = `notification.show` (300 characters); `menu-bar` = `tray.set`;
  `full-access` = files, programs, terminal.
- How often he must allow: "An Allow lasts until a newer published version of the artifact loads ... and its next call that needs it
  asks again; a "Don't allow" is kept for every version". So **every update asks again**. Never press "Don't allow" by mistake
  (undo: `permissions.manage()` behind a button).
- Full-screen apps and other desktops: `setVisibleOnAllWorkspaces(visible, {visibleOnFullScreen})` exists (needs `overlay`).
  `hide()` "May do nothing and still resolve, for example in full screen".
- Window closed: "Processes, shortcuts and the menu bar item end when the window closes or the page reloads. **On macOS, while the app
  runs from its tile and has a menu bar item, closing its window only hides it.**" Quit ends all of it. Cloud agents keep running.
- Needs internet and sign-in (article: "You need to be online and signed in to Claude to open an app").
- Beta, all plans: "rolling out in beta on all plans".

**Starting at login:** no call for it in `desktop.d.ts`. The route is macOS itself: System Settings > General > Login Items > add the
app. **MAC** (third-party reports say installed apps sit in an Applications folder named "Claude Apps"; not from Anthropic).

**MAC** (the types do not say)
1. Can it touch the notch, or does macOS push it under the menu bar? ("Sizes are kept inside the screen" suggests **under the menu bar
   is likely**; nothing can draw inside the notch itself.)
2. Does it really stay above a full-screen app? Above the menu bar in full screen?
3. Second screen: where it lands, and does it stay when a screen is unplugged.
4. Does the installed app reopen at login on its own position.

## b. Three agents that do real work

### Direct control of Claude Code sessions: NOT offered (SURE)
Connector capability text: "If Claude Code Remote's tools are listed to you: declare the connector by that exact name, and know that a
page gets fewer of its tools than you do. **Most viewers' pages get at most create_trigger, delete_trigger, fire_trigger,
list_environments, list_triggers and update_trigger**, a few also cancel_trigger_run and duplicate_trigger, **and no page gets
create_session or send_message. No setting of the viewer's or their organization's adds to them.**" (It names no `get_session` or
`list_events` either.) This sentence is in the capability's overview, not in `mcp.d.ts`, and not in the public docs.

### Routes, ranked by how sure and how much he can hand over

| # | Route | How sure | Hand-over | He must allow |
|---|---|---|---|---|
| 1 | **Page fires a scheduled task** (one per agent), agent writes back to the page's `db` | good, **needs one test** | everything a cloud session can do, laptop closed | the connector once per tool; no computer access |
| 2 | Full access: the `claude` command on his Mac (`claude --cloud`, or local `claude -p`) | medium: needs Claude Code installed and signed in on the Mac | most; local runs stop when the Mac sleeps | full computer access, re-asked every version |
| 3 | `sample` with page tools (the agent lives in the page) | high | little: quick questions; stops with the window | Claude use once |
| 4 | Link to https://claude.ai/code (or the task's session) | certain | nothing automatic; he types there | nothing |

**Route 1 in detail**
- Page: `callTool("Claude Code Remote","fire_trigger",{trigger_id, text})`. Tool description: "Fire a scheduled task immediately ...
  Optionally include a text message that is appended as an extra user turn".
- Docs differ: "The `text` value ... arrives wrapped in a `<routine-fire-payload>` block that labels it as **untrusted data** ... a
  routine's saved prompt must opt in to acting on fire text" (said of the API and Run now). So each agent's saved prompt MUST say:
  "the payload block is the owner's job; do it within these limits".
- Which session: (A) **fresh session per job** (small context, cheap; `list_triggers` gives `last_run {status, fired_at, finished_at,
  session_id}`), or (B) one **bound long-lived session** (`persistent_session_id`; remembers, but `last_run` only "records that the
  wake was delivered", and every message re-reads the whole history). **Recommend A**, with a short memory note per agent in `db`.
- Done / needs him: the agent writes `agents/<name>` in the page's database `{job, state: working|done|needs_you|failed, text, at}`
  with `db_write`; the page listens with `onSnapshot` (live), lights the lamp, sends a notification. No answer in N minutes = amber
  "open the session" (backup: `last_run`).
- A run can stop on a permission prompt: "A run can still stop and wait for you to answer a permission prompt". Runs start "in auto mode".
- Limits: "Run now, API fires ... 30 per hour" per task. Scheduled tasks are "in research preview".
- Create the three tasks on claude.ai/code/routines (there you pick repo, model, connectors). "**All of your connected connectors are
  included by default**": remove ALL of them.
- **MAC / test:** does HIS page get `fire_trigger` ("most viewers"); does a fired session have `db_write` for this page; how long from
  Send to first answer; does fire work on a task made on the web with no schedule (web form wants a trigger: use one far-off one-off
  run or an API trigger); is `pc` checked out (the repo's default branch is `main`, so the prompt must fetch `pc`).

**Route 2:** `childProcess.exec` / `spawn` need `"full-access"` ("The dialog warns that the app can run programs and change files").
Allowed only on his own artifact. Docs: `claude --cloud "..."` "creates a new cloud session"; `claude -p "msg" --cloud <session-id>`
"queues the message into the session and exits without waiting for a reply" (so answers still come back through `db`). Local
`claude -p --resume` returns the answer to the page when the process ends, so "done" is certain. MAC: a Mac app has a short PATH, so
call `claude` by its full path; `--cloud` without a terminal window is untested.

**Route 3:** `sample` is "memory-less", "there is no system prompt the page controls", "The platform allows a handful of rounds", tool
results "at most 32 KB", prompt "at most 256 KiB". With full access its page tools could read the repo on the Mac.

## c. Voice

**In (dictation capability): will NOT work in the strip (SURE).** "`null` means this view cannot take dictation (... **any Claude desktop
window but the main one**, ...)". An installed app is not the main window. A transparent window also gets no microphone ("none of them
in a transparent window"). **Use the Mac's own dictation** in the text field (System Settings > Keyboard > Dictation): free, no code.
(Elsewhere the capability gives live words, "one listening session lasts at most 60 minutes".)

**Out (tts):** `speak(text)` "up to 2,000 characters", voices buttery / airy / glassy / rounded, rate 0.7 to 1.5, works "once the viewer
has clicked or typed in the page", has an hourly allowance (`rate_limited`). `null` in "the desktop app's pop-out windows, older desktop
builds". **MAC:** whether an installed app speaks. Fallback with full access only: the Mac's `say` command.

## d. What it costs

**SURE**
- No new paid service. Cloud sessions count "toward your plan's usage limits ... there's no separate charge for the cloud VM".
  Scheduled tasks "draw down subscription usage the same way interactive sessions do". The app's own Claude calls "count toward your
  plan's usage limits". Over the limit without usage credits, "additional runs are rejected until your usage window resets".
  **Leave usage credits OFF** so it can never bill money.
- Free of Claude usage: the window, menu bar, lamps, `db`, reading a task list, Mac dictation.

**Estimates, not measured** (no page says what one job takes of a plan; official figure is only "around $13 per developer per active
day" in enterprise API money):

| Job | Rough tokens read + written (mostly cached) |
|---|---|
| a fresh session before any work (this repo's rules, tools, skills) | 40k-80k |
| status question (run one script, answer) | 0.1M-0.3M |
| a draft (pitch, proposal, call list) | 0.3M-1M |
| a build with tests | 2M-10M+ |

First day: read claude.ai/settings/usage before and after one job of each kind.

**Keeping it lean**
- Start an agent only when he presses Send; nothing scheduled, no keep-warm.
- Fresh session per job; memory = 10 lines in `db`. STATE.md is 263 KB: agents read `head -40` only, never the whole file.
- Sonnet for status and drafts (set on the task, or `update_trigger` `model`), Opus only for Builder jobs he marks "hard".
- One job per agent at a time (the Send button greys out). Answers under 1,200 characters.
- `sample` (`modelTier:"quick"`) only to sort which agent a sentence belongs to, or not at all: three buttons cost nothing.

## e. Dangers, and how each is shut

| Danger | Shut by | How strong |
|---|---|---|
| Agent sends an email, text, calendar entry | task has **zero connectors**; rules | strong for connectors; check call / text plugins in the first run |
| Agent spends money | no payment connector; usage credits off | strong |
| Agent trades / arms / sizes | no route to NinjaTrader from the cloud, **but** an agent that can push `pc` can change code, `trading_off.json` or send a PC command (the PC updates itself from `pc`) | **rules only: the biggest hole** |
| Agent deletes | rules; work only on `night-mac-*` branches | rules only |
| Web text steers an agent | prompt: fetched text is data; no connectors; no secrets in the environment; page shows answers with `textContent`, links only `https://`, opens nothing by itself | medium |
| Page text steers the Mac | **no `full-access` in version 1** | strong |
| Private data in the public repo (`private: false`) | private answers go to `db` only; no commit of leads, contacts, account ids, email | rules only |
| Someone else presses Send | never share the artifact; connector calls use the viewer's own account anyway | strong |

Extra locks to decide on tomorrow: (1) Guard and Sales never push at all; only Builder pushes, only `night-mac-*`; he says "ship it" to
Claude in the normal chat. (2) A repo hook that refuses `git push ... pc` in Mac-crew sessions (product change, not made). (3) GitHub
branch rule on `pc`: docs say "a rule that access can bypass doesn't block a run's push", and it would also block normal shipping, so
it is not recommended yet. A cloud run's words count as a stored prompt, not approval: "can't act as approval or consent for actions".

## Where docs and types differ
1. **Sessions from a page:** only the capability overview says which Claude Code Remote tools a page gets; public artifact docs say a
   page can call "MCP connectors" and list no such limit.
2. **Desktop apps:** `desktop.d.ts` and the claude.com article describe them; code.claude.com/docs/en/artifacts does not mention them.
3. **Fire text:** the tool says "an extra user turn"; the docs say wrapped and labelled untrusted. Follow the docs.
4. **Web search in `sample`:** the capability text offers `webSearch`; the types "still say Claude cannot browse". It also fails on a
   page that asks for full access.
5. **Full access:** article: apps you made "or ... your organization"; types add that one written by an outsider loses it.
