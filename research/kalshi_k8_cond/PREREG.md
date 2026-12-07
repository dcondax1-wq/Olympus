# K8 "most profitable conditions": pre-registration (night-kalshi9, written 2026-12-07 BEFORE scoring any variant)

Owner 2026-12-07: "get Kalshi running on our most profitable conditions."

## Data
Kalshi PUBLIC tape (fetch.py: research/kalshi_k8_live tape + every settled leg window Nov 16 - Dec 4) and the 15-minute
gold / silver market lists (targets + settles) for the regime features (old cache Jul 31 - Nov 18 + fetch.py Nov 6 - Dec 7).
Entry = the executor's own: a taker order walking the public fills of our side from +20 s (k8m_data.walk_from, 70c cap, to 45 s,
under half the wanted contracts = no bet), whole contracts, exact fees (verify.py), hold to settle. At most 3 bets a day in
time order (the executor's cap). $2.50 and $15 bets are walked separately.

## Split (fixed now)
- PICK half: Aug 3 - Oct 2, 2026 (9 weeks). Every choice (which variant wins its family) is made here only.
- CHECK half: Oct 5 - Dec 4, 2026 (9 weeks), never used to choose. Inside it, FORWARD = Nov 19 - Dec 4 (after the friend's
  record ended: nobody chose anything on it) is reported on its own.

## Baseline = today's live set: gold DOWN 05:15, gold UP 16:45, silver UP 16:45, ask <= 70c, every weekday.

## Families (every variant counted)
1. Leg sets: every non-empty subset of the 5 executor legs (31), 3-a-day cap in time order.
2. Weekday: skip one weekday for all live legs (5) + drop one live leg on one weekday (15).
3. Price band on the ask seen at +20 s (first print of our side): cap 50 / 55 / 60 / 65c (4), floor 40 / 45c (2).
4. Volatility: the metal's last-24 h realised volatility of the 15-minute settles before the window; terciles from the PICK half
   per metal: skip the top tercile / skip the bottom tercile (2).
5. Trend: the metal's move over the last 24 h and the last 5 trading days before the window, relative to our side:
   skip when it runs WITH our side / AGAINST our side (4).
6. Calendar: skip the day before / after a US market holiday or early close (1), skip the first and last trading day of a
   month (1), skip US bond-market-only holidays (Columbus, Veterans) (1).
7. Correlated evening pair: only the cheaper of gold / silver 16:45 (1).

## Rule
In each family the variant with the highest PICK-half $ (at $2.50, fees in) is chosen. It counts as a WIN only if, in the
CHECK half, it makes more $ than the baseline (not just $ per bet), AND the bets it drops (or adds) lost money (made money) in
BOTH halves, with >= 8 changed bets in each half. If a family's PICK winner is the baseline itself, the family is "no change".
Only a WIN can be wired into the bot. Everything is reported: bets/week, win %, $/bet, $/month at $2.50 and $15, worst losing
streak, max drawdown.
