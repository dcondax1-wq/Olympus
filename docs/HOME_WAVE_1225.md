# Home wave 12-25: Home and every dashboard's home screen (the brief)

Owner 2026-12-25 ~08:50 ET: "Now start working on the home screens, everything currently looks pretty mid. So brainstorm with some help
and fix every Home Screen dashboard, and main Home Screen we have. Give me some new things that could help us. Or make everything look
better. Maybe some features." Minutes before, about the new films: "I love those new dashboard intros" and "go with the pink one".

You are one lane. Read CLAUDE.md first (its hard rules win over this brief), then this file, then load the
`designfit-craft:designfit-craft` skill. Do not ask questions: make the call and list your calls in the report.

## Why it looks mid (the lead's read of all eight screens at 402 x 874)
1. **The film is ten times better than the page it opens.** A ray-traced world ends, then a flat list of outlined boxes appears.
2. **Eight screens, five design languages** (muddy gradient cards, purple outlines, light grey cards, an ice HUD, glowing pills).
3. **Boxes in boxes and empty states.** "$0", "0 bills", "None", "Not set", "No shifts yet" stacked in outlined cards; captions explain captions.
4. **No hero.** Every row has the same weight. The same "PC off today" pill sits above the message on six of eight screens.
5. **Nothing to do.** Few screens say the one thing worth doing now, and none lets him do it in one tap.

## The idea: the film does not end, it becomes the page
The last picture of each film IS the top of its page, still alive, with his real numbers in it. Film ends -> 0.5 s fade -> the same world,
same light, same camera, now carrying today's data. Below it: one next thing, then two or three sections, the rest folded.

## The kit (branch `night-1225-homes`, already there): `renaissance/hs.css` + `hs.js`
- `<html data-hs="<area>">`, `<main class="hs">`; parts: `.hs-hero` (`.hs-view`, `.hs-top`, `.hs-say` with `.hs-k` / `.hs-num` or `.hs-line` /
  `.hs-sub`), `.hs-next`, `.hs-sec` + `.hs-h` + `.hs-row`, `.hs-tiles`, `.hs-chips`, `.hs-btn`, `.hs-fold`, `.hs-quiet`.
- `HS.view(el, {still, loop, draw})`: a sharp still first, then a seamless muted loop (mp4) and / or your live canvas over it.
- Use it as it is. Do not edit it: ask the captain (one line, why). Area rules go into the page's own css under `html[data-hs="<area>"]`.
- Hero pictures: render them with OUR renderer (`tools/films/intros`, `tools/films/ascent`; read both READMEs; 4 CPUs, start early, use
  drafts). Target per hero: still webp 1206 px wide under 250 KB; loop 6 to 10 s, 1080 px wide, 30 or 60 fps, H.264, no sound, first frame =
  last frame, under 3.5 MB. The loop must continue the film's LAST picture (`renaissance/assets/olympus-intro-tab-<x>.mp4`). Anything that
  carries data is drawn live over it (canvas or WebGL), never baked in. Files: `renaissance/assets/hs-<area>-*.{webp,mp4}`.
  A picture is only a win if it is as good as the film: no blocky compression, no banding, no visible loop seam. Look at it at 3x.

## Rules on top of CLAUDE.md
- **One screen = one message.** First screen: hero, one number or sentence, one next thing. No outlined boxes, no second hero, no pill above the message.
- **Never drop a link, number, data binding, id, `data-` attribute or test hook**: move it (a section, a fold). Every page he can reach today stays reachable.
- **Empty states are invitations.** One line and one button that starts it. Never a wall of zeros. A section with nothing in it folds into one row.
- **Real data only**, each with its age when it is old. The bot is STOPPED until Mon 12-28 and trading is paused to Tue 01-05 (his choice): a
  stopped bot's post carries PRACTICE money; use `pc_feed.js` / `ren-live.js`, which already turn it into the last real report. Never read the raw post.
- Light and dark both finished (dark is the main one). Text 13 px or larger, taps 44 px or larger, contrast 4.5:1, also over the picture.
- No gold, no Greek theme, no serif, no purple page backgrounds (black). No "tap to skip", no shake, no beat. Entrances once per app open (`once.js`).
- 60 fps on an iPhone 16 Pro, usable under 1.5 s, first picture under 0.6 s; at most one video and one canvas alive at a time.
- No bot code (`engine/`, `server.py`, `live_model*.json`, `data/`). No page tells him to arm, type the live phrase, name START_BOT, change
  sizing or place an order. The repo and the site are PUBLIC: no names, emails, account ids, personal money. Personal data stays on his phone.
- No library from a CDN, no paid service. `sw.js`, `tools/build_web_dashboard.py`, `jarvis/apps.js`, the `olympus.js` APPS table: lead only.

