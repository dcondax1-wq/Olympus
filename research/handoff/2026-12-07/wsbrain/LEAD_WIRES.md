# day-wsbrain: what the lead wires (helpers never edit sw.js, tools/build_web_dashboard.py, jarvis/apps.js, the olympus.js APPS table)

1. **sw.js: nothing required.** The card is two new files on an existing page (nq/market.html links `wsbrief.css?v=1` and
   `wsbrief.js?v=1`); nq/market.* are not in the SHELL list today, so no cache bump is needed. If the lead wants the card offline,
   add `nq/wsbrief.js?v=1` + `nq/wsbrief.css?v=1` next to the Market Brain files and bump `CACHE`.
2. **No new app**, no apps.js / APPS row (focus rule: no new apps). The card lives on the existing Market Brain page.
3. **Publish** after landing so the phone gets nq/market.html + nq/wsbrief.* (publish-site skill).
4. **The PC side is automatic after the update**: tools/pc_report.wsbrain_kick starts the brief at 07:45-09:20 ET (pre) and
   17:20-23:30 ET (night); the core post carries `wb` (<= 200 B, dropped FIRST by _fit_core). It shows only real inputs: until the
   owner runs the setup line, the brief uses VIX / VXN / VIX3M / GEX / COT / calendar / NQ bars only.
5. **Owner's hands-steps** (put in STATE.md 'Waiting on the owner' if there is room; data only, not live money):
   - At the PC after 16:00 ET when flat: `python -X utf8 -m engine.wsbrain setup` (book recorder on + copied into NinjaTrader,
     Wall Street pack on). Then NinjaTrader > New > NinjaScript Editor > F5 once. LE_DepthRec is an AddOn: nothing to add to a chart.
   - Optional history for the W1-W4 test: NinjaTrader > Tools > Historical Data > Download ZN, 6E, CL, GC, RTY, YM, 1 Minute, from
     2021; Export tab -> `python -X utf8 -m engine.xmkt import-bars "<file>" --root ZN` (per file).
6. **Optional**: a Telegram / morning-brief line from `data/wsbrain.json` headline (tools/morning_brief.py has 5 tested lines; not
   touched here to keep the owner's message short).
7. **TESTED_AND_REJECTED / STATE.md**: STATE line suggestion: "Market Brain brief (day-wsbrain): display-only pre-open + night brief
   (bonds, dollar, oil, gold, Russell, Dow, VIX fut, VIX, GEX, COT, news, book) -> core 'wb' + Market Brain card; book recorder
   LE_DepthRec + Wall Street pack wait for the owner's setup line + F5; filters pre-registered (PREREG.md), first look ~Jun 2027."
