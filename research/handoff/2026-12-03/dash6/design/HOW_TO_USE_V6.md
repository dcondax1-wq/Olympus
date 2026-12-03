# x-design v6 "OLYMPUS DECK": how to use it (art director lane `design`, branch `dash-design`)

Style guide: `nq/lab-style.html?demo=1` (every token, component, icon and state at 390 / 1440).
Every v5 class and helper still works. v6 restyles them and adds the pieces below.

## Load (frame, in `v5.html` `<head>`)
```html
<link rel="preconnect" href="https://fonts.googleapis.com"><link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Space+Grotesk:wght@500;600;700&display=swap" media="print" onload="this.media='all'">
<link rel="stylesheet" href="x-design.css?v=6">
<script defer src="x-icons.js?v=1"></script><script defer src="x-design.js?v=6"></script>
```
`x-design-more.css` (spark, seg, sheet, toast, ticker) loads by itself. If the font doesn't load, the system font takes over (SF on the iPhone).

## The 10 rules
1. Wrap your module in `class="x-root"`. Use `--x-*` tokens only, never raw hex. Red = `--x-dn` #ff6b81 (text) / `--x-dn-line` #ff4d6a (lines, bars).
2. Every panel is a glass card: `NQX.design.card({title, icon, ts, tilt: true, body})`. Title in small caps with one icon, and the age chip on the right.
3. Every number shows its age: `ts` on the card, or `NQX.design.age(ts)`. LIVE (pulsing mint) / "7 min" / red **STALE 14:02** / DEMO. No other age style.
4. One hero number per screen: `NQX.design.hero({k, usd, r, ts})`. It counts up the first time and then the digits roll (odometer). $ first, R in a chip after it.
5. Stats are tiles: `NQX.design.tile({k, icon, v: fmtUsd(x, {sign: true}), s: fmtR(r), tone, spark})` inside `.x-grid` (it fits its card).
6. Section top: `NQX.design.sechead({icon: 'brain', title: 'Brain', sub: 'one line'})`. Icon names are in `NQX.icons.dock` + `NQX.icons.names()`.
7. Icons only from `NQX.icons.get(name, {size})` / `NQX.design.icon(name)`. No emoji, no other icon set.
8. At most ~12 words of prose per card. Detail goes behind a tap: `NQX.design.expand({summary, body})` or `NQX.design.sheet({title, body}).open()`.
9. Missing data shows "—" (`fmtUsd(null)`), never $0 or a green verdict. Fixture data shows `NQX.design.demoBadge()` or `card({demo: true})`. Never blank: `card({busy: true})` gives skeletons with a fixed height.
10. Motion is design's tokens only (`--x-fast` 200, `--x-med` 280, `--x-slow` 350 ms, `--x-ease`, `--x-spring`), transform/opacity only. Reduced motion, `html.x-lowpower` and `html.x-calm` turn it off. 3D tilt is CSS only; WebGL goes through `NQX.gl.view` (gl lane).

## Type: 5 roles only (critic round 0)
`--x-t-caption` 11 (labels, small caps) · `--x-t-body` 14 · `--x-t-title` 18 · `--x-t-stat` 24 (tile values) · `--x-t-hero` 44-72 (the one hero).
Numbers: `font-family: var(--x-display)` + `.x-num` (tabular). Radii: `--x-r-card` 20, `--x-r-tile` 14. `tests/test_dash_design.py` lints every `x-<lane>.css`: warn-only by default, `DASH_TYPE_LINT=strict` makes it fail.

## No number = "—" (critic round 1)
A missing value is ONE mark: an em dash "—" in the stat font, muted (class `.x-none`). `fmtUsd(null)` returns it, and `tile({v: null})`, `big({usd: null})` and `grid([{v: null}])` add `.x-none` on their own. Never $0, never a grey bar, never "coming".