## Lanes (paths under `tools/web_public/renaissance/`; edit ONLY your files, plus their tests)
| lane | owns | hero | new things to build (better ideas welcome, h-ideas sends more) |
|---|---|---|---|
| h-home-a | NEW `home-a.html/css/js` | **Summit**: the pink film's last picture (mountain, two rings, aurora), alive | "Today" as one sentence over it, then the seven places as picture tiles, each a living crop of its own film with its ONE real fact |
| h-home-b | NEW `home-b.html/css/js` | **Worlds**: seven full-screen worlds, swipe sideways like Apple Weather | each world = its film's last picture + one number + one action; a small row of dots; pull up = every page inside |
| h-home-c | NEW `home-c.html/css/js` | **Day line**: the next 24 hours as one glowing path through the summit scene | what is on it: market open / close, big news, keep-alive last day, his planner blocks and bills; drag to look ahead; the places below as a compact dock |
| h-trading | `trading.html` + its own css / js | the black glass field; NQ's real last session is the ridge of light | drag along the ridge = time, price, points; "Keep the accounts alive" countdown (last trade day per account from the 7-day clocks); each account as one line between its floor and its goal, in $ |
| h-data | `data.html/js/css` (not `dataroom/`, `hubs/`) | the threads of real sessions; today's thread is the bright one | "What changed since you last looked" (3 lines at most); hubs as picture tiles; touch a thread = that day |
| h-jarvis | `more.html` + its own css / js | the rings and the glass core; they react to his voice and to an answer | "Brief me": a 20-second spoken brief from today's real files with captions; three questions made from what is true right now; tools and settings folded |
| h-planner | `planner.html`, `planner.js` + css it alone uses | the dawn horizon with its 24 hour marks: the sun stands at the time it is now | drag a mark = plan that hour; the next free block and one tap to fill it; top 3 for today; dark mode finished |
| h-money | `money.html/js` + css it alone uses | the coin; a ring of light round it = how much of the first payout is earned | drag "$ a week" = the date the first payout could come, with the honest odds beside it; bills and real cash in one row each |
| h-agency | `agency.html`, `agencybot.js/css` | NEW world: a street at night, one shop window lights up per lead looked at; also a 4.5 s film that ends on it (preview only) | leads as a swipe deck (skip / approve) one at a time; "ready to send" checklist; the three demo sites as large pictures |
| h-personal | `personal.html/js/css` | NEW world: his week as seven glass columns that fill with light; also a 4.5 s film that ends on it (preview only) | ONE smart box ("rent 1450 the 1st", "work fri 9-5") that files itself; the next thing with a countdown; the rest folded |
| h-ideas | `research/design/home-1225/IDEAS.md` only | - | see below |
| h-captain | the merge branch `night-1225-homes` | - | see below |

Look at your page's real screens first (dark and light, 402 x 874 at 2x, `?intro=0`), then sketch THREE different layouts in words or quick
HTML, pick the strongest, say why in one line each. Home lanes: the current Home is `home.html` + `wallet.js/css`: read its data code, do not edit it;
each version is a complete Home (search, chart, Spider Picks, the bot light, every page, the film via forge.js) ready to replace it.

**h-ideas** (first 30 minutes matter): study how the best phone home screens do it (Apple Weather, Copilot Money, Robinhood, Flighty, Oura, Linear,
Things, Arc Search, trading apps; what they show first, what they let you do, how they reward a return), read our pages and data files, then
write at most 15 ideas ranked by "helps him make or keep money, or saves him a tap every day", each with the exact data file it would use, what
it costs to build, and which lane it fits. Mark what our data cannot support. Send the top three per lane to that lane as soon as you have them.
Then test the drafts as a first-time user on each page: what is the first thing you see, what would you tap, what confuses you; send it.

**h-captain**: merge every finished lane into `night-1225-homes` (never rebase, never force), fix clashes, keep one look (same top line, same
spacing, same rows, same tone of words), run the touched tests + `python tests/smoke.py`, `tests.test_no_gold`, `tests.test_no_greek_theme`,
`tests.test_theme_switch`, `tests.test_rooms_map`, `tests.test_dash_intros`, `tests.test_open_film`, `tests.test_no_blitz_public`, `tests.test_stopped_truth`,
`tools/button_robot.py`, `tools/speed_robot.py`. Do NOT touch `pc`, do NOT publish: the owner sees a preview first. Make
`research/design/home-1225/preview/`: before / after pictures of every screen (dark, 402 x 874 at 2x, plus light for a few) and a 6 to 8 s
screen recording per page (film end -> page -> scroll -> its new feature). Report to the lead session.

## Times (ET, Fri 12-25)
First pictures of your hero + layout to the captain by 10:45. Finished lanes pushed by 13:00. Captain's preview to the lead by 14:00.
Not finished = say what is done, push that, never fake it.

## Branches and reports
Start from `night-1225-homes`. Your branch: `night-1225-<lane>`. Commit as `git -c user.name="Claude" -c user.email="noreply@anthropic.com"` with the trailers your
own session gives you. Push early and often to your own branch. Report to the captain (session id in your first message) in ten lines: what changed,
what you tested, what is not done, the exact lead-only lines you need. The captain reports to the lead. Nobody messages the owner.
