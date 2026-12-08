# LEAD WIRES: helper VAULT (branch night-omega-vault)

Pages (all under `tools/web_public/omega/`, ES modules on kit.js, nothing in the kit or the never-edit list touched):
- `midas.html/.js/.css` MIDAS, the private vault (art bg-midas, nav `more`)
- `briefing.html/.js/.css` ZENITH, the morning briefing (art bg-pantheon, nav `more`)
- `equinox.html/.js/.css` EQUINOX, sessions + world + calendar (art bg-atlas, nav `more`)
- `athena.html/.js/.css` ATHENA, the knowledge archive (art bg-athena, nav `intel`)
- shared by these four: `vlib.js` (etTime, evidence sheet, waiting, hiddenSlot, cents, hud, until, etEpoch) + `vault.css`
- test: `tests/test_omega_vault.py` (static + Playwright on fixtures via page.route, no network; OMEGA_VAULT_NO_BROWSER=1 skips the browser)

## Wiring the lead owns
1. **sw.js app dir / precache**: add `omega/midas.*`, `omega/briefing.*`, `omega/equinox.*`, `omega/athena.*`, `omega/vlib.js`, `omega/vault.css`
   (the art they use is already in `omega/art/`: bg-midas, bg-pantheon, bg-atlas, bg-athena, 430 + 860).
2. **gate-catalog / gateway**: four entries (the shared brief's list already names them): Midas `omega/midas.html` "the vault: real money only",
   Briefing `omega/briefing.html` "the morning briefing", Equinox `omega/equinox.html` "sessions, world, calendar", Athena `omega/athena.html`
   "the knowledge archive". Suggested tiles: tile-money (Midas), tile-plan (Briefing), sq-terrain or tile-cities (Equinox), tile-brain (Athena).
3. **docs/OLYMPUS_MAP.md rows**: the four pages + the files each reads (below).
4. **Old pages -> new** (optional nav links): business/truth.html -> omega/midas.html; clio/ and archive/ -> omega/athena.html;
   helios/ -> omega/equinox.html; the old Zenith home brief -> omega/briefing.html.
5. **Publish list** (`tools/build_web_dashboard.py` / gh_publish): every file below must stay published. Not published today (404) and used
   only when present: `omega/data/backlog.json` (Briefing "Top priorities": waits until it exists), `data/econ_calendar.json` (Equinox merges it).

## Files each page reads (GET only)
- Midas: `money/truth.json` (the five boxes; net = the file's net.usd), `home.json` hub.biz.payouts (the published first-payout rule: need_min, buffer, pay_min).
- Briefing: `home.json` + the PC status post via `olympus/truth.js` withPcFeed/accountsOf/extraOf, `money/truth.json`, `nq/brief.json`, `edge.json`,
  `nq/updates.json`, `trading/trades.json`, `clio/hub.json`, `nq/econ_calendar.json`, `olympus/sla.json`, `omega/data/backlog.json`.
- Equinox: `nq/econ_calendar.json` (+ `data/econ_calendar.json`), `nq/brief.json` (VIX / VXN band, bot entry windows), `nq/december.json` (roll day, holiday hours).
- Athena: `clio/hub.json` (works / leads / decide / rejected / writeups), `archive/index.json` (runs + rejected ideas). `research/hub.json` is NOT
  published (404 on the site), `clio/hub.json` carries the same items.

## Data problems found (fix at the source; the pages already guard)
- `money/truth.json` still lists the unbought **Rapid EOD 50K #3** slot (open.items "Rapid EOD 50K (#3)" + spent.questions). Midas / Briefing hide it
  (vlib.hiddenSlot); `tools/money/truth_build.py` should drop it.
- `nq/updates.json` carries `acct:rapid3`, `slot:empty` and a "Rapid EOD 50K" 7-day-clock line: Briefing filters them; the watch should stop writing them.
- `home.json` hub.biz.payouts row "Builder 25K" says stage planned / not_funded while ATLAS is funded: Midas uses only its rule numbers, not its status.
- The site's own PC feed (ntfy) did not answer from this sandbox, so Briefing fills accounts the PC feed did not carry from `money/truth.json` open
  rows (labelled "money file <time>"); on the phone the PC feed is the first source.
- `trading/trades.json` has an account named "Account acctb25k_2x" (a key, not a name): Briefing shows "LIT account" instead.

## Kit notes (not changed; page CSS covers it)
- A scene-glued HUD layer (`vlib.hud`: labels that follow kit.scene's cover + parallax math and fade as glass slides over them) may belong in the kit
  if other pages want labels pinned to the painting.
- `.o-page.v-thru` (vault.css) lets taps pass through the empty band where the painting shows, so HUD labels under the page are tappable.
