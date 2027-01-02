# A pack: everything one trade's website says, without a key
One file per trade, `export default { ... }`, plain data, 7 to 11 KB. `roofer.js` is the model. Words in braces are filled in: `{name}` `{town}`; in a `why` also `{rain}` `{snow}` `{hot}` `{cold}` (days a year).

| Field | What |
|---|---|
| `id`, `say`, `thing` | `'roofer'`, `'roofing company'`, what it is about in one word (`'roof'`) |
| `town` | the town assumed when he names none (big, well known, fits the trade) |
| `names` | 3 made-up names that sound like a real, good business, no famous brand, no person's full name |
| `hero` | `h`: 3 headlines, 3 to 8 words each, about the customer's life, not about "quality"; `sub`: 2 sentences, 25 to 40 words, with `{town}` |
| `go`, `call` | the main button (2 to 5 words, a verb), the second one |
| `strip` | 4 short promises any good one keeps, 2 to 5 words |
| `about` | `h` (a statement), `p`: 2 paragraphs, 40 to 60 words each. No years, no founders, no awards, no numbers of customers |
| `svc` | `h`, `p` (1 sentence), `list`: 6 of `{ n: name, t: 2 or 3 sentences (30 to 50 words) that say what is done and when you need it, from: '350', per: '' , i: icon }`. Prices are examples; the page marks them |
| `steps` | `h`, `list`: 4 of `[title, 1 or 2 sentences]`: what happens from the first call to the end |
| `why` | `h`, `list`: 4 of `[title, 2 sentences]`: only what is true of any good one in this trade (how it works, never how great it is) |
| `more` | 3 or 4 sections he did NOT ask for, the reason this page beats the others. See types below. Each has `id`, `type`, `label` (menu word), `what` (4 to 9 words), `why` (`{ any: '..', rain: '..', snow: '..', hot: '..', cold: '..' }`, one sentence each, `any` always, the others only where the weather is the reason), `h`, `p` |
| `calc` | the working price calculator: `h`, `p`, `fields`, `base`, `note`. Fields: `{ k: 'per', q, min, max, step, start, unit, rate }` a slider, adds value x rate; `{ k: 'rate', q, opts: [[label, rate], ..] }` sets the rate of the slider; `{ k: 'x', q, opts: [[label, factor], ..] }` multiplies; `{ k: 'plus', q, opts: [[label, dollars], ..] }` ticks that add. 3 or 4 fields, a believable total in US dollars for the start values. `per: 'visit'` or `'month'` when it is not a one-time price |
| `gal` | `h`, `caps`: 6 captions of 2 to 6 words |
| `area` | `h`, `p` (2 sentences) |
| `faq` | 7 of `[question a real customer types, answer in 2 to 4 sentences that really answers it]` |
| `form` | `h`, `p`, `what`: 5 or 6 choices, `ask`: the question above the free text |
| `hours` | example hours `[['Mon to Fri', '8 AM to 5 PM'], ..]`, 2 to 4 rows, every day covered once |
| `team`, `offer` | only used when he asks: `offer: [title, sentence]`, `team`: 3 roles (`'The one who answers the phone'`), never names |

## Types of `more`
- `first` what to do right now: `list`: 3 or 4 of `[short order, 1 or 2 sentences]`
- `checks` signs or a checklist he can tick: `list`: 6 or 7 of `[sign, 1 sentence what it means]`, `end`: one sentence for "how many did you tick"
- `season` the year: `list`: 4 of `[Spring, Summer, Fall, Winter, each 1 or 2 sentences]` as `['Spring', text]`
- `compare` a table: `cols`: 3 or 4 headings, `rows`: 3 to 5 of `[name, cell, cell, ..]`, short cells
- `pick` "which one do I need": `list`: 4 to 6 of `[what the customer says, the service to take, 1 or 2 sentences why]`
- `board` a menu or price board: `groups`: 2 to 4 of `[group, [[name, few words, price], ..3 to 6]]`
- `plan` a week: `rows`: of `[day, [[time, what], ..]]`
- `care` how to look after it: `list`: 4 to 6 of `[when, 1 or 2 sentences]`
- `band` one strong thought in large letters: `h` only, up to 18 words, and `p` of 1 sentence

## Rules of the words
Plain, warm, exact American English, second person. Short sentences next to longer ones. Concrete things (a magnet over the lawn, a photo of the chimney) instead of praise. Never: reviews, licences, insurance claims, "family owned", "since 19..", "best", "top rated", "trusted", "we are passionate", "look no further", "elevate", "seamless", guarantees with numbers, real people or companies, medical or legal promises. No em dashes, no exclamation marks, no emojis, no "not just X but Y". Facts about the trade must be true and safe (gas smell: leave and call the gas company; water and power: switch off only when dry and safe).
Icons `i`: home, drop, bolt, flame, snow, leaf, tree, brush, hammer, wrench, truck, box, car, key, lock, shield, sun, moon, clock, calendar, camera, heart, star, cup, bread, pizza, fork, glass, scissors, razor, tooth, paw, bone, dumbbell, flower, book, pen, music, ball, chat, phone, map, search, check, ruler, spark, people, bag, shoe, shirt, ring, screen, code, mic, plane, rocket, hand, bath, bed, window, door, fence, broom, recycle, coin, scale, umbrella.
