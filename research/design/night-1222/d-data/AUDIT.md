# d-data audit (night 12-22): Data card, data hubs, Data room, research pages (not Scout / spiders)

Shots at 390x844, dark + light: `before/` and `after/` (`v_*` = first screen only).

| page | worst problems before | fix |
|---|---|---|
| 9 data hubs (terrain, vol, calendar, brain, liquidity, gamma, twins, earnings, rates) | 1. sheet covered ~70% of the screen, the 3D view squeezed to a strip; 2. blur over a moving 3D scene + pulsing Scout dot + glows + pulse on the picked point; 3. 9-10px caps labels | new `hubs/calm.css` (page-local, not on Scout): sheet max 54% of the screen, scrolls inside, hub arrows pinned at its foot; solid glass (no backdrop blur), pulses and glows off (the 3D scene is the one ambient effect); labels 12px+ sentence case |
| Data (data.html) | 1. two endless effects (graph drift + 1,600-particle green wave) plus flicker / scan-line reveal on 4 panels; 2. panels blank until scrolled to (flicker reveal); 3. 9-12px text, glows on bell / tiles / Brain view dot | wave off (kept in code), panels show at once, glows off, type 12-14px, spacing 24 between groups, Data room row rounded |
| Strategy Foundry (research/foundry) | BROKEN: "Could not load the leaderboard": leaderboard.json holds bare `Infinity` (PF with no losses) | page reads it as "inf"; numbers show (69 tested, 0 survived, 219 variants) |
| Brain view | 9-10.5px text everywhere, glow on the date | 12-15px, no glow |
| Knowledge Graph | 11-11.5px side-pane text | 12px |
| Data room | full-screen film (one effect by design) | no change |
| LIT chart autopsy | filter chips scroll sideways inside their bar (intended) | no change |
