# The Planner (Weekly Command look): the UI contract for every Planner module

Owner directive 2026-12-14 ("Executive Monochrome", references 01-05); **reorganised night 2026-12-17** (owner: "more organized ... not too
techy or too dark ... fonts that look professional ... everything very easily read and accessible"). Helper A owns the shell (planner.html,
planner.js), the store and builders (planui.js), the pure core (plancore.js), the design system (wc.css), Week (wcweek.js) and Today / Day
blocks (wcday.js). Helper B owns Later (wctasks.js), Goals (wcgoals.js), More and its departments (wcmore.js, wccore.js, wcdepts.css) and the
older department views (plancal.js, plangoal.js, planlife.js).

## The structure (night 12-17): what a busy owner reads in 3 seconds

| Nav | Route | Module | What is on it, top to bottom |
|---|---|---|---|
| **Today** (landing; no hash = Today) | `#daily` | wcday.js `renderDaily` | day switcher (neighbour days named) · **Next up** (`#wcNext`, one compact card: on now / next + how soon) · **Your day** (`#wcSched`: the ribbon, wcribbon.js; Plan my day, Re-plan missed, Block view; the bots fold under it) · **Focus** (`#wcFocus`) · **Top 3 must-dos** (`#wcTop3`; a task is never suggested twice on the page) · **Tasks** (`#wcChecklist`, the last, with the Later row) |
| (Today's block view) | `#daily/focus` | wcday.js | "Day blocks": blocks, priority tasks, habits today, focus metrics, next block; back link to Today |
| **Week** | `#weekly` | wcweek.js `renderWeekly` | week switcher · 7-day strip · **Events** of the selected day (`#wcAppts`, Open day) · **Priorities** (`#wcPrios`) · **Weekly goals** (`#wcGoals`) · **Tasks** due (`#wcTasks`) · **Deadlines** (`#wcDeadlines`) · folded **Review the week** (`#wcReviewFold`: `#wcHabits` `#wcWins` `#wcWaiting` `#wcReview`) |
| **Goals** | `#goals` | wcgoals.js `renderGoals` | reference 05 overview, projects, goals, roadmap, archive |
| **Later** | `#tasks` | wctasks.js `renderTasks` | the backlog: Upcoming · Inbox · Waiting · Someday · Done (today's tasks are on Today) |
| **More** | `#more`, `#more/<id>` | wcmore.js | the 12 departments |

**Wave 12-26, simpler, not fuller** (this wins over older lines below). `slot(name)` places on Today (top, mid, end), Week (top, end), Goals (top, end),
Later (top) and More (top) hold the `plx/` parts; an empty place is 0 px and a redraw keeps its node. `#x/<id>` is a part's own page (title, back link, no
second line, no saved note, no bot light). `TAKES` / `part()` in planner.js: Focus, Habits and Reviews open their part while it is on, the older screen
when it is off. Today: ideas under the focus, and tasks the card or the ribbon already shows, wait behind one line. Week: one Tasks panel (five rows, then
"N more") with `#wcDeadlines` in it for deadlines that are not tasks. **Add and Undo** stand in the header row; while the page is scrolled they stand at
the right end of the bar on top, never over a row. `jar()` in planner.js moves the JARVIS button off words, or hides it. Keep Today under 2500 px and Week
under 1900 px at 402 wide (`tests/test_w26_p_cap.py`).

The Add button (`#wcAdd`, class `.wc-fab`) is the quick create: in the header row beside Search, and in the bar on top while scrolled (12-26; before: bottom right). Search stays in
the header, with the light / dark button beside it (top right: theme.js puts its sun / moon `#thm-btn` in the `.wc-acts` slot `[data-theme-slot]`). Titles are plain: Today / Tomorrow / a weekday, This week / Next week / Week of ..., Later, Goals, More; the line under the title is
the date or the range.

## Imports (exact URLs: a different ?v makes a second copy of the store)

```js
import * as C from './plancore.js?v=3';
import { A, h, clear, now, save, commit, snap, sheet, closeSheet, closeAll, repaintSheet, toast, icon, ico, btn, field, select,
  taskRow, taskList, openTask, toggleDone, quickAdd, wcPanel, wcCheck, wcNum, wcBar, wcProg, wcChip, wcMeta, wcBtn, wcEmpty, wcMore,
  wcTabs, wcStrip, textSheet, CAT_ICON, catColor, whereOf } from './planui.js?v=3';
```
Never bump these tags by hand (the lead's tools/bump_versions.py bumps every reference together). New files start at `?v=1`.

## What the shell calls

| Route | Module | Export |
|---|---|---|
| `#daily`, `#daily/focus` | `wcday.js?v=2` | `renderDaily(root)` |
| `#weekly` | `wcweek.js?v=2` | `renderWeekly(root)` |
| `#tasks` (Later) | `wctasks.js?v=1` | `renderTasks(root)` |
| `#goals` | `wcgoals.js?v=1` | `renderGoals(root)` |
| `#more` | `wcmore.js?v=1` | `renderMore(root)` (the department grid) |
| `#more/<id>` | `wcmore.js?v=1` | `DEPTS[id](root)` |

Department ids: `calendar projects focus habits finance notes decisions reviews opportunities analytics growth settings`.
`root` is an empty `<div id="view">`; the shell has already drawn the header ("Tasks", "Goals", "More" or the department's
name from `DEPT_TITLES` below) and the planner nav. A module that is missing or throws gets a clean placeholder; errors
are logged, the page keeps working. When `DEPTS[id]` is missing, the older views draw instead (calendar = plancal
`renderCal`, projects = plangoal `renderProjects`, focus / habits / reviews = planlife, settings = the shell's own), so no
department is ever blank while wcmore.js is being built. The department nav is plain `<a>` links (no `<ul><li>`): the
site's 6-tab bar stays the page's only list bar and the only bottom bar. Rows (`.wc-row`) are 48 px tall everywhere (the 32 px density of
12-14 is retired for readability; `.wc-dense` is still set on `#view` for Today / Week but changes nothing). Re-render happens through `A.render()` (after `commit()`), so render functions must be
pure "draw from A" functions. The shell's header title per department comes from `export const DEPT_TITLES = { id: 'Title' }`
in wcmore.js if present (else the id capitalised), subtitle from `DEPT_SUBS` (optional).

## Shared state (planui.js `A`)

- `A.tasks` the one task list (ren.planner.tasks; Home, aether, jarvis read text / done / due / status / prio: keep that shape).
- `A.st` the plan (ren.planner.v2): events, goals, projects, habits, habitLog, focus, reviews, notes, filters, dayFocus, prefs,
  timer, migrated, **weeks, days, wins, waiting** (new, see plancore.js header). Always go through `C.norm*` when creating.
- `A.M` the live model (ren-live.js `ren:data`; null until it arrives), `A.econ` (nq/news_week.json), `A.fin` (Money savings
  goals), `A.paid` (real payouts $ or null).
- `A.route` ('daily' | 'weekly' | 'tasks' | 'goals' | 'more'), `A.sub` (the department id under More, or 'focus' for Focus Day),
  `A.day` (the day selected on Today / Week, 'YYYY-MM-DD').
- `A.go(route, params)`: `A.go('tasks')`, `A.go('more/habits')`, `A.go('daily', { day })`. Old names still work: today, cal, projects,
  focus (+ `{ task }`), habits, review, settings.
- `save()` writes the phone; `commit(msg, undo)` = save + re-render + toast; `snap()` returns an undo function.
- `save()` also publishes `planner.today.v1` (`publishToday()`, `C.TODAY_KEY`, built by `C.todaySummary(tasks, st, nowMs)`): New York's today for
  JARVIS (jarvis/data.js plannerDayOf, answers.js), the gate (gate.js), the hubs (hub/hub.js, olympus/hub-status.js), in the old planner/
  app's exact shape `{ v: 1, day, events: [{ title, start, end, allDay }] (weekdays: Entries open 02:00, Last entry 15:30, Bot flat 15:55,
  MFFU flat by 16:10 first; max 40), tasks: [{ title, due, done }] (today's + done today + open overdue; max 60), projects: [{ name, open,
  late }] (max 12), updated }`. Also written after load, on pagehide and when the day turns. Readers ignore it unless `day` is New York's today.
- Other writers (night 12-17): JARVIS's planner actions (jarvis/actions.js: goal = `setDayFocus`, task = `parseQuick` + `makeTask`, event =
  `normEvent`, note = a "Day note" in `st.notes`) write `ren.planner.tasks` / `ren.planner.v2` through this core (copying the old
  `planner.agora.v2` in once with `migrateAgora`, as `load()` does) and rebuild `planner.today.v1` with `todaySummary` from that new state; an
  unreadable store is never written. The shell reloads the store on a `storage` event and on a back-forward-cache restore (`pageshow` persisted),
  so an open or restored Weekly Command never saves a stale copy over theirs.

## Builders (planui.js) -> classes (wc.css)

| Builder | Makes |
|---|---|
| `wcPanel({ icon, title, q, go, goLabel, side, add, addLabel, cls, id })` | `section.wc-panel` + `.wc-ph` (icon, `h3 > span.tt + span.q` "(This Week)", side text/node, + add, chevron). One line: the `.q` drops whole when the column is narrow, the title ends in ... Append your body. |
| `wcCheck(on, label, onclick, { round, blue })` | `button.wc-check` (16 px box in a 44 x 44 button; `.on` black filled) |
| `wcNum(n, on, onclick?, label?, ok?)` | `.wc-num` badge (1 black `.on`, others light grey); a 44 px button with onclick |
| `wcBar(pct, label, tone)` | `.wc-bar > i` (tone '' blue, green, amber, red, black) |
| `wcProg(done, total, word, tone)` | "2 of 3 completed .... 67%" + bar (returns an array of nodes) |
| `wcChip(text, tone)` | `.wc-chip` (.blue .green .amber .red .black .line) |
| `wcBtn(label, onclick, cls, icon)` | `.wc-btn` black primary; cls `soft`, `ghost`, `danger`, `sm` |
| `wcEmpty(text, btnLabel, onclick)` | `.wc-empty`: honest text + its add button (looks finished) |
| `wcMore(label, onclick)` | the panel footer link "All tasks (12) ›" |
| `wcTabs([[v, l]], value, onpick)` | `.wc-tabs` (ref 05: selected black + thin blue underline) |
| `wcStrip(days7, sel, onpick, marks)` | `.wc-strip` 7-day strip (marks(day) -> { ev, dl: 'soon' or 'late' }) |
| `textSheet(title, [{ k, label, value, rows, max, type, options }], onsave)` | a simple form sheet |
| `ico(name, 'sm' or 'lg')` | `svg.wc-ico` |
| (wcweek.js) `dateBar(label, prev, next, back, words, names)` | `.wc-datebar` (`.named`: the arrows carry the neighbours' names; the label is read out only, `.vh`) |
| (plain markup) | `details.wc-fold > summary` (+ `.ft` b / span, `svg.chev`) `> .wc-fold-b` for a folded part; `details.wc-subfold` for "N more" / "Done (n)" inside a section |

Other classes: `.wc-row` (+ `.main .t .r .done`), `.wc-list`, `.wc-meta`, `.wc-grid2` (+ `.even`, child `.full`), `.wc-grid3`,
`.wc-col`, `.wc-stack`, `.wc-two`, `.wc-bul` (`.warn .next .check`), `.wc-appt` (+ `.cur` = on now), `.wc-dl`, `.wc-hab`, `.wc-seg`, `.wc-moregrid`,
`.wc-next` (Next up), `.wc-bots` (the bots' windows), `.wc-later` (Today's backlog row), `.wc-fab` (Add), `.vh` (read out only).

Icons (`icon(name)` / `ico(name)`): calendar calgrid calplus calcheck search target bullseye bolt checklist checkbox layers
trophy flag hourglass doc chart play note clock pin video people laptop dumbbell book leaf bed warn crosshair folder chev-l
chev-r chev-d plus more dots check circle checkcircle coffee fork plane info trash bulb scale trend grid briefcase refresh
coin timer pen sliders repeat link phone gear x back left right mic.

Tokens: TWO theme blocks at the top of wc.css hold every colour, the font and every size (swap the look there only; the plan.css names are
aliases of them): LIGHT, the base (`:root[data-theme] body.pl.wc, body.pl.wc`: colours, the font, every size), then its DARK twin
(`:root[data-theme="dark"] body.pl.wc`: the same names with night values, colours and shadows only; same specificity, so it stays AFTER the
light block). A new colour goes in BOTH blocks; component rules use the names, never a hex. Light colours: `--wc-bg #FAFAFA --wc-surface #FFF --wc-surface2 #F3F4F5 --wc-text #111 --wc-text2 #60656C --wc-black #101010
--wc-border #E1E3E6 --wc-hair --wc-track --wc-box`; the ONE accent `--wc-blue #326D98` (+ `--wc-blue-l` background, `--wc-blue-t` ink,
`--wc-on-blue`, `--wc-blue-line` the Next up outline, `--wc-blue-i` the accent icons); status only: `--wc-green --wc-amber --wc-red` with text
twins `-t` and light backgrounds `-l`; `--wc-done` a ticked box / done badge, `--wc-raise` the selected segment, `--wc-focus-ring` the keyboard focus ring;
`--thm-ink --thm-line --thm-bg --thm-focus` colour the theme button. Night only: `--wc-lift` / `--wc-edge` (the toast, the sheet's and a selected segment's edge); the few
night rules that are not tokens sit at the end of wc.css (toast, the black chip, deeper shadows, tick / habit rings, field outlines). Event categories: `var(--c-<cal>)`
for every `C.CALS` id (work business personal fitness trading appointments meetings focus research travel breaks sleep economic deadlines).
plan.css still loads first (its tokens point at the theme), so `.card .btn .seg .pills .f .f2` keep working.
planner.html loads theme.js first (in `<head>`, before any stylesheet: it sets `<html data-theme>` before the first paint; the page says
`data-theme-default="light"`), then base.css, plan.css, wc.css, then wcdepts.css (Later, Goals, More; no colour of its own).

