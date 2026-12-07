# LEAD_WIRES (day-olyperf, 2026-12-07): OlyPerf, the performance governor

1. `tools/web_public/sw.js`: bump the cache (`le-public-v264` -> next free) and add `olympus/perf.js` to its SHELL / precache list
   (it is a render-blocking script in <head> of nq/, jarvis/, kalshi/, cities/, brain/, atlas/, business/mffu.html and the NQ tabs).
2. `tools/web_public/jarvis/sw.js`: add `../olympus/perf.js?v=p1` (or the unversioned path the SHELL uses) to the Jarvis SHELL, bump its cache.
3. ORGANIZE (gate/, hub/): add `<script src="../olympus/perf.js?v=p1"></script>` as the first external script in `gate/index.html`
   and `hub/index.html` <head>, then use `OlyPerf.raf` / `OlyPerf.visible` for any loop there (gate/temple3d.js).
4. FX (nq/motion3d.*, the motion kit): read `window.OlyPerf` defensively: `var P = window.OlyPerf;` `P ? P.raf(draw, { el: box }) : rAF loop`,
   `P && P.tier === 'off'` = still, `'lite'` = fewer particles / no blur, `P.dpr()` for canvas size, `P.gl(canvas)` (null = draw 2D / CSS).
5. Nothing in `tools/build_web_dashboard.py`, `jarvis/apps.js` or the `olympus.js` APPS table.
