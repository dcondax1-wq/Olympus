# Critic v8 round 1 — 18:04 ET: origin/pc + 17 dash8 heads (fixture = no-PC-report day)

0 console errors, 1 WebGL, no sideways scroll, dock = 11 stations. Bar: "3000 or 2000s?" vs Robinhood Legend / Apple Vision / a AAA game HUD.
**Landing conflicts** (lane side taken here): dash8-frame vs pc (v5.html, test_dash_frame.py); data files vs pc (core.json, liquidity_draws.json,
updates.json); x-cockpit.css also touched by dash8-features; x-journal.js also touched by accounts/cockpit/features/system; lab-style/lab-design
touched by both design and features. Lanes editing other lanes' files = landing risk.

| Screen | v8 | Verdict |
|---|---|---|
| Command | 6 | Core + rings + labels on satellites + landscape = 3000. Then a 330 px flat "No update yet" card; day $ "—" still a small bar |
| Trade | 5 | Next-entries ring good; then ~260 px of empty landscape (cockpit slot min-height 560 vs 305 content) before an empty chart; 4 old v5 cards below (battle = 1,739 px) |
| Accounts | 7 | Readable hero now; unchanged since v7 — the one screen with no new 3D |
| Worlds | 8 | NQ City (bars as buildings, lakes, labels) is a genuine wow. Plates clipped at the right edge ("not reporte", "PD hi 27,61"); 2 diagonal beams cut the scene |
| Brain | 9 | 3D brain with LIT/ATLAS lobes + News/Market/Risk nodes: the best screen |
| Core | 8 | Research district towers = strong. Tower labels 9-10 px and crowded; gold vs violet towers unexplained |
| Market | 8 | Weather + plates readable now |
| Ports | 8 | Fiber bay unchanged from v7 (fine) |
| Journal | 8 | Time tunnel clean now |
| Perf | 7 | 3D P&L surface is good; the +$3,132 hero sits on a terrain hill with no backdrop, and a gold arc crosses the title |
| System | 8 | 3D rack + NO SIGNAL list: no more void |

## The 5 weakest spots (sent to lanes + lead)
1. Trade: 260 px dead gap (cockpit min-height 560 reserved for an open trade on a flat day) + 4 legacy v5 cards under the chart (battle 1,739 px). → cockpit / frame
2. Top bar on every screen: still flat grey pills "NO DATA" / "PC —" (only bracket ticks at the bottom). First thing seen = 2000s. → frame
3. Command: 330 px flat "No update yet / Waiting for the first PC report" card (x-updates) right under the hero. → system (updates) / frame
4. Worlds NQ City: label plates clipped off the right edge, two diagonal beams slicing the city. → worlds
5. Perf: hero +$3,132 drawn over a bright terrain hill (no backdrop), gold arc across the title. → perf / gl
