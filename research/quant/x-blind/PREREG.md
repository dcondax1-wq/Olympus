# x-blind: can Claude read an NQ chart better than chance? Rules fixed 2026-12-25, before any chart was read

Research only. Trading is off. No bot, engine, sizing or data file is touched. Checked first: `docs/TESTED_AND_REJECTED.md`, `ATLAS.md` and
`d-read` (a fixed statistics plan, bias = coin flip) hold no blind chart-reading test, so this is new.

## Sample
- `data/NQ_5m.csv` (NQ futures, bar opens, New York time). Eligible: 2021-10-18 to 2026-10-16, all 78 RTH bars today, the 3 sessions before at least
  75 RTH and 250 total bars, and 20 earlier sessions for the average range. 1,114 days qualify; 240 are drawn at random with a secret seed.
- 12 packs of 20. Days in one pack are 12 sampled days apart, so no chart shows another chart's result. Order shuffled. 10 of 20 are upside down.
- Prices: random base + (price - 10:00 price) x 1000 / average 20-day RTH range (known before today). No date, weekday, instrument name, news or true volume.
- Seen: 3 earlier sessions + today to 10:00 (30-min and 5-min candles as a picture, levels and bars as text, volume only relative to its 20-day average).
- Secret until graded: seed sha256 `8411cf4985a558eb5235f12f6c0f76c4b65e433a37a9a8697e98c96cda9c093c`,
  answer key sha256 `e0ea9d78df52bebcd5a25625e81957f3c68b763bf9233b2101f3be93f7f8a964`.

## Readers
12 fresh Claude subagents, one pack each, prompt = `READER_PROMPT.md` word for word, one attempt, no feedback. No retry for a bad answer; a pack is
rerun only if the reader crashed without writing answers. The key and the seed sit outside the packs and are not named in the prompt. The bars in `data/`
are on the same machine, so every tool call of every reader is audited from its transcript: a reader that touched anything outside its pack is
thrown out and reported. All answers are committed before the grader runs on them.

## Grading (`grade.py`, `common.py`; the same simulator for reader, random and opening range)
- Real 5-min bars from 10:00. Market orders fill at the 10:00 open. Limits and targets need 1 tick through. Stop and target in one bar = stop. A gap through
  the stop fills at the open. A limit's own fill bar cannot pay the target. Unfilled at 15:00 = no trade. Open at 15:55 = closed at that bar's close.
- 1 MNQ, $2 a point, $2.90 a round trip (1 tick slippage each side included). R = net $ / $ risked at the filled entry.
- Outside the order rules = thrown away, counted as "invalid".

## Next to it
- A. Random (PRIMARY p): the reader's own orders with a coin flip for the side (entry, stop and target reflected around the last price), 10,000 times; one-sided p on mean net R.
- B. Wrong chart (second p): the reader's own orders dealt to the wrong charts, 10,000 times.
- C. Opening range: 09:30-10:00 range, first break after 10:00, stop at the other end, target 2R, out at 15:55; on all 240 days and on the reader's days.

## Pass = ALL of these
1. at least 60 trades; 2. mean net R and mean net $ above 0; 3. primary p < 0.05; 4. mean R above the opening range on the same days;
5. normal and upside-down charts both above 0; 6. no sign that the readers recognised the period.
Anything else = "no edge shown". Splits (years, long / short, confidence, order type, reader) are only described, never used to rescue a fail.
Size of what this can see: with ~200 trades and a spread of ~1.25 R, an edge of about +0.22 R a trade is found 4 times in 5; a smaller one can be missed.

## Recognition check (6)
After all answers are locked, readers 1, 4, 7 and 10 are asked for each of their 20 charts: which year (2021-2026) and is it upside down?
Sign of recognition = year right significantly more often than always naming the sample's most common year, or upside-down right significantly more often
than 50% (one-sided binomial p < 0.05 each). All 240 "why" lines are also searched for years, months, dates and event names.

A pass here would only earn a forward paper test, never a live change.
