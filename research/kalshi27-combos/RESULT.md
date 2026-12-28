# Kalshi parlays: who makes the money, and can we? 2026-12-27

Real public data, no key, no order: 60,002 traded parlays created in 792 random 5-second windows, Nov 18 - Dec 20 2026. Rules written before each look (`PREREG.md`).

| Question | Answer |
|---|---|
| Do buyers lose? | Yes: 19 cents of every $1 (equal weight, 95% range 15 to 23), 10 cents weighted by money. 2-3 legs: 14 cents. Both halves of the days. |
| Does the seller side win? | Yes: +2.3% per $1 locked after the seller's fee at equal weight, only +0.3% weighted by money (the outside total through Nov 1 says about the same). |
| Is a parlay's fair price knowable? | Yes: the product of the legs' mid prices is right almost to the decimal when the games differ. |
| Could WE sell them? | No. Any member may answer requests, but five fast desks already price them 4-7% above fair. The bets a 3-20% markup of ours would win lose or break even (picked setting: +5.6% on even days, -4.3% on odd days). |

**Decision:** closed. Real for the fast desks, not for us. Do not reopen without a faster and better fair price than the legs' mids (live leg books and game news in under a second).
**For the owner:** never buy parlays on Kalshi; that is where the money comes from.
**Fees used:** seller 0.035 x P x (1-P) (since Aug 20 2026), read from Kalshi's API change log by the web lane.
**Left out:** same-game parlays (13,293; legs move together, needs its own model), 7+ legs in the offer test, Dec 21-26 (still unread).
Scripts: `pull.py` (sample), `score.py` (first look), `legs.py` + `first.py` (prices), `offer.py` (our own offer), `account.py` (small account, not used: nothing passed).
