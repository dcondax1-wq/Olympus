# k-crypto, 2026-12-26: written before the first result was looked at
Only market lists, one sample market, trade paging and data formats were looked at before this file. Paper only.

**Settlement:** the simple average of 60 one-second BRTI prices in the last minute. BRTI is not free by the second, so Coinbase trades stand in for it, moved by the gap seen
at the previous settlement (15-minute markets: the strike IS the previous 60-second average, so gap = strike - Coinbase average of that same minute; known 14 minutes before we act).

**Costs in every test:** we pay the ask (or a real public print where the taker bought our side, at or after the order would arrive), fee 0.07 p (1-p) up to $0.0001.
**Luck:** days are redrawn whole (`kx.boot`); a claim needs: discovery > 0, check block > 0, range over all days above 0 after correcting for all variants (52 below), and a placebo at about 0.

## A. The last minute (16 variants)
- Markets: KXBTC15M and KXETH15M closing Nov 15 to Dec 26 (never used before; older studies end Nov 17: closes before Nov 18 are left out). Kept only if undecided at 60 s before
  the end: |Coinbase - strike| under 2.0 x the normal move of one minute (last 60 one-minute moves), known then. Seeded random order, BTC and ETH in turns, as many as the request budget allows.
- At s seconds before the end: known part = Coinbase each second so far + gap; rest = last price + gap; spread of the unknown part = sigma x sqrt(n^3/3)/60, plus the error of the
  stand-in measured on the discovery block without looking at Kalshi prices. Fair = normal chance.
- Order: limit at fair - fee - margin, either side, arrives d seconds after s. Filled only by the FIRST public print on our side in the 5 s after arrival, and only if its price is at or under our limit.
  One bet a market. If both sides qualify, the bigger edge at that print.
- s 45, 30, 20, 12; d 1, 3; margin 2c, 5c. **Primary: s 30, d 1, 5c.** Discovery: closes before Dec 8. Check: Dec 8 on.
- Placebo: the same rule with the gap and price path of the previous market's last minute of the other kind (fair shuffled inside the same strike distance), and the mirror (buying the other side).

## B. Daily markets, 5 PM New York (20 variants)
- KXBTCD and KXETHD events closing 17:00 ET, as far back as the budget allows, hourly quotes. Check block = the newest 40% of days.
- Fair = lognormal, no drift, sigma for the hours left = level (rms of the last 24 h / 7 d hourly moves, half each) x the usual shape by hour of the week from the 28 days before.
- B1 (10): at 20, 12, 6, 3, 1 hours left, buy the side with fair - ask - fee > 3c / 6c (ask-bid spread 5c or less, price 5c to 95c), every strike that qualifies, all strikes of a day are one draw. **Primary: 6 h, 3c.**
- B2 (10): at the same hours buy NO where YES asks 3 to 12c (long shot); buy the favourite asked 85 to 95c, either side.

## C. 15-minute markets by hour of day (12 variants), data already in the repo (Sep 17 to Nov 17, K4)
- Sigma = last 60 minutes x usual shape of the coming minutes by time of day (trailing 14 days). At 10 and 5 minutes left, margin 3c / 6c, quote of the same minute: 4. One-minute-late quote reported next to it. **Primary: 10 min, 3c.**
- At 8 minutes left, buy the favourite / buy the underdog, in four blocks of the New York day (0-8, 8-12, 12-16, 16-24): 8. BTC + ETH. Split Oct 29.

## D. Hourly ladders by hour-shaped volatility (4 variants), data in the repo (Oct 20 to Nov 10, B)
- At 25 and 10 minutes left, margin 3c / 6c, 5c spread or less, all strikes of one hour are one draw of that day. Split: first 60% of days / rest. **Primary: 25 min, 3c.**

Anything added later is marked "added after" and counted.

## Added 17:51 ET, after a look at the first 26 days of B and 24 markets of A (before any older day was fetched)
- **B2x, one frozen rule on days never looked at:** KXBTCD 5 PM events BEFORE Nov 15, every second strike ($500 grid), 20 hours left: buy NO at 1 - YES bid wherever YES asks 3 to 12c and the
  spread is 5c or less. Why it was picked: 1 loss in 137 bets in the first 26 days, the best of the 20 daily cells, so it needs new days. Passes only if the range over days is above 0 there. The same
  rule at 12, 6, 3 and 1 hours, and buying the 85 to 95c favourite, are shown next to it but cannot replace it.
  Outcome = the 15-minute market's settlement number where we have it (from Sep 10), else Coinbase at 17:00 New York, strikes within 0.05% of it left out.
- A: one trade page a market (the shared request budget is small): ETH sees 46 to 3 s, BTC by turns the 30 s or the 12 s slice, so BTC has no 45 s and 20 s rows.
- E (4) and F (1 count, no variants) were added after C and D. Total variants now 57.
- 17:53 ET: Kalshi's batch quotes only reach back about 60 days (Oct 27). For older days (Oct 26 back to Sep 9, as far as the budget reaches, two interleaved halves) only two strikes a day are asked for one by
  one: the $250 strikes nearest to 1.5 usual 20-hour moves above and below the price (B's volatility at that time). The rule stays the same: bet only if YES asks 3 to 12c, spread 5c or less.
- about 18:00 ET: of the first ~40 last-minute markets nearly all were already at 0 or 1 at 30 s, so the ones closest to the strike at 60 s (under 0.7 of a normal minute instead of 2.0) are now fetched
  first. Known at the decision, so no look-ahead. Rules unchanged.
- about 18:00 ET: "both tails" (buy YES on strikes BELOW asked so that NO would cost 3 to 12c, plus the NO bets above) added as the direction check of B2x, because bitcoin fell from about 81,000 to 50,000 in this
  sample. 5 more variants: total 62.
- about 18:00 ET, **G, frozen before any of these quotes were fetched:** of the direction-free daily cells only "both tails, 6 hours left" is above 0 on both parts of the BTC + ETH days (+2.1c, 371 bets, 55 days,
  p 0.04 before counting 62 tries, so nothing by itself). Test on coins never looked at: KXSOLD, KXXRPD, KXDOGED, 5 PM New York, Nov 15 to Dec 25, same rule: every strike whose unlikely side asks
  3 to 12c is sold against (we buy the likely side at its ask), spread 5c or less, 6 hours left. Passes only if above 0 with a range above 0. Outcome = the final quote (yes bid at or over 0.9 / ask at or under 0.1 in
  the last candle; anything between is dropped), a method checked on the BTC days where the settlement number is known. 1 more variant: 63.
- about 18:09 ET: H, 4 variants, shown only: in the last-minute markets buy whatever side the crowd likes (first print at 60 to 97c, 45 / 30 / 20 / 12 s left), no model. Total 67.
- about 18:10 ET: H with 60 s left on the repo's minute quotes (1 more, total 68).
