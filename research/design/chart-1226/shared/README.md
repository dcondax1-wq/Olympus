# The candle reader (shared by the five chart mixes)
What one closed 5-minute candle did, in one plain sentence, from only what was known when it closed. It explains, it never predicts.

```html
<script src="../shared/history.js"></script>   <!-- the data; works from a folder, no fetch -->
<script src="../shared/reader.js"></script>    <!-- window.CandleReader, loads the data by itself -->
```
Node: `const CR = require('./reader.js').load(require('./history.json'))`.
**Time**: `t` is New York wall time as unix seconds, the same `T` as `FrontModel` (`real = t + 18000`). Days: 2026-11-20, 2026-11-25, 2026-12-22, 2026-12-23.

| Call | Gives |
|---|---|
| `CR.day(day)` | every closed candle of the day, read |
| `CR.at(day, T)` | the newest candle that had CLOSED at second T. Use this in a replay |
| `CR.near(day, t)` | the candle that holds second t (for a tap). Check `r.end <= T` in a replay |
| `CR.read(ctx, i)` | the same for your own or live bars: `{day, t0, bars:[{t,o,h,l,c,b,s,m1}], levels:[{id,name,px,from}], med}` |
| `CR.kindOdds(kind, 'day' or 'night')` | how often that kind went on its way for 30 minutes, next to any candle |
| `CR.touchOdds({id, side, hour, fast})` | first touches since 2021: past it or back one hour later, next to random prices. Every filter is optional |
| `CR.paths({id, side, hour, fast})` | those touches one by one: `{date, id, hour, fast, past, path()}` |
| `CR.clues(r)` | the short list behind a reading: `[{k, text, for: 1 up, -1 down, 0 neither}]` |
| `CR.reachOdds(r.size, part)` | how FAR the next 30 minutes went against the usual (`mid`, `lo` to `hi` = the middle 80%, `n`, `text`). Not which way |
| `CR.atlas(plans, px)` | ATLAS's furthest plan as 4 steps: `{lit, steps, next, to, gap, refused, text, plan}`. `plans` = `dayModel.plans(T)`. The step names differ for the London pullback. `refused` = its rules would skip it as it stands: say `text`, light nothing |
| `CR.history.years` | the same numbers year by year |

## One worked example
```js
const r = CR.at('2026-12-23', Date.UTC(2026, 11, 23, 9, 45) / 1000);
r.clock  // '9:40 AM'      r.o, r.c  // 27802.5, 27957.75     r.move // 155.25
r.range  // 180.5          r.med     // 89.625                r.size // 2.01  (times the usual)
r.flow   // {b, s, d: 876, pct: 0.067}                        r.kind // 'Breakout'
r.levels // [{id: 'pdh', name: "Tuesday's high", px: 27862, ev: 'broke', ...}, ...]
r.agree  // {h1: 1, m15: 1, m5: 1, m1: 1, up: 4, text: 'All 4 time frames point up.'}
r.text   // "Closed above Tuesday's high and 3 more levels: up 155 points, 2.0 times the usual size."
r.short  // "Broke over Tuesday's high, up 155"   (44 letters at most, for a tight spot)
CR.kindOdds(r.kind).text
```
## The rules (`CR.RULE`)
- **Usual size** = the middle range of the same clock time over the 60 sessions before. The day itself is not in it.
- **Levels** are the planner's own 12. One counts from the first candle that opens after it is known. `ev`: `broke` closed past it, `back` closed back past it within 3 candles, `poke` traded past and closed back, `near` came within a tenth of a usual candle. `worn` = closed across it 3 times in the last hour: listed, never used for the kind.
- **Kinds**, first match wins: *Soaked up* one side did 5%+ more, price went 12+ points the other way. *Breakout*, *Fake-out*, *Bounce* from the most important level met. *Big push* 1.5+ times the usual, body 60%+ of the range. *Tug of war* body under 20%. *Quiet* 0.6 or less. *Steady* the rest.
- The limits were set once, before any count. **Changed after a first look at the counts and at Dec 23**: "worn", and a dip back to a broken level is a Bounce, not a Fake-out. The words were wrong; the odds sat at about half both times.
- **Time frames** compare the close with the close 1 hour and 15 minutes earlier, the candle's own open, and its last minute.
## Limits: say these where they matter
- **Size does carry on, direction does not.** After a candle 2 to 3 times the usual size the next 30 minutes covered about 1.7 times the usual ground (9:30 to 4). That is about distance only: no trade comes from it.
- **These kinds do not predict.** Past counts sit at about half, like any candle. If `luck` is true, show "No real difference". If `n` is under 30, show the text and no percentage.
- Try many filters and one will look good by chance. Always show `n` and the random-price number beside it.
- Bought and sold: Dec 22 and 23 only from 9:30, Nov 20 and 25 all day. Else `r.flow` is null: say "not recorded". Soaked-up counts use about two months only.
- With recorded flow, `r.o/h/l/c` are the NQ trades; `data/NQ_5m.csv` holds the micro contract in December and can differ by a point (9:40 opened 27,803.50 there). Draw the candle from the file, use `r` for words.
- Old prices are shifted by the joined contracts. `paths` are distances to the level, in points, never old prices.
- Random prices sit as far away as real levels did on other days; some lie near a real level by chance.

Rebuild: `python -X utf8 build_history.py` (needs branch `of-days`, see its header). Test: `node tests/test_w26_c_brain.mjs`.
