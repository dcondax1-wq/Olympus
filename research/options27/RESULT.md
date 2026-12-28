# Options: what our own tests and Cboe's free records say (2026-12-28, research only)

Owner 12-28: "What about options or option flow. I saw someone have a winning bot with that."

**1. Options data as a signal for NQ: already tested many times, never held.** Dealer gamma (GEX), DIX, skew, VIX term structure, OpEx week, variance premium: see
docs/TESTED_AND_REJECTED.md (12-20 to 12-26 waves, 12-07 quant hunt, 11-22 edge hunts B and C). Not repeated.

**2. Selling options: Cboe's own strategy indices** (daily, no trading costs in them, cash-secured, so no borrowing). `selling.py <folder>` rebuilds this.

| Jan 2007 - Dec 2026, 20 years | A year | Worst drop | Months up |
|---|---|---|---|
| Sell one S&P put a month (PUT) | 7.1% | -37.1% | 73% |
| Sell one S&P put a week (WPUT) | 4.2% | -28.6% | 66% |
| Covered call (BXM) | 5.9% | -40.1% | 69% |
| Iron condor (CNDR) | 0.9% | -19.7% | 65% |
| Iron butterfly (BFLY) | -2.0% | -54.9% | 47% |
| S&P 500, price only (dividends come on top) | 8.7% | -56.8% | 63% |

Last 10 years: PUT 8.1%, iron condor 0.9%, S&P 12.6%. Last 5: 8.3%, 3.6%, 9.2%.
Plain: the seller wins two to three months in four and still earns no more than just holding the index. A high win rate is what this trade always looks like before the bad month.
The indices hold Treasury bills under the puts, so part of the 7.1% is interest. They are monthly / weekly trades, NOT same-day (0DTE) options.

**3. Following "unusual options activity": not tested here.** Needs trade-by-trade options data, which is paid (no paid services). Outside: flow has some short-lived information (Pan and Poteshman);
the trades shown on CNBC 2014-18 earned nothing extra.

**Open, honest:** same-day S&P option selling after costs is not tested. No free history of same-day option quotes was looked for yet.
Nothing here is a strategy card. MFFU accounts are futures only; options would need the owner's own money and a broker.
