# SHAPES: the `visual` every kind takes (HOLO, 2027-01-01)

Put it on your reply: `{ text, say, visual: { kind, title, unit, data, from, id? } }`. Nothing else to call. It stands in light in front of the core, he can turn it, tap a part, pull it apart, put it side by side and flick it away.

**Rules, short**
- `kind` and `data` decide the object. `title` = what it is, under 40 letters. `from` = where it comes from ("Your planner", "Open-Meteo"). `unit` = `'$'`, `'%'`, a word, or `''`.
- Numbers are numbers (`84`, never `"$84"`). Missing = leave it out. Never guess one, never round it: no number = a dash or no part, an object that has nothing = no picture (return no `visual`).
- All text is plain text, short: names under 30 letters, a line under 60. No HTML, no outside picture or link.
- `id` (any text): the next visual with the same `id` **changes the object that stands there** instead of bringing a new one. Use it for a job that runs, a score, a list he just ticked.
- Anything private: `private: true` on your **reply**, as always. The picture is drawn on the phone and goes nowhere.
- A list of things = `data.items` with the same fields as one. One row or many: the kind is the same. He can open a row; your own inside: `data.into = [visual or null, one per row]`.
- While no reply is asked for (a job finished): `dispatchEvent(new CustomEvent('jarvis:show', { detail: visual }))`.
- JavaScript parts: `jarvis/chain.js:228` lets only the old kinds through until the join wires line 1 of `holo.md`. `jarvis:show` and Python tools work without it.
- Python tools: return `"visual": {"kind": ..., ...}` in the result; it is picked up as it is.

## New tonight
| Kind | For | `data` (`?` = may be missing) |
|---|---|---|
| `bill` | one bill, or all of them by day | `{ name, amount, due?: 'Jan 9', days?: 8, state?: 'due'\|'late'\|'paid', every?: 'month', note? }` or `{ items: [the same], total? }` |
| `deal` | a client on the way to paid | `{ name, value?, stage: 2, stages?: ['Found','Written','Talked','Offer','Signed','Paid'], next?, when? }` or `{ items: [the same], stages? }`. `stage` counts from 0 |
| `person` | who somebody is | `{ name, role?, rows?: [['Promised','the draft by Friday'], ...], when? }` |
| `place` | where it is, how far | `{ name, lat, lon, sub?: 'Portugal', rows?: [['Time there','2:10 AM']], from?: { name, lat, lon }, far?: '3,360 mi' }`. Without `from` the globe turns to it |
| `game` | a score, or the next game | `{ sport: 'basketball'\|'football'\|'soccer'\|'baseball'\|'hockey'\|'tennis'\|'', home: { name, score? }, away: { name, score? }, state?: 'Final'\|'3rd quarter', when?: 'Sat 7:30 PM', league? }` |
| `howto` | how to do something, a recipe | `{ items: ['Turn the water off', ...] or [{ t, sub? }], at?: 0, need?: ['wrench','bucket'] }`. He says "next" or taps: the next step comes forward |
| `versus` | two things against each other | `{ a: 'Name', b: 'Name', rows: [{ k: 'Price', a: 799, b: 899, unit?: '$', best?: 'a'\|'b' }, { k: 'Battery', a: '27 h', b: '29 h' }], best?: 'a'\|'b' }` |
| `job` | work that runs without him | `{ name, state: 'waiting'\|'running'\|'done'\|'failed', on?: 'Mac', steps?: [{ t, done? }], pct?, when?, note? }` or `{ items: [the same] }` |
| `file` | a file, or what was found | `{ name, type?: 'pdf', size?: '2.4 MB', where?: 'Downloads', when?, lines?: ['first words'] }` or `{ items: [the same] }` |
| `paper` | invoice, offer, agreement, receipt | `{ type: 'Invoice', to?, no?, lines: [['Website', 1500], ['Care, month 1', 79]], total?, due?, missing?: ['your address'] }` |
| `mail` | a draft he sends himself | `{ to?, subject, lines: ['first line', ...], missing?: [...] }` |
| `site` | a shop's website, checked | `{ name, score?: 0-100, checks: [{ n: 'Fits a phone', ok: true\|false\|null }], note? }` or `{ items: [{ name, score, note? }] }` |
| `fact` | one answer: a height, a year, an age | `{ big: '29,032 ft', label: 'Mount Everest', rows?: [['In meters','8,849 m']] }`. `big` is text here, exactly as he should read it |
| `media` | film, series, song, book | `{ type: 'film'\|'series'\|'song'\|'book', name, by?, year?, rows?: [['Runs','2 h 14 min']] }` |
| `word` | a word and what it means | `{ word, kind?: 'noun', say?, means: ['...'], other?: '...' }` |

## There since 12-30, still right
| Kind | `data` |
|---|---|
| `weather` | `{ place, now?, days: [{ d: 'Thu', low, high, rain?, word: 'light rain' }], at?: 0 }` |
| `hours` a day on a line, `day` as a ring | `{ marks: [{ t: '9:00 AM', end?, label }], free?: [['13:00','15:00']], now?: '8:10' }` |
| `weekdays` / `month` | `{ days: [{ d: 'Mon', n: '4', today?, items: [{ t?, label }] }] }` / `{ ym: '2027-01', today?, days: { '2027-01-09': { n, label } or { v } } }` |
| `compare` rows with bars / `bars` / `line` | `{ items: [{ name, value, max? }], best?: 0 }` / `{ items: [['W1', 120]] }` / `{ points: [['Mon', 120]] }` |
| `split` parts of a whole / `gauge` / `path` to a goal | `{ parts: [['Rent', 900]] }` / `{ value, min, max, words? }` / `{ start, now, goal, floor? }` |
| `timer` / `until` / `clock` | `{ ends: ms, seconds, name }` / `{ days: 9, to: 'Sat Jan 9' }` / `{ now: '2:10 AM', words? }` |
| `list` / `steps` / `table` / `timeline` | `{ items: [{ t, done?, sub? }], word? }` / the same / `{ head?, rows: [[..]] , best? }` / `{ items: [{ day: 'Fri Jan 8', t, n: 7 }] }` |
| `doc` / `sum` / `photo` | `{ name, lines: [] }` / `{ steps: [['12 x 4','48']], result }` / `{ src: data: or blob:, marks?: [{ x, y, w, h, label }] }` |
| `funnel`, `leads`, `trade`, `candles`, `levels`, `run` | see the top of `renaissance/jarvis-holo-kinds.js` |

Try yours: open `renaissance/more.html`, in the console `dispatchEvent(new CustomEvent('jarvis:show', { detail: { kind: 'bill', title: 'Phone bill', unit: '$', data: { name: 'Phone', amount: 84, due: 'Jan 9', days: 8 } } }))`. Nothing happens = a field is wrong: `(await import('./jarvis-holo.js?v=3')).build(visual, 370, 260)` is then `null`.
The new kinds are drawn from branch `night-0101-holo` on (joined with everybody at 2 AM); on the base branch they show nothing and break nothing.
