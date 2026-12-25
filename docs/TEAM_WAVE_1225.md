# Team wave 12-25: every dashboard, every button (the brief)

Owner 2026-12-24 ~19:00 ET: "launch a giant team on every aspect of Olympus. Every dashboard all buttons all dashboard aspects,
features, intros, effects." And earlier the same night: "Improve improve improve", and 12-23: "Everything needs to be more simple".

You are one lane. Read CLAUDE.md first (its hard rules win over this brief), then this file. Load the
`designfit-craft:designfit-craft` skill before changing a screen. Do not ask questions: make the call, list your calls in the report.

## The goal: fewer things, made at film quality
1. **Every button works.** Every tap does what its label says, answers within 100 ms (press state), and nothing is dead, doubled or lost.
2. **One clear thing first** on every screen; two or three supporting things; the rest folded away. Never add a page. Never drop a
   number, a data binding, a link or a test hook (ids, data- attributes): reorganize, do not delete.
3. **One signature effect per dashboard, done properly**, in place of several small ones: real depth, light and material, driven by
   the page's own real data, 60 fps on an iPhone 16 Pro. Remove the weaker effects around it. Nothing moves behind text.
4. **Real states.** The bot and the PC are off until Mon 12-28 by the owner's choice and trading is paused to Tue 01-05: every page must
   look finished and calm in that state (no red alarm, no empty box, no endless spinner, no stale number shown as live).

## Hard rules (beyond CLAUDE.md)
- No bot code: never touch `engine/`, `server.py`, `live_model*.json`, `data/` or a sizing / strategy file. Never arm, place an order or
  send a PC command. No page may tell the owner to arm, type the live phrase, change sizing or place an order.
- The repo and the site are PUBLIC: no owner name, email, account ids, personal money details or raw feed data in code, commits or
  screenshots. Never name the hidden paper bot (say "the paper scalper"). Never invent numbers or results: real data or an honest empty state.
- Look: no gold, no Greek theme, no serif, no purple page backgrounds (black; purple only as line, glow, accent; trading accent ice blue).
  Each area keeps its CURRENT theme. Light / dark button on every page. Text 13 px or larger, taps 44 px or larger, contrast 4.5:1.
- Animations play ONE time per app open (`renaissance/once.js`), no shake, no pulse on a beat, no "tap to skip" words. Reduced motion: a short fade.
- No new libraries from a CDN, no paid service, no `sw.js`, `tools/build_web_dashboard.py`, `jarvis/apps.js` or `olympus.js` APPS edits
  (lead only: list the exact line you need in the report).

## Lanes (paths under `tools/web_public/`; you may edit ONLY your files, a page's own js / css goes with the page)
| lane | owns | signature idea to start from (better ideas welcome) |
|---|---|---|
| t-home | root `index.html`, `deckcore.js`, `renaissance/deck.js`, `home*.js/css`, `today.html`, `settings/`, `obsidian.css`, `rooms.js` | the card stack as real glass with depth and light; one-tap "what matters now" line |
| t-trading | `renaissance/trading.html`, `trading-hud.css`, `chart.js`, `activity.html`, `nq/index.html` + `nqdesk*`, `base.css`, `twowords.*`, `hud.*` | the NQ price as one living line of light, calm when the market is closed |
| t-bots | `renaissance/bots*`, `botlight.js`, `nq/brains*`, `nq/live*`, `nq/alerts*`, `nq/pchealth*`, `pc/`, `kalshi/` pages | each bot's decision as a path that lights up rule by rule |
| t-terminal | `nq/terminal*`, `nq/flow3d.js`, `nq/replay*`, `nq/trainer*` | replay a real session with the 3D flow; every chart tool works by touch |
| t-accounts | `renaissance/mffu*`, `galaxy.css`, `hq*`, `nq/accounts*`, `nq/payouts*`, `nq/week*`, `journal/`, `research/` pages | each account as a gauge between its floor and its goal, in $ |
| t-money | `renaissance/money*`, `fincore.js`, `wallet.*`, `portfolio*`, `pfcard.*`, `ledger/`, `business/` pages | the road from today to the first payout, one line, real $ |
| t-dataroom | `renaissance/data.html/js/css`, `dataroom/`, `dataroom.html`, `nq/market*`, `nq/orderflow*`, `graph*`, `brainview*` | the Data room at full quality, no stutter between scenes |
| t-hubs-a | `renaissance/hubs/` terrain, vol, calendar, brain, liquidity + files only they use | one hero 3D view per hub, sharp at 3x |
| t-hubs-b | `renaissance/hubs/` gamma, twins, scout, earnings, rates + files only they use; hub files shared by all ten | same; scout stays calm |
| t-jarvis | `renaissance/more.html`, `night.html`, `jarvis/` (not `apps.js`, `sw.js`), `widget/`, root ZEUS files | JARVIS's core reacts to his voice; answers land in one card |
| t-planner | `renaissance/planner*`, `wc*`, `plan*.js/css` | the day as one ribbon he can drag |
| t-agency | `renaissance/agency*`, `agency/`, `modern.css` | demo sites that make a shop owner say wow |
| t-personal | `renaissance/personal*`, `google-setup.html`, `ob2*` | next shift and next bill first, one-tap add |
| t-buttons | NEW `tools/button_robot.py`, `tests/test_button_robot.py`, `research/design/team-1225/buttons/` only | see below |
| t-intros | `renaissance/intro.js`, `once.js`, `intros/` (NOT `forge.js` or the app-open film: the lead has it) | see below |
| t-feel | `renaissance/depth.js`, `chrome.*`, `fullscreen.js`, `pulse.*`, `theme.js`, `skin/`, `polish.*`, root `fx*.js`, `olympus/*.js` helpers (not APPS) | press, sheet, page-to-page and back motion that feels like a native iPhone app |
| t-speed | NEW `tools/speed_robot.py`, `tests/test_speed_robot.py`, `research/design/team-1225/speed/` only | see below |
| x-blind, x-team | `research/quant/<lane>/` only | see below |
| t-captain | the merge branch `night-1225-all` | see below |

