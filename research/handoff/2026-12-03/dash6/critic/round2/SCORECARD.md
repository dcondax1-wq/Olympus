# Critic round 2 — LIVE page, real data (10:21 ET)

Page: https://dcondax1-wq.github.io/nq/v5.html (lead's publish 2, pc ee10b891c). 390x844 DPR 2 + 1440, no fixture: real PC post (6-7 min old).
0 console errors, 0 page errors, 1 WebGL context, no sideways scroll, dock in brief order. **P0 from round 1 fixed** (top bar at the top on all 9 sections).
Tool: `python tools/dash_shots.py --round 2 --live <url>`.

## The 3 most visible issues
1. **Serif card titles everywhere.** "Next entries", "Mind", "Thought stream", "Session clock", "Feed health", "Patch bay", "Funded room", "Builder 50K",
   "Journal", "Live vs backtest", "Stats", "System", "NQ · 5 min" render in Iowan Old Style (olympus.css `--oly-display` on headings). It looks like a
   newspaper inside a HUD and breaks the type system. Fix (design): x-design sets `font-family: var(--x-font)` on its card/sechead titles (or sets
   `--oly-th-display` on `.x-root` / `[data-nqf]`).
2. **Top bar overflows at 390.** 5 pills (logo · ◎ · -$424 · DONE · "PC 6m · 4 arm…") run off the right edge on every section; "armed" is cut. (frame)
3. **Big empty 3D boxes**: Ports "Patch bay" (~550 px dim blob, no ports drawn) and System (~400 px gap between Machine health and the list).
   Perf's ribbon does draw now. (ports, system, gl)

| Section | R1 | R2 | One line |
|---|---|---|---|
| Command | 6 | 8 | Clean: Today −$424 hero, 4 account rings, Brain + Ports tiles. Ring % labels fine; Brain tile's 2 orbs are tiny/unclear |
| Trade | 7 | 6 | Ring + "LIT done for today" + NQ price good. LAST TRADE card: "-1.0R" renders as a vertical column of characters, 200 px black gap above −$426, monospace salad |
| Accounts | 7 | 8 | $1,000 funded-room hero + 2x2 tiles + Builder vault with big room ring: best section. "TRADED DAYS 6 of 1" reads wrong; "4 · 4 armed" gold top-right odd |
| Brain | 7 | 7 | Particle brains are stunning. "Armed"/"Done today" labels sit on top of the particles; 22 px prose line under the tiles; Setups "—" next to "0 skipped · 0 blocked" |
| Market | 7 | 8 | Roll row, ring, LIT/ATLAS rows, 2x3 legend: tidy. Serif "Session clock" title |
| Data Ports | 5 | 6 | Hero "9 of 15" + pills good, grouped rows good. Patch bay = empty 550 px |
| Journal | 6 | 5 | Still clipped on the right at 390 (WIN RATE tile full-width, PF gone, chips cut, "OCT" axis), 250 px empty hero chart with 2 red bars. 2 emoji in the old storyCard |
| Perf | 6 | 8 | Equity ribbon draws, +$3,132 hero, stat tiles with sparklines. 10 emoji below come from the OLD waCard (frame's), not x-perf |
| System | 5 | 7 | Health ring "7 min PC seen", 7/7 OK, rows with LIVE chips. 400 px empty gap mid-screen |

## Cross-section
- Old v5 cards still inside v6 sections carry emoji: Perf → waCard (📅😌🔑📰⚡🏛🔱🔄), Journal → storyCard (🟢🛑). Frame: move them to More or drop.
- Truth to qa (real data, same screen pair): Command/Accounts Today −$424 vs Trade "NinjaTrader day −$424" OK; but Journal "+$2,619 net of 18 trades"
  vs Perf "+$3,132, 19 trades": needs the one-line "why" visible.
- Age chips: consistent now (grey/green dot + "6 min"), one red "STALE 10:15" on Trade's Next entries card while the PC post is 6 min old: check its rule.
