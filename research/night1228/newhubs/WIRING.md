# Wiring for the lead: four new hubs (lane newhubs, 12-28)

The two input files are here too, as neutral copies (cash 58990ed4, small 1595ab76). If they go missing the builders keep the last good page file
and say so. `smallacct` also reads `research/night1228/small/facts_futures.json` (the normal prices).
`tools/hubs/nightly.py` is already changed here (four names after "barrel").

## 1. `renaissance/rooms.js`
```js
      { "t": "Money soon", "d": "Real ways to get cash in 7, 30 and 60 days", "href": "hubs/cash.html", "g": "You and your business", "added": "2026-12-28" },
      { "t": "Small accounts", "d": "One dollar into each small account, and what comes back", "href": "hubs/smallacct.html", "g": "You and your business", "added": "2026-12-28" },
      { "t": "Bitcoin clock", "d": "Which hour, weekday and big move matters, with luck marked", "href": "hubs/btcclock.html", "g": "The world", "added": "2026-12-28" },
      { "t": "The pull", "d": "Gold, oil and copper, and how hard the funds lean on each", "href": "hubs/metals.html", "g": "The world", "added": "2026-12-28" },
```

## 2. `jarvis/reach.js`
Rows (next to `cryptopulse`):
```js
  ['cash', 'data', 'Money soon', 'renaissance/hubs/cash.html', ['money soon page', 'quick cash page', 'fast money page'], ['money soon', 'quick cash'], ['nq/hubs/cash.json'], 'real ways to get cash in 7, 30 and 60 days'],
  ['smallacct', 'data', 'Small accounts', 'renaissance/hubs/smallacct.html', ['small accounts page', 'small balance page'], ['small accounts', 'small prop accounts'], ['nq/hubs/smallacct.json'], 'one dollar into each small account, and what comes back'],
  ['btcclock', 'data', 'Bitcoin clock', 'renaissance/hubs/btcclock.html', ['bitcoin clock page', 'bitcoin hours page'], ['bitcoin clock', 'bitcoin hours'], ['nq/hubs/btcclock.json'], 'which hour and weekday matters for bitcoin, with luck marked'],
  ['metals', 'data', 'The pull', 'renaissance/hubs/metals.html', ['gold and oil page', 'metals page'], ['the pull', 'metals and oil'], ['nq/hubs/metals.json'], 'gold, oil and copper, and how hard the funds lean on each'],
```
Add `'btcclock', 'cash', 'metals', 'smallacct'` to `HUBS`. In `SAY`, the file already holds the sentence:
```js
  btcclock: (j) => j.one, cash: (j) => j.one, metals: (j) => j.one, smallacct: (j) => j.one,
```

## 3. `docs/WHERE_EVERYTHING_IS.md`
```
- Money soon - real ways to get cash in 7, 30 and 60 days - hubs/cash.html
- Small accounts - one dollar into each small account, and what comes back - hubs/smallacct.html
- Bitcoin clock - which hour, weekday and big move matters, with luck marked - hubs/btcclock.html
- The pull - gold, oil and copper, and how hard the funds lean on each - hubs/metals.html
```

## 4. The Data wall: `tools/hubs/wall_build.py`
Names (same place as `"cryptopulse"`):
```py
    "cash": ("you", "Money soon", "Real ways to get cash in 7, 30 and 60 days", "#7DF0C2", "#0B6B4A", "cash money fast shifts bank bonus offers"),
    "smallacct": ("you", "Small accounts", "One dollar into each small account, and what comes back", "#A9D6FF", "#1F5E96", "prop firm eval small balance mffu lucid topstep"),
    "btcclock": ("world", "Bitcoin clock", "Which hour, weekday and big move matters, with luck marked", "#FF8A66", "#B23A12", "bitcoin btc hour weekday crypto"),
    "metals": ("world", "The pull", "Gold, oil and copper, and how hard the funds lean on each", "#8FB8FF", "#2A55B8", "gold silver oil copper gas cot funds"),
```
Reader (one for all four), and four keys in `READ`:
```py
def f_one(i):
    d = load(DATA, i + ".json")
    return {"fact": re.split(r"(?<=\D)\. ", d["one"])[0].rstrip("."), "d": d["asof"]}

        "cash": lambda: f_one("cash"), "smallacct": lambda: f_one("smallacct"), "btcclock": lambda: f_one("btcclock"), "metals": lambda: f_one("metals"),
```
Then `python -X utf8 tools/hubs/wall_build.py --sync` (makes the small poster copies and wall.json).

## 5. Freshness strip: `renaissance/hubs/strip.js`, `STRIP_HUBS`
```js
  btcclock: { files: ['nq/hubs/btcclock.json'] }, metals: { files: ['nq/hubs/metals.json'] }, cash: { files: ['nq/hubs/cash.json'] }, smallacct: { files: ['nq/hubs/smallacct.json'] },
```
Until this is in, the only sign of old data is the date printed on each page.

## 6. Before / next
Order: Crypto pulse > Bitcoin clock > The pull > Small accounts > Money soon > The shopper. The four new pages already point that way. Optional:
in `cryptopulse.html` next = `btcclock.html` "Bitcoin clock" (now `dollar.html`). `wallet.html` can stay.

## 7. Tests, offline, build
- `tests/w26_hubs.json`: `{"id": "btcclock", "lane": "newhubs"}`, and the same for `metals`, `cash`, `smallacct`.
- `sw.js` has no list of hub pages, so no line is needed there; only its usual version bump with the ship.
- Test: `python -X utf8 -m tests.test_newhubs_1228` (its browser half runs with node).

## Good to know
- **Cash and Small accounts do not fetch prices.** They are read by hand on 12-28. The nightly run only drops offers past their last day. Someone must read them again: first dates Dec 31 (credit union), Jan 8 (Coinbase, Webull), Jan 12 (Wells Fargo).
- **Prices on Small accounts are normal prices** (Lucid $76: $0.98 back per $1). Only the two MFFU Builder rows stand at the price really paid. The builder stops if a discount code gets into the text, and Money soon stops if a place name does.
- The Money soon page file holds no local names (the cash lane's file is neutral now too).
- Bitcoin clock: Coinbase hourly candles since 2018, about 45 seconds a night. Raw candles stay out of the repo.
- The pull: CFTC positions (weekly) and World Bank month prices (CC BY 4.0, named on the page). No live exchange price anywhere.
- Small accounts: coins are only accounts tested with our own trades. Crypto accounts (coin flips) and own money sit in their own lists, because the numbers are not the same kind.