**t-buttons.** In the first 30 minutes build a robot (Playwright, iPhone 16 Pro size, touch): it opens every page in `rooms.js` and every
page those link to, finds everything that can be tapped (links, buttons, tabs, switches, cards with a click handler, sheets, close
buttons), taps each from a fresh state and records what happened: moved to a page (exists? right one?), opened / changed something, or
NOTHING, plus console errors, 404s, and taps under 44 px or covered by another element. Run pages in parallel, whole run under 6
minutes. Commit it, then write the dead / broken list per owner lane to `buttons/BROKEN.md` and send it to the captain as soon as it exists;
the captain forwards each part to its lane. Rerun on `night-1225-all` at the end: the target is zero dead buttons.
**t-speed.** Same idea for speed: per page first paint, time until it can be used, bytes, long tasks, and frames per second during load, scroll
and its main effect at 4x CPU slowdown; a budget (usable under 2 s, no long task over 200 ms, 55+ fps) and the worst 10 with the exact cause and fix.
**t-intros.** The owner is strict here: smooth, no repeats, no account names or balances, no words to skip, no gold, no light edges, fills an
iPhone 16 Pro. Branch `night-1225-film` holds the lead's own film renderer (`tools/films/ascent/README.md`). Make NEW dashboard intros at
that level (Trading, Data, JARVIS, Planner, Money; 3 to 5 s each, each its own idea, H.264 1080x2348 60 fps, under 5 MB each). They are
PREVIEWS: put them in `research/design/team-1225/intros/`, do NOT wire them into the pages. The owner sees them before anything goes live.
In the live files fix only bugs (an intro that replays, stutters, or shows an edge).
**x-blind (research, no live change).** Question: can Claude read an NQ chart better than chance? Pre-register first (commit PREREG.md before any
run). 240 random RTH days 2021-10 to 2026-10 from the futures bars in `data/`, made anonymous: no dates, prices rescaled, half of them mirrored
upside down (so memory of the real market cannot help). A reader sees 3 days of context plus today to 10:00 ET and answers long / short / skip,
entry, stop, target. Grade on the real next bars with costs, 1 MNQ and in R, against the same number of random entries and a plain
opening-range rule. At most 12 reader subagents, 20 days each, and they never see the answer file. Report hit rate, R per trade, p value, honestly.
**x-team (research, no live change).** Question: five accounts take the same trade, so they win and lose together. Using the bot's own size
functions (`research/foundry/s-size-live/evals.py`), ATLAS trades only (LIT is off), 2026 and 2021-25: what are the odds of at least one
January payout or pass, the average $ and the chance to lose 2+ accounts when (a) all trade together as now, (b) the accounts take turns,
(c) the weakest account sits out below a room level? Check MFFU's written rules in `docs/ACCOUNT_RULES.md` for each. Pick on 2026 H1, check
on H2 and 2021-25. End with one yes / no card text for the owner in $.
**t-captain.** You merge, you do not design. Create `night-1225-all` from `pc`. As each lane reports, fetch and merge its branch (keep both sides),
run `python tools/bump_versions.py --apply --base origin/pc`, `python -X utf8 tools/site_checks.py`, `python tests/smoke.py` and the touched
areas (`python tests/run_area.py <area> --changed origin/pc`); send a lane its own breakage back with the exact error. Forward t-buttons' and t-speed's
lists to the owning lanes (find them with list_sessions, tag `team-1225`). Open every changed page yourself at 390x844, dark and light, before
you accept it: reject anything congested, off-theme, slower or with invented data. Finish with one report to the lead: commit, what
changed per dashboard in one line, tests, the exact lines the lead must wire, and what you rejected and why.

## How to work
1. Look first: every page of yours at iPhone size (Chromium + Playwright are installed), dark and light, and tap everything. Write the 5 worst things.
2. Fix the worst first. Finish pages one by one; a half-done idea is removed, not shipped.
3. Checks before you push: `python tools/bump_versions.py --apply --base origin/pc` then `--check --base origin/pc`; `python -X utf8 tools/site_checks.py`;
   `python tests/smoke.py`; `python tests/run_area.py <area> --changed origin/pc`. Never run test_win_scripts.
   `git checkout -- docs/shots data tools/web_hub_snapshot.json` before a commit.
4. At most 8 before / after pictures (webp, 390 wide) in `research/design/team-1225/<lane>/`.
5. Commit and push ONLY to `night-1225-<lane>`. First working push by 20:45 ET, final by 21:45 ET tonight.
6. Report with send_message to the captain (session id in your first message), at most 15 lines: branch + commit, page by page before -> after,
   tests, wiring needed, what you left out. Then answer the captain if something comes back.
