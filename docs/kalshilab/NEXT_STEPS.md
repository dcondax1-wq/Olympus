# Next steps

1. **Run it on a schedule.** `python -m kalshilab run --minutes 3`, then commit the ledger and the page's files. One place at a time. Three or four times a day is enough to settle and to look for gaps.
2. **Measure how long a gap lasts.** The paper record's fill rate on the second look is the real test of the ladder idea. Until it has 30+ gaps, say nothing about its profit.
3. **Watch a short list more often.** A full sweep takes about a minute because public reads are limited. A second loop over only the events that were within 1c of a gap could look every few seconds.
4. **Capital release.** Kalshi returns part of the money on some every-NO sets early (`collateral_return_type` MECNET). Ignored now, which understates the return on capital.
5. **Maker orders.** Not modelled: a resting order needs a queue model and an adverse-selection test before any paper fill counts.
6. **Re-read the fee schedule PDF** (it answered 429) and confirm the 0.07 and 0.0175 rates at the source.
7. **Live orders.** Nothing to do until a strategy reaches level 4. Then: write a transport, test it on Kalshi's demo exchange, and the owner decides.
