# night-holdclose: what the lead wires (2026-12-07)

Branch `night-holdclose`, not pushed. Helpers do not touch sw.js / build_web_dashboard.py / jarvis/apps.js / the olympus.js APPS table.

## Must wire
1. **sw.js (root `tools/web_public/sw.js`)**: bump the cache version. `index.html` now loads `main.js?v=w15n` (was w15m: Remote >
   Flatten / Stop now show "Hold or close?" first and hide the command until "Close anyway" is ticked).
2. **sw.js precache / NQ app**: new files on the NQ home, loaded after the page's load event:
   `nq/hcmodel.js?v=1`, `nq/hccards.js?v=1`, `nq/hccards.css?v=1`, `nq/holdclose_table.json` (no ?v, refreshed by
   `python -X utf8 research/holdclose/build_table.py`). Root Remote page also fetches `nq/hcmodel.js?v=1` + `nq/holdclose_table.json`.
3. Nothing for the APPS table / jarvis apps (no new app; three cards on the NQ home: `#hcCard`, `#payRing`, `#missCard`).

## PC side (ships with the normal PC update, no wiring)
- `tools/pc_report.py`: new ext block `"hd"` (~120 B, EXT_LAST right after `"pr"`): `hc` = this month's hand-close $ (from
  `data/handclose.json` totals.month), `dn` = `engine/uptime.month_down` of `logs/uptime_pc.json` + `ref` (order problems this month).
  Its downtime hours are not ext "news" (no extra ntfy posts).
- `tools/handclose_cost.py`: totals gain `"month"` (ET calendar month).
- `engine/account_box.py`: `GET /add-account/holdclose` (behind link_why, read only, `engine/holdclose.build`); the Control
  list's **Flatten** now shows the panel + "HOLD" / "Close anyway..." + a second confirm. KILL / Stop unchanged (emergency path stays fast).

## Honest notes for the owner
- The owner's real closes on 12-04 were done in NinjaTrader / the MFFU app: no page of ours can intercept those. The cockpit is on
  the NQ home (read it before closing anywhere) and gates our own two close buttons (Remote Flatten, PC Control Flatten).
- The odds use the 2026 backtest (live rules picked on 2026 H1, checked H2; H2 alone agrees: from +1R, ~50% target, +1.1R give-up).
  In 2021-25 (strategies near flat) holding vs closing was about even: the table carries both; the page says which it uses.
- Missed $ = in-window hours (PC silent + bot stopped + NT feed stale) x the 2026 backtest $/session-hour (LIT $14.32, ATLAS $11.15
  at the backtest's live sizing). Estimate, said so on the card. Needs the PC update to start posting "hd" (card hidden until then).

## Tests
`python tests/run_area.py nq` (adds `handclose_cost`, `holdclose_cards`) and `pc`. Standalone: `python -X utf8 -m tests.test_holdclose_cards`.
