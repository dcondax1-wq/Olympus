# Olympus phone app: design previews, night of Dec 16-17 2026 (brief for the people building them)

## Who it is for
The owner runs a small set of businesses from his iPhone: an NQ futures trading bot on 5 prop accounts, his money, a
website agency (not launched yet), and his planner, plus an assistant (JARVIS). He is not a coder. He wants the app to feel
like a millionaire's app: calm, premium, trustworthy, easy. His words, latest first:

- "Tomorrow morning, I expect to have full previews of what we're doing to switch between the little dashboards, what we
  should have, a good layout to it. I don't want it to look too, too techy or too dark. I want it to be good. Try different
  fonts that look professional. I don't want anything that looks too weird or interesting. I really want everything very
  easily read and accessible."
- "For the main home screen, I want you to be creative. I don't just want a bottom dashboard. I'm thinking something else."
- About the last round: "I don't like any ideas of these. I want you to really put in work with them."

Already rejected (never repeat): a plain 5-tab bottom bar on near-black + gold; logo in the middle with business pills
around it ("Orbit"); an Apple-Wallet card stack; a written note whose gold words are links ("Briefing"); a floating orb that
fans out buttons; swiping between themed full-screen worlds; a pull-down "Go to" search panel.

He LOVES the opening film and the new emblem (a glowing neural peak with a gold core and two orbit rings). Keep the emblem
as the brand mark. The art is light-on-dark, so on a light UI it always sits on its dark rounded tile (the kit draws it).

## House rules (all directions)
- LIGHT first: warm white / soft greys, ONE accent colour, green/red only for money up/down (amber only for "needs you").
  A soft-dark variant must exist ([data-theme=dark]) and switch from the JARVIS/More screen and the desktop panel. Not default.
- Sans-serif only, one family per direction (given below), Google Fonts link, weights 400/500/600/700.
  No serif, no Greek/marble/laurel/columns, no purple backgrounds, no neon, no glassy sci-fi, no monospace.
- Readability: body 17px (never below 16px for reading text), secondary 15px, smallest meta 13px (12px only in rail labels),
  line-height 1.35-1.5, tabular figures for all numbers. Sentence case everywhere. No ALL-CAPS labels, no tracked-out
  eyebrows, no "A · B · C" strings everywhere (one or two are fine), no arrows appended to link text.
- Accessibility (WCAG 2.1 AA): text contrast 4.5:1 (3:1 for 24px+), UI/graphics 3:1, every tap target >= 44x44,
  visible :focus-visible ring, real <button>/<a> elements, aria-current on the active place, an aria-live="polite" region
  for alerts, headings in order, prefers-reduced-motion respected (motion becomes an instant cross-fade).
- Motion: only when the person acts (open, switch, close, expand). 150-350 ms, cubic-bezier(.2,.8,.2,1), transform and
  opacity only. Nothing loops. One orchestrated hero moment per direction (its navigation move).
- No fake data: no invented price charts or histories. Progress bars from the real numbers below are welcome. Private
  money (bank balance, bills, cash flow, paid-to-you) is ALWAYS a placeholder with a lock: "Private. Shows only on your phone."
- Agency numbers are SAMPLE (invented businesses): label them "Sample" wherever they appear.
- Every example alert is tagged "Example" so nobody panics. Tonight's only real "needs you" item is "3 things wait on you".
- Public repo: no owner name, email or account ids anywhere.

## The kit (use it; it keeps all directions on one quality floor)
`research/design/1217/_kit/kit.css` and `_kit/kit.js`: paste BOTH verbatim into your file (kit.css first in your <style>,
kit.js first in your <script> at the END of <body>). It gives you:
- `OLY` = tonight's real numbers (use these, render from them, never retype numbers by hand).
- `OLY_STATE` from the URL: `?view=home|trading|money|agency|planner|jarvis`, `&alerts=1` (example alerts on), `&theme=dark`,
  `&shot=1` (draws a fake iOS status bar for screenshots).
- `kit.usd(n,{sign:true})` (true minus sign), `kit.pct`, `kit.icon('i-trading')` + an icon sprite (i-home, i-board, i-trading,
  i-money, i-agency, i-planner, i-jarvis, i-bell, i-alert, i-check, i-check-circle, i-chev-right/left/down, i-close, i-search,
  i-mic, i-arrow-up-right, i-clock, i-pc, i-pulse, i-sliders, i-sun, i-moon, i-phone, i-plus, i-shield, i-power, i-feedoff,
  i-coins, i-list, i-info, i-external, i-user, i-chart, i-book, i-layers, i-receipt, i-bank, i-lock, i-target, i-flag,
  i-swap, i-bolt, i-send). Size them with CSS: `.ico{width:22px;height:22px}`.
- The emblem: `<span class="oe-tile" style="--t:40px"><span class="oe" data-emblem></span></span>`.
- `kit.boot(deviceElement)` once after your markup exists (theme, status bar, emblem).
- Page skeleton the kit's CSS expects:
  ```html
  <div class="stage">
    <main class="device" id="device" aria-label="Olympus app preview"> ...your screens (.screen = scrolling area)... </main>
    <aside class="about"> direction name, idea, how you switch, where alerts go, controls, links </aside>
  </div>
  ```
  At <= 599px wide the device fills the phone; at >= 600px it is a phone frame with the about panel beside it.
