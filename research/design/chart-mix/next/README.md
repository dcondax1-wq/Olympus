# What happens next (mode `next`)
When NQ comes to a level, every past first touch of that kind of level opens out of it as a fan: the real next hour, in points. Hours that went past the level are bright mint, hours that came back are quiet slate, for highs and lows alike (blue and coral stay with the candles). Beside the count stands the same count for a random price, then one verdict: No edge, More than luck, or Too few to say. Then the recorded day plays on and draws its own white thread over the fan, minute by minute.
It counts, it never predicts. No trade comes from it.

## What the screen does
- **The line** holds the answer and stands still ("Overnight high touched. Past 52 of 100 times, a random price 54. No edge."). Moving numbers live in the third block of the panel and change about twice a second.
- **The fan**: a soft glow of all past hours and 44 (phone) or 56 (desktop) of them as clear threads, picked evenly from the worst to the best. Glow, threads and bars split past / back exactly like the count. The bars on the right count where all of them ended.
- **A new touch takes the stage at once** and holds it for its hour and ten minutes more. An older hour that still runs folds into the small button on the chart ("London high, 40 min left"); a tap brings it back, "Back" returns. One candle that touches two levels names both.
- **Quiet hours** show the day so far: every touch with its time, points and dollars, then the untouched levels by distance. "Next touch" jumps to four minutes before the next first touch; if it is closer than that, the day plays on; if none is left, it goes to the end of the day. The button is there whenever nothing is being counted, so it never tells whether a touch will come.
- **Fingers**: a candle lights up and says what it did, a thread shows its day, a level's name, price or row asks about that level, press and hold reads price and time. A drag leaves the chart where the finger put it; "Back to now" stands beside the time slider.
- **The replay speed** is worked out only from what is known at that second (`NextLogic.pace`): slower the closer NQ is to an untouched level and while an hour is counted, quicker when nothing is near.

