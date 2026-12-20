# How much can we make a month from January? (day-1220-quant-money, 2026-12-20)

The owner asked: "How much do you think we can start making a month in January? I'm ready to go all in."

**Short answer.** With today's accounts and a normal 2026 market (like Jul-Oct), expect about **$1,100 in January** and about
**$5,200 over January-March** (about $1,700 a month, most of it in February-March once the 50K is funded). A Jan-Jun-like market
gives about $1,500 / $6,700. If the last two months' market goes on (LIT 1 win in 12, ATLAS still good) it is about $250 / $870.
If markets turn 2021-25-like the bots make nothing and only eval fees are lost: about -$100 on average, -$560 in a bad case,
-$740 at the very worst over Jan-Mar.

**"All in" does not mean more evals.** MFFU lets one person hold 1 Builder 50K + 2 Builder 25K funded accounts. Today's three
accounts already fill those seats, so extra evals only wait for a seat: +1, +2 or +3 evals change Jan-Mar by -$60 to +$250 and
make the bad case worse. Running ATLAS at full size on the 50K too is a little more money but more blown accounts. Turning the
ATLAS half-size lane off on the evals costs $400-780 a month.

**What does help:** save the two Rapid accounts before Tuesday 12-22 (put them back in NinjaTrader): +$2,300 over Jan-Mar in a
Jul-Oct-like market, at no cost. And ask MFFU whether the 50K and two 25K funded accounts may really be held at once: their
50K guide says only one Builder funded account per person, and under that rule Jan-Mar drops from $5,200 to about $1,400.

How: 1,000 simulated paths per plan and market from today's real balances, every account on the same market path, the bots'
live sizing and MFFU's rules (open losses count against the floor, the floor never resets after a payout, payouts $250 then
$1,000 on a 25K / $500 then $2,000 on a 50K, 80% split). Engine reused from the 12-10 AEGIS fleet study (checked: it reproduces
its published numbers exactly), with bot trades added to 12-17. Files: `research/quant/money/` (JANUARY.md, RESULT.md,
TABLES.md, PREREG.md). Nothing live changed.
