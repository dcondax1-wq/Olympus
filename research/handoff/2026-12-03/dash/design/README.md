# DASH v5 design system (lane `design`, branch `dash-design`)

Files: `tools/web_public/nq/x-design.css` (core, 19.7 KB), `x-design-more.css` (lazy half: sparkline, segmented, sheet, toast, ticker; 7.5 KB),
`x-design.js` (40 KB, links the lazy half by itself the first time one of those helpers runs), `lab-design.html` (style guide: `nq/lab-design.html?demo=1`).
No web fonts: numbers use the system font (SF on the iPhone) with tabular digits.
Load once in `nq/index.html` `<head>` (frame lane):

```html
<link rel="stylesheet" href="x-design.css?v=2">
<script defer src="x-design.js?v=2"></script>
```

Wrap v5 areas in `class="x-root"` (font + box-sizing; the old page is untouched). Every token is `--x-*` at zero specificity.

## Tokens
| Group | Tokens |
|---|---|
| Background layers | `--x-bg0` #000 · `--x-bg1` · `--x-bg2` · `--x-bg3` #16131e · `--x-bg4` |
| Glass card | `--x-card-a` #16131e → `--x-card-b` #030206, top hairline violet→gold |
| Violet | `--x-line` #3e255e · `--x-line-2` #4d2e76 · `--x-line-soft` · `--x-violet` #9d59ee (+ `-rgb`) · `--x-lav` #dacbf0 |
| Gold accent | `--x-gold` #f1c14b (+ `-rgb`): small things only (live dot, target tick, active tab line) |
| Money | `--x-up` #77db89 · `--x-dn` #f87171 (text) · `--x-dn-line` #ef4444 (bars/lines) · `--x-warn` = gold |
| Text | `--x-text` · `--x-soft` · `--x-muted` (all AA on the card) |
| Type | `--x-font`, `--x-mono`, `--x-fs-2xs` 10 · `xs` 11 · `sm` 13 · `md` 15 · `lg` 18 · `xl` 24 · `2xl` 32 · `3xl` clamp 36-48 · `hero` clamp 44-64 |
| Space | `--x-1` 4 · `2` 8 · `3` 12 · `4` 16 · `5` 20 · `6` 24 · `8` 32 · `10` 40 |
| Radii | `--x-r-sm` 8 · `md` 14 · `lg` 20 · `pill` |
| Elevation | `--x-e1` `--x-e2` `--x-e3` `--x-glow` |
| Motion | `--x-ease`, `--x-fast` 160ms, `--x-med` 280ms, `--x-slow` 650ms, `--x-tap` 44px |

## Classes
| Component | Classes |
|---|---|
| Utility | `x-root` `x-num` (tabular) `x-up` `x-dn` `x-flat` `x-muted` `x-gold` `x-k` (label) `x-h1` `x-h2` `x-p` `x-sr` `x-row` `x-split` `x-stack` |
| Card | `x-card` (+ `--raise` `--flat` `--up` `--dn`) > `x-card__head` > `x-card__title` + `x-age`; `x-card__body`; `x-card__foot`; `aria-busy="true"` hides body behind skeletons |
| Age chip | `x-age x-age--fresh / --stale / --old / --none / --demo` |
| Skeleton | `x-skel x-skel--line (w60 / w40) / --big / --box` |
| Big number | `x-big` (+ `--hero` `--sm`, `is-up` `is-dn`) > `x-big__usd` + `x-big__r` + `x-big__sub` |
| Ring | `x-ring` (+ `--up` `--dn` `--done`), size via `--x-ring` |
| Bar | `x-bar` (+ `--up` `--dn` `--warn` `--done`) > `x-bar__top` `x-bar__track` > `x-bar__fill` (scaleX `--x-v`) + `x-bar__tick` / `x-bar__tick--floor`; `x-bar__bot` |
| Status pill | `x-pill[data-state=go/wait/halt/off]` (+ `--sm`) |
| Sparkline | `x-spark-wrap` > `svg.x-spark` (+ `--up` `--dn`) + `x-spark__dot` |
| Segmented | `x-seg` > `x-seg__thumb` + `x-seg__btn[aria-selected]` |
| Tab bar | `x-tabbar` (+ `--static`) > `x-tab[aria-current=page]` > `x-tab__ico` |
| Bottom sheet | `x-sheet-back` + `x-sheet` > `x-sheet__grab` `x-sheet__head` `x-sheet__title` `x-sheet__close` `x-sheet__body` |
| Toast | `x-toasts` > `x-toast` (+ `--up` `--dn` `--warn`) |
| Empty / error | `x-empty x-empty--stale / --error` > `x-empty__ico` `x-empty__t` `x-empty__d` |
| Metric grid | `x-grid` (fits its box; `--3` fixed 3) > `x-metric` (+ `is-up` `is-dn`) > `x-metric__k` `x-metric__v` `x-metric__s` |
| Ticker | `x-ticker` > `x-ticker__run` > `x-ticker__group` ×2 > `x-ticker__item` (+ `is-up` `is-dn`) > `x-ticker__k` `x-ticker__v` |
| Motion | `x-live` (+ `is-up` `is-dn`) glow breathe · `x-dot` (`--up` `--off`) · `x-flip` + `is-flip-up/dn` · `x-flash` + `is-flash-up/dn` · `x-enter` + `is-in` |
| Buttons | `x-btn` (+ `--gold` `--ghost`) · `x-chip` (+ `--gold`) |