## Gold on glass
Gold strokes or arcs over violet glass use `--x-gold-glass` (#f1c14b) at FULL alpha. Low-alpha gold over violet blends brown. For a softer gold, use thinner lines, not opacity.

## Fonts vs the site kit (critic round 2)
agora.css sets every h1-h3 under html[data-theme="agora"] to a serif. x-design overrides that for headings inside `.x-root` and `[data-nqf]` (`:root:root` specificity): display font (Space Grotesk) for headings, UI font for `.x-card__title`. Lanes: never set a heading font yourself, and keep your module inside `.x-root`.

## Glass and blur (gl + motion)
Cards are translucent with NO per-card blur, because blur over the animated x-gl background re-blurs every frame on an iPhone. Real blur only on `.x-glass--blur` (top bar), the dock and sheets. `html.x-lowpower` turns it off.

## Age chip markup (the only one)
`NQX.design.age(ts, {fresh: 120, stale: 900})` gives `<span class="x-age" data-age="live|min|stale|none|demo" role="status">LIVE | 7 min | STALE 14:02 | no data | DEMO</span>`.
fresh/stale are in seconds. For a DAILY file (calendar, VIX, regime, bias) use `age(ts, {tradingDay: true, lag: 1, holidays: [...CME closed days, YYYY-MM-DD]})`: it shows "today" or "Nov 28" while the file is at most `lag` trading days behind (Friday's file is fine on Monday), otherwise red "STALE Nov 18". `{label: 'text'}` or `{label: fn(level, ms, now)}` changes only the words; the level and colour stay the helper's. Never build your own chip.
Odometer: digits are drawn by CSS, so `textContent` is the exact number (no "0123456789" for screen readers or text scans).

## Tokens (all `--x-*`, zero specificity)
| Group | Tokens |
|---|---|
| Depth | `--x-bg0`..`--x-bg4`, `--x-glass` `--x-glass-2` `--x-glass-solid` `--x-blur`, z: `--x-z-bg/card/raise/top/dock/sheet/toast` |
| Light | `--x-rim` (violet rim light), `--x-hair` (gold hairline gradient), `--x-e1` `--x-e2` `--x-e3` (contact + ambient + violet bloom), `--x-glow` |
| Colour | `--x-violet` #9d59ee (+`-rgb`), `--x-lav`, `--x-deep`, `--x-line` `--x-line-2` `--x-line-soft`, `--x-gold` #f1c14b (accents only), `--x-up` #77db89, `--x-dn` #ff6b81, `--x-dn-line` #ff4d6a, `--x-text` `--x-soft` `--x-muted` |
| Type | `--x-display` Space Grotesk (numbers, titles), `--x-font` system (body), `--x-mono`; `--x-fs-2xs` 10 … `--x-fs-2xl` 32, `--x-fs-3xl` 36-48, `--x-fs-hero` 52-76; tabular numbers via `.x-num` |
| Space / radius | `--x-1` 4 … `--x-12` 48 (4 px grid); `--x-r-sm` 10, `md` 16, `lg` 22, `xl` 28, `pill` |
| Motion | `--x-fast` `--x-med` `--x-slow`, `--x-ease`, `--x-spring`, `--x-tilt` 6deg, `--x-tap` 44px |

## New in v6
| Piece | Class | Helper |
|---|---|---|
| Glass panel | `x-card` (rim light, gold hairline on focus/raise), `x-glass` | `card({...})` |
| 3D tilt | `x-tilt` + `x-tilt__sheen`, `x-lift` (translateZ child) | `tilt(el)` |
| Hero number | `x-hero` > `x-big--hero`, `x-hero__floor` light pool | `hero({k, usd, r, ts, demo, sub, icon, ageOpts})` (ageOpts = any age() option; r null = no R pill) returns `.set(usd, r, ts)` |
| Odometer | `x-odo` > `x-odo__d` | `odometer(node, text)` |
| Stat tile | `x-tile` > `__k` `__v` `__s` `__spark` | `tile({...})` |
| Section header | `x-sechead` > `__ico` `__t` | `sechead({icon, kicker, title, sub, right})` |
| Age chip | `x-age[data-age=live/min/stale/none/demo]` | `age(ts, {fresh, stale})` |
| Expand | `details.x-expand` | `expand({summary, body, open})` |
| Icon button | `x-ibtn` (44 px) | `ibtn(icon, label, onClick)` |
| DEMO badge | `x-demo` | `demoBadge()` |
| Icons | `svg.x-ico` | `NQX.icons.get(name, {size, label})` |
| Dock | `x-tabbar` (floating glass) > `x-tab` | `tabbar([{id, label, icon}], {value, onChange})` |
| Hairline | `hr.x-hair` | |

Dock icons in order: command, trade, accounts, brain, market, ports, journal, perf, system. The common set covers arrows, close/plus/check, info/alert, clock, bolt, refresh, share, settings, filter, search, eye, lock, shield, target, wallet, calendar, news, cpu, wifi, link, play/pause, trendUp/Down, dollar, flame, sparkle, layers, grid, camera, sun, moon, bell, star, trophy, chat, rocket, warning, more (emoji replacements: ⚠ warning, 📸 camera, 🔗 share, ▶ play, ☀ sun, 🏆 trophy, 🔔 bell).
