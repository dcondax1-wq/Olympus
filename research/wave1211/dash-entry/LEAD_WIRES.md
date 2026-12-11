# dash-entry: what the lead wires (files this lane may not touch)

1. `tools/web_public/jarvis/sw.js` + `jarvis/index.html`: the Jarvis manifest changed (start_url -> ../renaissance/home.html). The page still
   loads `manifest.webmanifest?v=j9` so site_checks stays green. Bump both to `?v=j10` together (`python tools/bump_versions.py --apply`) so an
   old cached copy is refreshed. Not urgent: the owner installs from Home now (renaissance/manifest.webmanifest, new file).
2. Root `sw.js` SHELL precaches `./manifest.webmanifest` (no tag); the root page now links `manifest.webmanifest?v=h1`. Nothing to do unless
   site_checks complains after a bump; optionally add `./manifest.webmanifest?v=h1` to SHELL.
3. New files the build publishes whole with `renaissance/` (already in the build_web_dashboard.py tuple): `renaissance/manifest.webmanifest`,
   `renaissance/fullscreen.js`. Nothing to add.
4. Owner's one phone step (needed once): delete the old Olympus/Zenith icon, open https://dcondax1-wq.github.io/jarvis/renaissance/home.html
   (or the usual address, it now lands on Home) in Safari, Share > Add to Home Screen. iOS keeps an old icon's saved address and its
   browser-bar mode, so the old icon cannot become full screen by itself.
