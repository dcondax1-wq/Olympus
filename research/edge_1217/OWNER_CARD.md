# Owner card: night 2026-12-16/17 edge research (plain words, for the lead to send)

| What | Result |
|---|---|
| Why NQ "has nothing left" | Tens of thousands of NQ rule tests were really ~15 ideas on ONE market; NQ flipped between 2026 and 2021-25, so every NQ idea flips with it. An outside lab testing ES/NQ/RTY/YM + 30 futures since 2010 finds the same thing. |
| What DOES work, from outside proof | Breakout / momentum styles in markets that are moving a lot right now, spread over several markets. Example: the noise-area rule we already proved real on NQ (+$64k over 2021-25, +$25k in 2026 at $500 a trade) reached Sharpe 1.65 when its authors ran it on 33 markets at once, vs 0.60 for one market. One market alone is too lumpy for a $2,000 floor; a basket is not. |
| Best new markets at MFFU | Crude oil micro (MCL, $1.16 a round trip, moves opposite NQ in 2026) and gold micro (MGC, $2.20, max 3 on a 25K / 5 on a 50K). Not Dow / Russell (they move with NQ). No Treasuries at MFFU. |
| Crude oil proof | Published: crude breakouts from the open earned +13 to +36 basis points a day out of sample (57-67% winners), but only when crude is volatile. Crude in 2026 is very volatile ($60 -> $114 -> $78). |
| Order flow | The order-flow tests so far used 53 days. Your PC holds about 313 days of NQ ticks plus ES ticks (ES = the deep book order-flow pros prefer). That is the other untested gold mine. |
| Tested tonight and dropped | 10:00 ET "news drift" (worked 2021-25, gone in 2026); NQ + ES basket (they move together); more TPO / Dalton / indicator rules (0 pass). |

**3 steps (your hands only):**
1. On the PC in NinjaTrader, export 1-minute data from 2021-01-01 to today for `MCL ##-##` and `MGC ##-##` (same clicks as
   `docs/OTHER_MARKETS.md` steps 1-4, about 10 minutes each), then run:
   `python -X utf8 tools/other_markets.py MCL --comm 1.16`
2. Same for gold once its export is in the `data` folder: `python -X utf8 tools/other_markets.py MGC --comm 2.20`
   (`--comm` = MFFU's real round trip from its instrument list; the tool's default $2.40 was an estimate.)
3. One-time GitHub sign-in so the PC's order-flow days reach the cloud: `python -X utf8 -m engine.ofgitpush --signin`

Nothing live changes from this; every idea still has to pass the usual proof (2026 halves + 2021-25, costs in) before a yes / no
card. Full list: `research/edge_1217/CANDIDATES.md` (22 ranked ideas + 3 tested or not tradable at MFFU), markets and data: `research/edge_1217/MARKETS.md`.
