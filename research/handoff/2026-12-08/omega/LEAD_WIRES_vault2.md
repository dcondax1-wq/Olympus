# LEAD WIRES: helper VAULT round 2 (branch night-omega-vault2)

Pages (all under `tools/web_public/omega/`, ES modules on kit.js; nothing in the kit or on the never-edit list touched):
- `aegis.html/.js/.css` AEGIS, risk intelligence §30 (art sq-terrain, nav `accounts`)
- `autopsy.html/.js/.css` AUTOPSY, trade forensics §28 (art sq-brain-dome, nav `trading`)
- `mirror.html/.js/.css` MIRROR, live vs simulation §48 #42 (art bg-pantheon, nav `trading`)
- new shared module `tradelib.js` (one merge of the published real trades + the PC's real accounts; AEGIS / AUTOPSY / MIRROR read it)
- `vlib.js` + `pcPost()` (the PC's 15-min post through pc_feed.js, the same loader and URL as olympus/truth.js); `vault.css` + chips,
  segmented control, meter, `.o-hero.v-scrim`
- test: `tests/test_omega_vault2.py` (static + Playwright; the PC post is served as an ntfy line by page.route; no network)

## Wiring the lead owns
1. **sw.js precache / app dir**: `omega/aegis.*`, `omega/autopsy.*`, `omega/mirror.*`, `omega/tradelib.js` (vlib.js / vault.css are already listed
   from round 1; their `?v=` moved to 2 on the new pages only). Art: `sq-terrain-512`, `sq-brain-dome-512`, `bg-pantheon-430/860` (all in omega/art).
2. **gate-catalog / gateway**: Aegis `omega/aegis.html` "risk across the real accounts", Autopsy `omega/autopsy.html` "every real trade, opened up",
   Mirror `omega/mirror.html` "live vs the replay twin". Tiles: sq-terrain (Aegis), sq-brain-dome (Autopsy), tile-trading (Mirror).
3. **docs/OLYMPUS_MAP.md rows**: the three pages + the files below.
4. **Old pages -> new** (optional links): `aegis/` (the shield) <-> `omega/aegis.html` (the page links the shield); `trading/` -> `omega/autopsy.html`.
5. **Publish list**: every file below must stay published.

## Files each page reads (GET only)
- AEGIS: the PC post (board.lit / board.atlas cards, `nt` NinjaTrader rows, `k7`, `mf`, `at`, `life`), `trading/trades.json`, `nq/week_review.json`,
  `money/truth.json` (balances of accounts the post has no card for), `ledger/rules.json` (Builder max loss / day limit / max micros),
  `home.json` (`lit_extra.sizing` = LIT's room share; `board.atlas.micros.what` = ATLAS's "$600 daily loss" cap note), `nq/brief.json` (sizing text),
  `odeon/trades_lite.json`.
- AUTOPSY: `trading/trades.json` (src live), `nq/week_review.json` (weeks[].accounts[].trades + its note "why"), the PC post (`at`, board.trades,
  `mf` for coverage), `odeon/trades_lite.json` (MFE / MAE), `ledger/rules.json` (commission ESTIMATE).
- MIRROR: `nq/week_review.json` weeks[].twin (expected / matched / missed / extra / skipped rows), `trading/trades.json` + the PC post `mf` (each
  account's start day: a twin row from before an account existed is left out and counted).

## How the numbers are made (all from the files; labels on the page)
- Room: the PC's card where it has one (Zlarior 50K, ATLAS). The trimmed post has no card for Zlarior 25K #2 / Rapid 25K / Rapid 25K #2, so their
  room is an **ESTIMATE**: start + the PC ledger's best day close (`mf.eq`) - the $1,000 max loss = the trailing floor (checked: it gives the
  published floors of the 50K and ATLAS within about $1). The PC's own number wins when the post carries it again.
- Open position / today: NinjaTrader's own `nt` rows (F / L2 / S1, open $, realized today). The last-4 column is never read.
- One NQ move: open now = position x move x $2; "last real size" = the account's last real trade again (micros, stop), capped by its stop (SCENARIO);
  cap a trade = LIT 40% of the room inside the $1,000 day (lit_extra.sizing two_week room_f 0.4) and ATLAS min(room, $600) (its sizing note);
  the other three publish no $ cap: the page says "not published".
- AUTOPSY classes a loss only with the week review's own words ("the planned loss"); no file checks a loss against the rules, so every other
  loss reads "not classified". Coverage compares the listed trades with the PC ledger per eval account.

## Data problems found (fix at the source; the pages already guard)
- The PC post is trimmed (`accounts` null): no room / floor / day limit for Zlarior 25K #2, Rapid 25K, Rapid 25K #2. AEGIS estimates the room.
  Sending `accounts[].eval` (room, floor, dll, dll_used) again would make all five exact.
- `home.json` `board.lit.micros` (risk $470 at a 45.8-pt stop) is the **cloud paper twin's** sizing (balance $49,900), not the real 50K's: AEGIS
  does not use it. Worth renaming or moving it so no page reads it as real.
- `nq/week_review.json` is 5 days old (built Dec 3 10:31 ET): MIRROR / AUTOPSY mark it old. It still has `rapid3` ("Rapid EOD 25K #3", hidden) and
  counts **Rapid EOD 25K #2** "missed" twin trades from weeks before that account existed (Nov 9 - Dec 3): MIRROR drops rows before each
  account's start (17 rows tonight); the builder should do the same.
- The published trade lists miss real trades: Zlarior 50K's PC ledger is +$1,927 since Oct 19 but its listed trades add to about -$10
  (AUTOPSY "Not in the lists" shows the gap per eval account). The data branch's `live_trades` upload should carry every fill.
- The bot's R and $ disagree on ATLAS's Dec 4 trade (+1.99R, -$15.90, stop moved by hand): AUTOPSY shows both and says the $ is the money.
- `lite.at` cuts the exit word ("STOP (MOVED "); the board copy has the whole one ("STOP (moved by hand)"): tradelib keeps the longer.
- `trading/trades.json` names "Account acctb25k_2x" (the 25K #2's key); tradelib maps it to Zlarior 25K #2.
- Backtest replays end Oct 14 (LIT) / Oct 13 (ATLAS) and real trades start Oct 28: no shared days there. MIRROR uses the week review's twin instead.