Reduced motion (and `html.x-calm`) stops every animation; the ticker becomes a swipe strip. `html.sun` (Sunlight) flattens cards.

## JS helpers: `window.NQX.design`
All return DOM; text always via textContent.

| Call | Returns |
|---|---|
| `fmtUsd(v, {sign, cents, short})` · `fmtR(v)` · `fmtPct(v, d)` · `fmtClock(ts)` (NY time) · `fmtAgo(sec)` · `toMs(ts)` | strings |
| `age(ts, {fresh:120, stale:900, demo})` | `{el, level, set(ts), update()}` ticks every 15 s |
| `card({title, ts, demo, tone, raise, busy, skel, body, foot})` | `{el, body, head, age, setBusy(b)}` |
| `skeleton(['big','line w60','box'])` | nodes |
| `big({usd, r, sub, size, live, sign, countUp})` | `{el, set(usd, r)}` count-up first, flip after |
| `countUp(node, from, to, fmt, ms)` · `flip(node, 'up'/'dn')` · `flash(node, dir)` · `live(node, tone)` | |
| `ring({value, label, text, size, stroke, tone})` | `{el, set(v, text)}` |
| `bar({label, value, valText, left, right, kind:'target'/'floor', tone, target, floor})` | `{el, set(v, txt, left, right)}`; floor tone: red < 25 %, gold < 50 % |
| `pill('go'/'wait'/'halt'/'off', text, {sm})` | node |
| `spark(values, {h, zero, area, dot, tone, label, fmt, emptyTitle})` | wrap; < 2 points = honest empty state |
| `seg([{id,label}], {value, onChange, label})` | `{el, set(id), value()}` arrow keys |
| `tabbar([{id,label,ico,href}], {value, onChange, fixed})` | nav |
| `sheet({title, body, onClose})` | `{el, body, open(), close(), isOpen()}` Esc / backdrop / swipe |
| `toast(msg, {tone, ms})` | node |
| `empty({kind:'empty'/'stale'/'error', title, text, since})` | "No data since 14:02 ET" |
| `grid([{k, v, s, tone}], {cols})` · `ticker([{k, v, tone}], {seconds, label})` | nodes |
| `enter(root)` | staggered card enter on scroll |
| `demo` | the fixture used by the lab (always shown with a DEMO chip) |

`more()` links x-design-more.css (automatic). `mount(el, ctx)` draws the full style guide (lab only).

Skeleton with an exact height (CLS 0): `<span class="x-skel" style="height:120px">` or `x-skel--big/--box/--line`; `card({busy:true, skel:[...]})` swaps the body for skeletons.
