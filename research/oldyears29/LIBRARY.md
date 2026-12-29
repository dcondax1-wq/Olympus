# The whole strategy library on 2016–2021 (written 12-29, before any old price was read for a rule)

**Owner's yes, 12-29 ~5:09 PM ET: "Use it for all"**, the answer to "may I use that same price file, privately, to test all our strategies?". It runs after the 15 rules in `PREREG.md`; nothing below was changed after the yes.

**What runs.** 115 published rules already coded in `research/foundry` (19 lanes), their own code, main setting only, NQ. 58 of 59 rules with a stored trade list repeat it trade for trade (s-events/E2: 102 of 106, its excluded news days come from another calendar).
**What can't run on these prices (left out, not failed):** rules that need S&P bars (xmarket S1–S4, S6; ict S6; s-london L1E–L5E, O1E), VIX before 2021 (calendar C1–C3, s-vix), 1-minute bars, or holding over a weekend, which MFFU does not allow (volbreak swing set, Raschke multi-day set).

**The candidates (`candidates.json`, frozen).** Picked on our own years only: flat the same session, money made in 2021–25 AND in 2026 at real fills ($1.90 + 4 ticks in, 1 out, 2 on a stop), 60+ trades. 15 of 115: auction IBN, OD, ONI; calendar C4; ict S4, S8; orb ACDA, ACDC; calendar2 K1; overnight O5; tod T6, T7; volbreak WVBD; volume W1; trend N4. Plus one more: ALL TOGETHER, one micro of each at once.

**The one mark for all 16** (`judge.py`), days June 2016 – Oct 15 2021, moves in today's size (266-point day):
1. better than the best of 16 rules without an edge 95 times in 100 (5-day blocks, all rules redrawn together, highest score counts), **counting only what the rule earns beyond the market's own rise**: from every trade comes off what the same side at the same hours made on an ordinary day;
2. money made in 2016–17 and in 2018–21;
3. better than its own trades with random sides 95 times in 100, scored the same way.
All three = PASS. Lost money, or lost in both spans = FAIL. Anything else = NOT PROVEN. One reading; a second run only shows it again. No setting is changed after it.

**What five years can show** (our own days redrawn 200 times; chance of a pass at the full edge / half of it / none):
ALL TOGETHER 75 / 19 / 0. O5 66 / 16 / 0. ACDA 42 / 13 / 0. OD 32 / 6 / 0. S4 21 / 6 / 0. The other eleven 13 or less at the full edge: for them "not proven" says little, only FAIL says something.
No edge and no costs at all: something passed in 18 of 300 (6%, the mark allows 5).
**Caught by the dry run, before anything real was read:** in a made-up market with no edge that climbs like NQ did, the first version of this mark passed calendar C4 and calendar2 K1, two buy-only rules. That is why the market's rise is now taken off. On our own years it takes $132 to $45 a month from C4 and $248 to $131 from K1; the other 13 hardly move.
The 15 rules of `PREREG.md` are their own family at 5%, so both readings together carry about a 1-in-10 chance of one false pass. That is why a pass goes to paper first, never straight to money.

**On our own years, as picked (so too good to be true):** ALL TOGETHER on 15 micros +$1,626 a month 2021–25, +$2,566 in 2026, worst drop $9,142 trade by trade, worst day -$3,048. That is too rough for a $2,000-drawdown account as it stands; a pass would need its size cut before it could trade one.

**Dry run, whole chain, made-up prices (`prove_library.py`):** no edge, twice: 0 of 16 pass (best family luck 0.56 and 0.80). Mornings that really break out: 10 of 16 pass, ALL TOGETHER among them. The overlap check on Oct–Dec 2021 matched 100% each time.

**After it.** PASS: paper, then one small account on the owner's word. FAIL: off the list for good. These years are used up for this library afterwards.

**Run (about 4 minutes):** `python -X utf8 library.py trades OUT/root/data/NQ_5m.csv OUT/root/data/NQ_rolls.json OUT/lib` then `python -X utf8 judge.py read OUT/lib`. The bars and trade lists stay outside git; only totals are written down.