- You MUST define `window.oly = { go(view), home(), alerts(on), theme(t) }`. `go()` must run the same animated path as a
  tap (the screenshot tool slows animations 10x and films them). Honour OLY_STATE on load (open straight on that view,
  no animation).
- About panel (desktop only): h1 direction name, one-line idea, "How you switch", "Where alerts appear", controls:
  `Show example alerts` (aria-pressed), `Light / Dark`, one button per view; links to d1.html d2.html d3.html d4.html
  fonts.html index.html (aria-current on yours).

Check your work: `node research/design/1217/tools/shoot.js dN --long` (from the repo root) writes PNGs to
`research/design/1217/shots/` and prints CHECKS (horizontal overflow, text under 12px, tap targets under 44px) and JS
errors. LOOK at every PNG (Read tool) and fix what's wrong: hierarchy, spacing rhythm (4/8 px scale), contrast, clipping,
crowding, anything that looks templated. Do at least two full look-and-fix passes. Zero JS errors, zero overflow.

## What every direction must answer inside the prototype
1. What Home shows. 2. How you get from Trading bot to Money to Agency to Planner in ONE move (not only a bottom tab bar).
3. Where alerts appear: bot down, price feed stopped (critical, red); payout ready (good, green); tasks due (attention,
   amber). On Home, on the affected dashboard, and as a dot on the way in (the switcher item). 4. The first screen of EACH
   dashboard with what it should contain:

**Trading bot** (`trading`): status "All 5 bots armed and flat", first window 2:00 AM (London open), PC report 9:33 PM,
NQ 26,731.50. The 5 accounts with progress bars: name, Eval/Funded, signed P&L (green/red), target, "to go" line; ATLAS shows
$631 with "$719 to first payout ($250 at $1,350), then $1,000 at $2,100", payouts 0 of 5, and the note that MFFU shows profit
as the balance; room above the loss limit for Zlarior 50K ($1,474) and ATLAS ($748). Sim total +$2,745 "simulated, not cash".
This week: break-even stops saved about $762. News ahead: Thu 8:30 AM jobless claims + Philly Fed, Fri 10:00 AM UoM.
"If an eval fails, a new one costs": Builder 50K $91.80, Builder 25K $63, Rapid EOD 25K $97.20. Links to the deeper pages:
Bots HQ, Bot brains, NQ chart, Market brain, MFFU center, Payouts, Journal.

**Money** (`money`): next payout card (ATLAS $250 at $1,350: $719 to go, 47%; then $1,000 at $2,100; 0 of 5 taken). Real
money, all private placeholders with a lock: bank balance, paid to you, bills next 31 days, cash flow this month. Sim profit
$2,745 "not cash until a payout reaches your bank". Saved this week: break-even stops about $762 (sim accounts). Risk: eval
fees if one fails (3 prices). Sections: Income, Spending, Bills, Tax, Goals, Freedom, Backup.

**Agency** (`agency`, SAMPLE): clear Sample label + "Invented businesses in an invented town. Real leads arrive when you run
the website machine." Goal $5,000 a month; collected $0; care plans $0 a month; clients 0. Pipeline: 8 leads (6 with no
website, 2 with a weak one), worth $12,000 + $632 a month if all took the Starter site. Best leads to call (top 4-5: name,
trade, why, score; Call button disabled with "Sample"). Offers: Starter site $1,500 + $79/mo, Call engine $500 + $299/mo,
3D Signature $2,500 + $79/mo. Next steps to the first $ (0 of 4 done) with who does each.

**Planner** (`planner`): tonight 2:00 AM first trading window; Thu 8:30 AM jobless claims + Philly Fed; Fri 10:00 AM UoM
sentiment; Tue Dec 22 7-day account check. Waiting on you (3): Obsidian on the phone, free 15 GB on the PC, answer 4 yes/no
questions (tappable check circles). A week strip Wed 16 to Tue 22 with dots on days that have something. Links: Weekly,
Daily, Tasks, Goals.

**JARVIS / More** (`jarvis`): an "Ask JARVIS" field with mic, 4 suggestion chips (OLY.jarvis.asks), one sample question and
answer (OLY.jarvis.sampleQ/sampleA). Tools: Full JARVIS, Research lab, Order flow, Trade journal, Night report, Kalshi.
Settings: Look (Light/Dark, working), Show example alerts (working), Alerts by Telegram and the app, NQ bot name Zlarior,
Agency name Mercury.

## The four directions (each must feel like a different product, not the same template recoloured)

### D1 "Board": widgets that open (built by the lane lead). Inter. Accent ocean #1D5BD6.
### D2 "Glance": status above, businesses on a sheet. Plus Jakarta Sans. Accent bronze #8A5F12.
### D3 "Sections": big titles you tap, money first. Manrope. Accent petrol #0B6A85.
### D4 "Desk": a slim sidebar that is always there. Source Sans 3. Monochrome graphite accent.

(Full per-direction specs are in each builder's instructions.)
