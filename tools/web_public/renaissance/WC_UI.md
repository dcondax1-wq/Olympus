# Weekly Command: the UI contract for every Planner module

Owner directive 2026-12-14 ("Executive Monochrome", references 01-05). Helper A owns the shell (planner.html, planner.js),
the store and builders (planui.js), the pure core (plancore.js), the design system (wc.css), Weekly (wcweek.js) and
Daily / Focus Day (wcday.js). Helper B owns Tasks (wctasks.js), Goals (wcgoals.js), More and its departments (wcmore.js,
wccore.js, wcdepts.css) and the older department views (plancal.js, plangoal.js, planlife.js).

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
| `#tasks` | `wctasks.js?v=1` | `renderTasks(root)` |
| `#goals` | `wcgoals.js?v=1` | `renderGoals(root)` |
| `#more` | `wcmore.js?v=1` | `renderMore(root)` (the department grid) |
| `#more/<id>` | `wcmore.js?v=1` | `DEPTS[id](root)` |

Department ids: `calendar projects focus habits finance notes decisions reviews opportunities analytics growth settings`.
`root` is an empty `<div id="view">`; the shell has already drawn the header ("Tasks", "Goals", "More" or the department's
name from `DEPT_TITLES` below) and the department nav. A module that is missing or throws gets a clean placeholder; errors
are logged, the page keeps working. When `DEPTS[id]` is missing, the older views draw instead (calendar = plancal
`renderCal`, projects = plangoal `renderProjects`, focus / habits / reviews = planlife, settings = the shell's own), so no
department is ever blank while wcmore.js is being built. The department nav is plain `<a>` links (no `<ul><li>`): the
site's 6-tab bar stays the page's only list bar and the only bottom bar. Rows (`.wc-row .main`) are 44 px tall; on Weekly and Daily
the shell puts `.wc-dense` on `#view` and rows look 32 px (see Density). Re-render happens through `A.render()` (after `commit()`), so render functions must be
pure "draw from A" functions. The shell's header title per department comes from `export const DEPT_TITLES = { id: 'Title' }`
in wcmore.js if present (else the id capitalised), subtitle from `DEPT_SUBS` (optional).

## Shared state (planui.js `A`)

- `A.tasks` the one task list (ren.planner.tasks; Home, aether, jarvis read text / done / due / status / prio: keep that shape).
- `A.st` the plan (ren.planner.v2): events, goals, projects, habits, habitLog, focus, reviews, notes, filters, dayFocus, prefs,
  timer, migrated, **weeks, days, wins, waiting** (new, see plancore.js header). Always go through `C.norm*` when creating.
- `A.M` the live model (ren-live.js `ren:data`; null until it arrives), `A.econ` (nq/news_week.json), `A.fin` (Money savings
  goals), `A.paid` (real payouts $ or null).
- `A.route` ('weekly' | 'daily' | 'tasks' | 'goals' | 'more'), `A.sub` (the department id under More, or 'focus' for Focus Day),
  `A.day` (the day selected in Weekly / Daily, 'YYYY-MM-DD').
- `A.go(route, params)`: `A.go('tasks')`, `A.go('more/habits')`, `A.go('daily')`. Old names still work: today, cal, projects,
  focus (+ `{ task }`), habits, review, settings.
- `save()` writes the phone; `commit(msg, undo)` = save + re-render + toast; `snap()` returns an undo function.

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

Other classes: `.wc-row` (+ `.main .t .r .done`), `.wc-list`, `.wc-meta`, `.wc-grid2` (+ `.even`, child `.full`), `.wc-grid3`,
`.wc-col`, `.wc-stack`, `.wc-two`, `.wc-bul` (`.warn .next .check`), `.wc-appt`, `.wc-dl`, `.wc-hab`, `.wc-seg`, `.wc-moregrid`.

Icons (`icon(name)` / `ico(name)`): calendar calgrid calplus calcheck search target bullseye bolt checklist checkbox layers
trophy flag hourglass doc chart play note clock pin video people laptop dumbbell book leaf bed warn crosshair folder chev-l
chev-r chev-d plus more dots check circle checkcircle coffee fork plane info trash bulb scale trend grid briefcase refresh
coin timer pen sliders repeat link phone gear x back left right mic.

Tokens: `--wc-bg #FAFAFA --wc-surface #FFF --wc-surface2 #F3F4F5 --wc-text #111 --wc-text2 #60656C --wc-black #101010
--wc-border #E1E3E6 --wc-blue #326D98 --wc-blue-l #E4EEF8 --wc-green #538365 --wc-amber #B58A42 --wc-red #B85C5C`, text-safe
shades `--wc-green-t --wc-amber-t --wc-red-t`, `--wc-hair`, `--wc-track`. Event categories: `var(--c-<cal>)` for every
`C.CALS` id (work business personal fitness trading appointments meetings focus research travel breaks sleep economic deadlines).
plan.css still loads first (its tokens are re-pointed to monochrome), so `.card .btn .seg .pills .f .f2` keep working.
planner.html loads base.css, plan.css, wc.css, then wcdepts.css (Tasks, Goals, More).

## Density (lead 2026-12-14, measured on the references: 852 px @2x = 426 px)

Tokens on `:root` in wc.css (wcdepts.css uses the same names): `--wc-fs-page 26px` (h1), `--wc-fs-sub 13px`, `--wc-fs-range 17px`
(date bar), `--wc-fs-panel 15px` (panel h3; 14 px in a phone's two-column grids), `--wc-fs-row 13px`, `--wc-fs-meta 11.5px`,
`--wc-pad 10px` (panel padding), `--wc-gap 8px`, `--wc-row 32px` (how a row looks), `--wc-hit 44px` (every tap). Page gutter `--pad` 8 px.
Nav: 44 px links, 18 px icons, 11 px labels. Names stay on one line where the references have one (nowrap + ellipsis; Focus Day
blocks and deadlines may take 2 lines). Taps: every control is a real 44 px box; a compact one borrows the space around it with
negative margins (`.wc-dense` rows: `.wc-check`, `button.wc-num` and `.main` are 44 px tall with `margin-block: -6px`, so the row
is 32 px; the Daily | Focus Day switch draws its pill inside 7 px transparent borders). No invisible `::after` hit boxes: the
shared AK.taps check measures each control's own box.

## Rules

- Light only. Black and white dominate; blue = selection / progress / scheduling; green = completion; red only for real problems.
- Sizes come from the density tokens above (page title 26, panel title 15, rows 13, meta 11.5), numbers tabular. No serif.
- Values from data go in with textContent (`h(..., { text })`), never innerHTML. Storage only through planui (`save()`).
  The one exception: wctasks.js and wcmore.js read and write `ren.planner.exec` themselves (and wcmore's Settings export /
  import / backup reads and writes the `ren.planner.*` keys), every access inside try/catch.
- No sample data. Every empty panel: `wcEmpty(...)` with its add button. Read-only real rows (A.M, A.econ, money) say their source.
- Never show account ids or the owner's name; never name the hidden bot.
- 390 px: no sideways scroll, every tap >= 44 px. One bottom bar only (the global one); the department nav sits under the header.

## New core helpers (plancore.js)

`weekPlan/weekRef(st, monday)`, `dayPlan/dayRef(st, day)`, `dayFocusOf/setDayFocus(st, day, text)`, `habitsShownFor(st, monday)`,
`weekLabel(monday)`, `dayTitle(day)`, `weekGoals(goals, monday)`, `goalChain(goals, g)`, `keyDeadlines(st, tasks, today, extra)`,
`waitingOpen(st, tasks)`, `winsOfWeek(st, monday)`, `dayTop3(st, tasks, day)`, `suggestFocus(st, tasks, day, current)`,
`habitsDue(st, day)`, `normWin`, `normWaiting`, `WIN_KINDS`, `PROMPTS.daily` (a review kind: well / improve / tomorrow).
