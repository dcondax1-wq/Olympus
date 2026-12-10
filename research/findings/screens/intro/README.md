# Olympus intro + Home: before / after (night-d-intro, 2026-12-10)

Real data (the published home.json + money/truth.json + the PC's live ntfy report at ~23:00 ET Dec 9), Playwright Chromium, deviceScaleFactor 1,
390 x 844 (phone), 375 x 667 (small phone), 1280 x 800 (desktop). PNGs are 256-colour copies (small files; gradients band a little).

**What the owner really opens.** Since 2026-12-08 (RENAISSANCE, "the new Olympus is everything") every launch goes to `renaissance/index.html`
(the opener) and Home is `renaissance/home.html`. `gate/` (the Immersive / Terminal home and its supercore film) redirects there in every real
browser (only `?stay=1` and automated browsers keep it), so the work went into the renaissance opener + Home. `gate/` was not changed.

## Critique (before)
| Where | Problem |
|---|---|
| Opener | Not cinematic: a static silver mountain and a 240 ms fade; for the first ~0.3 s the lower half is empty black (`before_opener_390_at300ms.png`). |
| Opener | "Checking the PC…" / "Loading the latest from your PC…" for 3-10 s on every launch: nothing drew until the NQ bars arrived too (up to 7 s after the PC report). |
| Opener | No money on the first screen; four equal grey doors; silver template look (#090A0C, no violet, no gold) = generic, not OLYMPUS NIGHT. |
| Opener 1280 | The column hides the summit; the hero line sits on the summit glow and is hard to read. |
| Home | Layout shift 0.37-0.43 at 390 (the briefing grows from 1 to 3 rows, tiles change height): the page jumps while you read. |
| Home | The money is not first: greeting + 3-row briefing first, today's $ is buried in the Bots tile's small print ("today $0 (sim)"), the next payout in the 3rd briefing row. |
| Home | No PC health at a glance (bot running? bars fresh? armed?); "Live · flat" pill only. Headline repeats the bot state. |
| Both | Every launch blank until the network answers (no last-known numbers). |

## What changed (after)
1. **Opening film** on the opener (`after_intro_film_frames_*.png`): black veil lifts, the mountain eases in, a violet aura blooms, the summit flares gold,
   OLYMPUS resolves with a gold sheen, then the content rises. 2.2 s, once per launch (sessionStorage), "Tap to skip" (the tap opens nothing),
   never with reduced motion, `?intro=1` replays, `?intro=0` never. Only opacity / transform animate: layout shift 0.
2. **RIGHT NOW money line** first on Home (big card) and on the opener (3-cell strip): today's $ across all accounts = NinjaTrader's own realized + open $ per account (the PC's `nt` block,
   same rules as the P&L calendar: fresh report, real accounts only; else the bot's record), MFFU sim, labelled, never a red headline;
   Home's Bots tile now shows the same figure, Bots (live / flat / in a trade / down + when heard), Next payout (ATLAS $ to MFFU's minimum first payout, $250 at $1,350, bar).
3. **Ops pill** (bot running / bars fresh or stale / NinjaTrader closed / market closed / n of m armed / report age) from the PC's own live report;
   green / amber / red; taps through to `aegis/ops.html`. On the opener it is the first line.
4. **Numbers sooner**: Home and the opener draw as soon as the PC report is in (the NQ bars no longer hold them back); the last real numbers are kept
   on the phone (< 12 h) and shown at once as "Last seen <time> · updating…" (dimmed), never as live.
5. **No jumping**: Home layout shift 0.42 -> 0.00 (fixed-size slots, reserved briefing height, 2-line clamps).
6. **OLYMPUS NIGHT opener**: black, violet outlines + glow, gold icons, gold Enter HQ, readable hero (shadow + soft scrim); desktop: wider, doors 2 x 2, summit in view.
7. **Less clutter on Home**: the greeting steps back (24 px), the headline shows only when the bot is down (as a red one-line fix).
8. **Opener -> Home glide**: a cross-document view transition morphs the strip into Home's card (iOS 18.2+ / Chrome 126+; reduced motion off).
9. **Faster launch screen**: the Google font no longer blocks the opener's first paint; only the art for the screen size is preloaded.

Tests: `python -X utf8 -m tests.test_ren_intro` (olympus area). Files: `tools/web_public/renaissance/{pulse.js,pulse.css,index.html,home.html,home2.js,ren-live.js}`.

## Round 2 (night-d-intro, 2026-12-10 ~05:00 UTC): CRONOS apps + Data City, money first + "as of", OLYMPUS NIGHT
`before_<app>_390.png` / `after_<app>_390.png`, 390 x 844, the published data in the repo + the live PC report (Fates' LIVE line).

| App | Before | After |
|---|---|---|
| Fates | The eval's real $ (drawdown left, to target, live pass odds) sat under the simulated odds tiles, half below the fold; warm brown / olive cards (Fates' own `--raise`, `--up`, `--vio` are not mapped by the night look). | The LIVE line (with its age) and the real $ gauge come right under the verdict, the simulated odds after (CSS `order` only, DOM untouched; "the odds below are for exactly this state"). Night: black + violet cards, bright gold, mint, red. |
| Odeon | The trade's $ only in the bottom strip (truncated). Olive / tan / bronze HUD chips. | A `−$437` chip (trades.json `usd`, whole $, mint / red, hidden on the demo reel) beside the clock in the top row. Night accents, sans chips. |
| Pantheon | Cards, header and dock in AGORA brown (Pantheon's tokens are not mapped by the night look). | Black + violet council card / My Desk / cards, gold, mint / red signals. The money line (±$ per micro) and the built time were already first. |
| Data City | "data to 2026-11-02" off-screen at the end of the chip row. | First chip: "data to 2026-11-02 · 37 days old" (age from the date, never guessed). Colours kept: the neon look is the owner's own pick for Data City (2026-11-18). |