## Sizes (night 12-17, replaces the 12-14 density)

Font `--wc-font` (Inter, the phone's sans as fallback; no serif). Type: `--wc-fs-page 28` (h1), `--wc-fs-sub 15`, `--wc-fs-range 18`,
`--wc-fs-panel 18` (section titles), `--wc-fs-row 16` (body: every row, task, event), `--wc-fs-meta 14` (second lines), `--wc-fs-small 13`
(chips, counts, nav labels), `--wc-fs-min 12` (the smallest text anywhere). Spacing `--wc-s1..s6` = 4 / 8 / 12 / 16 / 24 / 32; `--wc-pad 16`
(section padding), `--wc-gap 12`, `--wc-row 48`, `--wc-hit 44` (every tap), page gutter `--pad` 12. One column under 600 px (`.wc-grid2`,
`.wc-grid3`); names wrap, never cut off with "...". Every control is a real 44 px box; no invisible `::after` hit boxes (the shared AK.taps
check measures each control's own box).

## Rules

- Light by default, dark when the owner picks it (the sun / moon button, one choice for the whole app: theme.js, localStorage `ren.theme`;
  test hook `?theme=light|dark`). Both themes are the same design: only colours and shadows differ, never sizes, layout or content. Light: white
  and near-black dominate; dark: a near-black page, cards one step lifted, soft hairlines (never an invert). ONE accent (blue) = selected / next /
  progress; green = done; amber = soon; red only for real problems. Text AA (4.5:1) in both; at night the field, tick and progress lines are 3:1.
- Sizes come from the tokens above (page title 28, section 18, rows 16, second lines 14, nothing under 12), numbers tabular. No serif. AA contrast (4.5:1).
- Values from data go in with textContent (`h(..., { text })`), never innerHTML. Storage only through planui (`save()`).
  The one exception: wctasks.js and wcmore.js read and write `ren.planner.exec` themselves (and wcmore's Settings export /
  import / backup reads and writes the `ren.planner.*` keys), every access inside try/catch.
- No sample data. Every empty panel: `wcEmpty(...)` with its add button. Read-only real rows (A.M, A.econ, money) say their source.
- Never show account ids or the owner's name; never name the hidden bot.
- 390 px: no sideways scroll, every tap >= 44 px. One bottom bar only (the global one); the planner nav sits under the header; the Add button floats above the tab bar.

## The hero, depth and motion (day-1218-planner; owner 12-18: "think millionaire ... 3D, quality effects")

- **The day ribbon** (t-planner 12-25; it replaced the day arc: the day is drawn ONCE). wcribbon.js `ribbon(day, T, rows)` = `ol.wc-rb`: the ribbon
  (`.rb-spine`, `.rb-lit` = the day so far, `.rb-now` bead), hours, free time (`.rb-free`), blocks (`.rb-it[data-key]`, tasks also `data-id`).
  `scaleOf()` is an elastic clock: busy time gets room, empty time shrinks, one way only, `inv()` = its inverse (tested).
- **Thumb rules** (wcgest.js, one controller for the ribbon and every `.wc-row[data-id]`): tap free time = add there; the grip, or hold 260 ms + drag =
  move (15 min steps; a repeating event moves this day only); swipe right = done (presses the row's own tick box); swipe left = tomorrow; hold a
  task row = drop it on one of 7 days. A quick up / down stroke always scrolls. Without a drag: press the grip (or arrow keys on it) for choices.
  A new row that should swipe only needs `data-id` = its task id. `arm(root)` runs after every render.
- **Undo** (planui.js): `save()` keeps the state before each change (30 steps, `sessionStorage`, so it survives a reload); `#wcUndo` shows while there is
  one and never tucks away; the note after it offers Redo. Another page's write to the store drops the older steps, so they can never wipe it.
- **Motion**: only transform; a dragged block lifts and tilts with the speed of the thumb, then settles once. Reduced motion: no tilt, no settle.
- **Depth**: `--wc-shadow` is a layered shadow in both themes; section icons sit in a tinted badge; the
  selected day of `.wc-strip` is raised; the planner nav has one sliding indicator (`.wc-dnav-ind`, planner.js `navInd`); sections rise in
  turn on a route change; the Add button is glass-lit (top-edge light, accent shadow; its gradient only darkens, so "Add" keeps 4.5:1) and
  the date bar's day buttons are lifted and press in. New tokens (both theme blocks): `--wc-hero-glow --wc-hero-trk
  --wc-hero-lit --wc-hero-sh --wc-bead-rim --wc-ind --wc-ind-line`.

## New core helpers (plancore.js)

`weekPlan/weekRef(st, monday)`, `dayPlan/dayRef(st, day)`, `dayFocusOf/setDayFocus(st, day, text)`, `habitsShownFor(st, monday)`,
`weekLabel(monday)`, `dayTitle(day)`, `weekGoals(goals, monday)`, `goalChain(goals, g)`, `keyDeadlines(st, tasks, today, extra)`,
`waitingOpen(st, tasks)`, `winsOfWeek(st, monday)`, `dayTop3(st, tasks, day)`, `suggestFocus(st, tasks, day, current)`,
`habitsDue(st, day)`, `normWin`, `normWaiting`, `WIN_KINDS`, `PROMPTS.daily` (a review kind: well / improve / tomorrow).
`TODAY_KEY`, `DAY_MARKS`, `todaySummary(tasks, st, nowMs)` (planner.today.v1, above), `etAt(ms)` (New York's date + minute),
`LIT_HOURS`, `CASH_HOURS`, `parseWindow(text)` (a PC report window line -> { open, wd, a, z } New York), `etDayOf(day)`, `botWindows(cards, day,
today, nowMin, name)` (Today's bot rows: the 50K bot from its card's window or its usual hours, ATLAS only from the PC report, the cash session;
never the hidden bot; a weekend says so).
