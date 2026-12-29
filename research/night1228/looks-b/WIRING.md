# looks-b: what the lead does at landing

1. **Versions.** This branch bumps no `?v=` tag (seven lanes would collide). After all lanes are merged run `python tools/bump_versions.py --apply`: it must
   lift `hubs.js`, `strip.js`, `rail.js`, `filmkit.js`, `filmkit.css`, `calm.css`, `hubs.css`, `bots.css`, `fear.css` and the changed `s_*.js` in every hub page and module (the root sw is cache-first for `?v=` files,
   so an unbumped tag means the phone keeps the old look). `hubs.js` must end on ONE tag everywhere, also in new hubs.
2. **New hubs** get the frame, labels, hint, age line and swipe by themselves when the page loads `calm.css` and boots through `hubs.js`. A label list in
   order of importance (or `key: true`) decides who stays when there is no room. A poster `poster-<id>.jpg` is needed (it is the first second of the page).
3. Nothing needed in sw.js, build_web_dashboard.py, apps.js or the APPS table.
4. Posters changed: daydna, dollar, flood, gamma, heartbeat, mood, power, rates, river, stress, tradesky (and their `thumb/`). `wall_build.py --sync` also rewrites `thumb/dataroom.webp`; left out here.
5. JARVIS on a phone sits in a hub's bottom line (`rail.js` seat(), `.hub-ask`); the floating button rests there. The Scout keeps the floating one. On a phone the star shows in the open sheet only.
6. Folded phone: only the first `.hub-keep` row shows; a hub whose rows ARE the page is named in the last block of `calm.css`. Labels in a heap: four stay (`key: true` first).