## The definitions (the same words stand in `build_hist.py`)
| Word | Meaning |
|---|---|
| Session | 6:00 PM to 5:00 PM New York time, named after the day it ends on |
| Data | `data/NQ_5m.csv`, 5-minute bars, 1,341 sessions, Oct 18, 2021 to Dec 23, 2026 |
| Day before's high / low | highest / lowest trade of the last regular session before this one (9:30 AM to 4 PM, at least 3 hours of it). Known from 6:00 PM |
| Asia high / low | 8 PM to midnight. Known from midnight |
| London high / low | 2 to 5 AM. Known from 5:00 AM |
| Overnight high / low | 6 PM to 9:30 AM. Known from 9:30 AM |
| First half hour's high / low | 9:30 to 10 AM. Known from 10:00 AM |
| First touch | the first 5-minute candle after the level is known that trades at it or beyond it. One per level per session |
| Not counted | price is already at or past the level when it becomes known (Dec 23: the night opened above Tuesday's high), less than one full hour left before 5 PM, or a hole in the bars |
| The hour | starts when the touching candle closes and ends 12 candles later |
| Went past / came back | the last trade of that hour is beyond the level / it is not. Exactly on the level = came back |
| Fast arrival | the touching candle was at least 1.5 times its usual size (high minus low, against the middle size of the last 60 sessions at the same clock time) |
| Same hour | the touching candle opened in that hour of the clock |
| Close to a level | within one and a half usual 5-minute candles of that time of day. A level that is already close stays so up to two, so the fan does not flicker |
| Level price | read off the candles that are drawn. From 9:30 AM on Dec 22 and 23 those are NQ while the planner's file is the micro, up to half a point apart |
| Random price | for each real touch, on each of the 30 sessions before and the 30 after it: start from the price at the clock time the level became known, go just as far away on the same side (scaled by how much the two sessions usually move in an hour), then first touch, then one hour. Prices closer than a tenth of a usual hour to a real level known at that moment are left out |
| Only earlier days | every count for a shown day uses only sessions before it, also the random prices |
| Too few to say | under 30 past touches (or under 30 random tries): no percentage is shown |
| Luck | the gap to the random price is called luck up to 2.8 standard errors. 2.8 and not 2, because ten kinds of level are looked at, and one of ten looks special by chance. Random tries share their days, so they count as an eighth |

## What the counts say (sessions before Dec 23)
Past in 100, against a random price: day before's high 54 / 49, low 51 / 47, Asia high 53 / 49, low 46 / 47, London high 48 / 50, low 45 / 48, overnight high 52 / 54, low 50 / 51, first half hour's high 57 / 54, low 49 / 48. **None is beyond luck**, also not in 129 filtered questions. A level tells where NQ is, not where it goes.

## Files
- `build_hist.py` -> `hist.js`: `python3 -I build_hist.py`, 7 seconds, reads the bars, never writes there. 9,129 touches with all 13 prices of their hour, 286,890 random prices as counts, one random path per touch for the picture. Packed in letters (the head of `logic.js` unpacks it), 635 KB.
- `logic.js` = `NextLogic`: `open(NEXT_HIST)` then `query(kind, {day, hour, fast})`, `day(frontModelDay)`, `now(day, T, pick, stay)`, `pace(day, T)`, `next(day, T)`, `sample(...)`. No drawing, runs in node.
- `fan.js` = `NextFan`: the light (WebGL2, one buffer and one small glow picture per set, built once). A thread runs in straight pieces through its real 5-minute closes and never shows a price beyond them. It also turns the volume wall down while a fan is open and takes the red out of it.
- `mode.js`, `mode.css`: camera, words, panel, fingers. Every word on the chart gets its place before anything is drawn: never on another word, on a candle only when nothing else is left, and it glides instead of jumping. A level that finds no room for its name is not drawn; the list still has it.
- Two small hooks in `shared/`: `ch.grow = true` (the candle that is still open ends at now and grows) and `Mix.modes.<id>.start(app)` (the second at which a picked day opens; here two minutes before its first touch of regular hours).
- `test.js`: `node test.js`, 12 seconds.
- `work/`: checks in a real browser (under the browser lock): `fit.js` every text of the panel in 360 moments, nothing cut; `motion.js` every frame while a day plays: jumps, blinks, words on words; `black.js` single dark frames; `taps.js` everything a finger can do; `shots.js`, `strip.js` pictures. The other files there are older.

## What the test proves
1. Eleven first touches worked out by hand from typed-in raw rows: every kind of level, 2021 to 2026, seven went past and four came back, two of them on the Monday after the clocks changed.
2. A second count written separately (own New York clock, own code): all 9,129 touches with all 13 prices, and all 286,890 random prices, the same.
3. The file cut off at each shown day and counted again: the same counts, so nothing of that day or later is in them.
4. The page's own levels and touches on the four days are the ones counted. With every later candle changed by 400 points, nothing shown at that second moves (151 moments).
5. The shared candle reader, written by someone else, ends the same way on all 8,917 touches both list.
6. The hours add up to the whole, the fast ones are a part, under 30 is never a percentage.
7. The stage: all 22 first touches of the four days get their fan in the second they happen. With every later price changed by 400 points up or down, the replay speed and the stage stay the same (397 moments). "Next touch" is right from every minute of the four days. Level prices are the highest and lowest of the drawn candles. "The first touch since" is true for all 22. Threads split past / back like the count beside them. No level beats a random price by more than luck on any of the four days.

## Limits
- Old prices are joined contracts, so past days show only their date and points, never a price. The points are raw: 50 points in 2022 were a bigger share of NQ's price than 50 points today.
- The shared reader starts on Nov 29, 2021, uses 20 random prices per touch and another rule for "fast", so its counts differ a little (overnight high 415 of 803 there, 428 of 825 here).
- When two levels are touched by the same candle, the more important one takes the stage: day before, overnight, first half hour, London, Asia. The other stays in the list and can be tapped.
- Random mode draws one random path per real touch. The percentages use all of them.
- The three buttons (hour, fast arrival, random price) work while a fan is open. The hour is the hour of the level on the stage, and every row of the list then counts that same hour.
- A row of a level nobody touched yet keeps its counts, because they are about past days. The numbers of the shown day itself appear only after they happened.
