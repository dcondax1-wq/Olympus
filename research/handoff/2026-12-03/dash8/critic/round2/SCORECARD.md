# Critic v8 round 2 — 18:42 ET: origin/pc + 17 dash8 heads (no-PC-report fixture)

0 console errors, 1 WebGL, 11 stations. Same landing conflicts as round 1, plus x-cockpit.js now (lane side taken).
Fixed since round 1: holo top bar with ASK chip; Trade ends at the chart and the 260 px gap is gone; Command "NO P&L YET TODAY" hero + Updates
as one row; Perf hero on its own plate, head on glass; city plates flip at the right edge, level lakes dimmed.

| Screen | R1 | R2 | Still 2000s? |
|---|---|---|---|
| Command | 6 | 8 | Brain mini tile = two dim smudges + "No report" |
| Trade | 5 | 7 | Clean now; empty chart is tall (CLS rule) but reads as a waiting chart |
| Accounts | 7 | 7 | The money screen has no 3D at all; a glow smear runs through "1 FUNDED · ABOVE THE FLOOR" |
| Worlds | 8 | 8 | PD low plate now clipped at the LEFT edge ("D low 039.75") |
| Brain | 9 | 9 | 5 separate "no report / no data" messages; "Market window clos…" truncated |
| Core | 8 | 8 | Tower labels ~10 px; "over 1 day(s)" wording wraps |
| Market / Ports / Journal | 8 | 8 | unchanged |
| Perf | 7 | 8 | Hero plate works |
| System | 8 | 8 | Internal ids "ck.srv" / "ck.nt" shown above row names |

## 5 weakest spots (to lanes + lead)
1. Accounts: no 3D on the money screen; hero glow smear crosses its caption → accounts
2. Worlds: PD-low plate clipped at the left edge → worlds
3. Brain: 5 repeated empty messages + truncated tile → brain
4. System: dev ids "ck.srv", "ck.nt" visible → system
5. Command Brain tile: two dim smudges when silent; Core labels tiny + "day(s)" → brain / core
