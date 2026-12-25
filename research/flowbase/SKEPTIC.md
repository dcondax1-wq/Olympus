# The skeptic's report (lane z-skeptic, Fri 2026-12-25)

**In plain words.** I try to break what the other lanes claim. "Holds" = I got the same number, or read it in the source. "Corrected" = true after a change.
"Broken" = not supported. "Not checked" is said when it is so. Corrections are in `z-skeptic/corrections.jsonl`; the checklist is `SKEPTIC_CHECKLIST.md`.

**Bottom line:** no lane found an order flow trade that pays on NQ, and none of my checks turned one up. Nothing here is a reason to change LIT or ATLAS. No main result of a lane
broke; most corrections were claims that said more than their numbers (too few days called "false", one day called a rule, a stock or crypto size read as NQ money).

## Verdicts
| lane | state | verdict | why, in one line |
|---|---|---|---|
| z-library (127 seed claims) | first version | **114 stand, 13 corrected, 0 invented** | numbers match their files; the faults were grades (small smokes called "false") and two papers read wrongly |
| k-options | numbers in, no findings.jsonl yet | **holds** (Q1 rebuilt in my own code, rules rerun with its code) | gamma helps guess the day's range a little (0.99% less squared error) but that is 0.3 points better on a 94-point miss: worth $0 |
| k-ai test A | numbers in, no findings.jsonl yet | **holds** (rebuilt in my own code) | fading the first touch of yesterday's high or low: 591 trades, -$8,275 a micro. The opposite trade is **not proven dead**: see below |
| k-pros (32 claims, 5 tests) | final | **25 stand, 7 corrected, 0 broken** | every number repeats in my own code; four claims said more than the numbers do. p values and test count are fine |
| k-ai claims (36) | final | **attacked: 01, 02, 03, 09, 10, 12, 20, 31, 32. 4 hold, 5 corrected, 0 broken** | grade B on -03 is right, not A |
| k-options claims (41) | final | **attacked: 01, 02, 04, 05, 07-12, 25-27, 32, 33, 35. 1 corrected, 0 broken** | the rebalancing rule is written as a no; all 36 looks are in tests.csv |
| d-fills (30) | final | **cost tables hold, 2 $ claims corrected** | own order book on both days: same spreads, same market costs, same stops |
| d-nqbook (37) | final | **attacked: book, stops (26-28), 33, 34. 2 corrected** | the fade after a 20-point minute is settled: no |
| d-leadlag (19) | final | **attacked: 02, 11, 12, 17. All hold** | the waiting lead repeats exactly and stays waiting |
| d-nqflow (21) | final | **power sums hold; 6 corrected** | three "rejected" become "waiting" |
| k-data (24) | final | **read 01, 06, 07 in the lane's own files: 3 corrected** | the free dataset itself was not checked (not approved by the lead) |
| b-stops (27) | final | **attacked: all 14 grade A claims. 8 keep A, 6 lose it, 1 more number added, 0 broken** | own rebuild with a different control group |
| k-papers (51) | final | **every number I could open is right; 4 corrected, 0 broken; 12 claims could not be opened** | 11 full texts and 14 abstracts opened again |
| m-futures (24) | final | **main result repeats in my own rebuild, 2 corrected, 0 broken** | 9 of the 39 contracts rebuilt |
| a-reader (16) | final | **main result holds in my own grading, 6 corrected, 0 broken** | answer key rebuilt, outcomes from other price files |
| d-close (27) | final | **holds; 3 corrected (wording and two numbers), 0 broken** | NQ rules and the 15:50 minute rebuilt; paper and price list read; the 11 day files not rebuilt |
| m-crypto (30) | final | **main verdict holds: order flow is not shown to add anything; 6 corrected, 0 broken** | D08 rebuilt, both controls tested; S10 and D04 themselves not rebuilt |
| m-learn (18) | final | **holds: order flow adds nothing to price; 3 corrected (wording and advice), 0 broken** | rebuilt with own features, linear and trees; the NQ look itself and the trade-size inputs not rebuilt |
| d-itch (24) | final | **the statistics hold; 13 corrected, 0 broken: 9 of them only too strong a grade or status** | read and recalculated from its stats; the roughly 300 GB of day files not rebuilt |

"Stand" for the library means: I compared the line with its repo file or paper page for every claim with a grade A / B or a $ number, except the ones named under "Not checked".

## k-options, detail
- Q1 repeats to the digit: 1,018 days forecast, squared error -0.99%. Gamma from the wrong date (10 shifts) gives -0.30% to +0.02%, so the effect is real in the sample.
- But it helped in 2021-25 (+1.62%) and **hurt in 2026 Jan-Jun (-1.97%) and Jul-Oct (-2.57%)**. Grade B at most; "does not help in 2026" belongs in the claim.
- R4 (60/40 rebalancing) makes money in all four periods and still fails: side placebo 0.065, ES -$1,566, Sharpe check 0.90. It is a near miss after six
  questions, not a lead. No money line from it.
- Q5 / R5 saw only 62 expiry days: "not shown", not "false" (the lane says so itself).

## k-ai, detail
- A1 (fade) -0.20 R a trade, range -0.31 to -0.10 by day. Dead, and worse than the same trade at a random price.
- A2 (go with the break) reads -$19,991 only because of a bar rule: on a 5-minute bar the low often came BEFORE the touch, and the rule still counts it as a
  stop. Ignoring that bar gives +$3,932 (range -0.02 to +0.22 R, includes zero). On 1-minute bars (2026, 113 trades) the two rules give -$947 and +$2,000.
  So: "unknown, between -0.06 and +0.25 R", never "false", and never "+$6,050" (the third variant lets a trade survive its own stop).
- The k-ai file already labels that check as made after the first result. Good.

## k-pros, detail
- **-01 (low volume = less room): holds, smaller than it sounds.** 0.208 vs 0.300 and 0.205 vs 0.302 repeat. Days are the unit, half hours do not overlap,
  and p 0.0005 is the floor of 2,000 draws as you thought; the range is -0.10 to -0.08. The MNQ volume switch on 10-16 does not cause it (2026 up to 10-16: 0.70). But after half
  hours of the same size, low volume means only 10 to 15% less: most of it is quiet after quiet.
- **-02 (midday): corrected.** The third comes from the morning. Against 15:00-16:00 midday is only 3 to 8% smaller.
- **-06: holds. -07: corrected.** 96 points is the average bar of 09:30-10:00. Bars from 10:00 to 10:30 are 69. A 20-point stop at 10:00 was touched within 30
  minutes 84% of the time in 2026: the advice stands.
- **-10, -11, -09: read at the source, numbers right.** One word fixed in -11.
- **One-page routine:** the ATLAS.md percentages are copied right, except the reading of one. "A first touch truly breaks only about 1 in 4 or 5" counts only touches
  that stay beyond for 30 minutes at every close; about half are back on the first side. `d-read` counts 65% breaks with a nearer finish line for the break.
  Neither was held against a random price, and fading that touch lost $8,275 a micro (k-ai). Take the sentence out, or add "this is no reason to fade".
- Not checked: interviews and blog posts (C claims).

## k-ai claims, detail
- **-03 (morning odds): holds as B.** Same Brier numbers in my own code; 491 days, not 1,473 checks; +0.27 in 2025 and +0.32 in 2026. It uses the 08:40 price and the 20 days before.
  One average rate is a weak rival, but one rate per level (high, low, close) is hardly better: still 28% (22 to 34%). The level itself adds little: the mirror price at the same distance
  is touched 3 points in 100 less (1 to 5.5), and a table built on mirror prices scores the same. It gives odds of a touch, no direction and no money.
- **-01, -02: hold.** The final text matches my rebuild. Voiding the p of "go with the break" is right.
- **-31: holds.** 27 to 30% pass with no edge in my run. The bot study shows the same: 28% in 2021-25, when the edge was close to zero.
- **-32: corrected.** It gave no time limit. At +0.1 R and $50 risk 52% pass in 250 days, 2% in 60. s-size counts 60 sessions and a strong 2026 edge with 0 to 2% blow-ups on Builder
  evals, so smaller size only slows it down there. The two studies agree; Builder sizing stays.
- **-09, -10, -12, -20: read at the source.** -10 holds (31 of 38, $43k on $380k, Qwen -30.0%). The others got the missing half added.

## k-options claims, detail
- "Hurt in both 2026 halves" is in claims -01 (effect) and -02 (claim). -09 is graded D and names the drawdown. 36 rows in tests.csv.
- 3x funds: 6% per 1% move and $36.62bn of assets are on the page, so $2.2bn is right. Cboe, quantpedia and the Fed paper match, except the wording of -35.

## d-fills, detail (own code: z-skeptic/book.cpp, check_books.py, check_d_fills_money.py)
- MNQ, 1 / 10 micros from the middle: London 1.48 / 2.62 ticks, 12:00-16:00 0.82 / 1.40. Stops: median 1, average 3.7, past the 30-minute extreme 7.4 (4.4 to 11.4), NQ 09:30-10:00 14.3. All as in the lane.
- Money: trades a month (12.6 and 16.8) and micros are right, nothing is counted twice. Targets were charged a tick they do not pay, and LIT's swing stops used the general average.
  With both fixed: LIT $91 to $163, ATLAS $25 to $97. One calm Monday times a year of trades: an order of size, not a bill.
- Stops overlap, as the captain feared: once per trigger the average is 2.1 ticks, not 3.7. The top 1% of orders make 18% of the bill.
- Not in the number: being late. `s-fills` measured about +4 ticks per ATLAS signal on our own fills.

## d-nqbook, detail (check_stops.py, check_spike.py)
- **Stop reading holds.** Any id cutoff from 30 to 10,000 gives 3.5 to 4.3% of volume and 29 to 30% beyond a 15-minute extreme. The older the id, the more often it fires at a new one-minute extreme (14% to 77%),
  which is how stops behave. Orders that were in the book and later crossed are not counted, and behave like everyone else (9%). The youngest group (15%) is the least sure, so "half were under 40 seconds old" is softer.
- p values at 300 s are somewhat too kind, as the lane says. Nothing passes anyway, so no verdict depends on it.
- **-33:** 20+ point minutes happened 5,332 times in 256 sessions of our 1-minute bars. Fade held 5 minutes: 1.7 points back, $0.49 after costs; 30 and 40 points: nothing.

## d-leadlag, detail (check_d_leadlag.py, check_lead.py)
- **-12 repeats to the cent:** 107 trades, +$21.92 (range $3 to $42), median $10. Without November 2026 +$10. At 2 sd +$0.05 without that month. Stays "waiting", no $ in a headline.
- **-02:** I tried another measure (who passes half of its own move first): ES 79%. But a fake ES that can only be late scores 69% on it, so my measure is bent too and proves nothing. The lane was right to test its method on a fake.
- **-11** asks at 1 to 5 minutes what `s-leadlag` asked at 15 minutes and at one 5-minute lag: mostly a repeat with the same answer. **-17** rests on both feeds taking the same path, as RESULT.md says.

## d-nqflow, detail (check_power.py)
- Own redo for one daily rule at a true profit factor of 1.3: 403 sessions needed (lane 384 to 412), 64% power in a year, 4% false alarm. Under 1.05 after a year: 5% of true rules, 66% of worthless ones. With uneven trade sizes 584 sessions and 9%:
  the real need is higher, as the lane says.
- S11: the shape was changed after a run on random entries, not on the rule's result. Fine.

## b-stops, detail (own code: z-skeptic/check_b_stops.py, 11 seconds)
My control is a grid of ordinary prices (endings 15, 35, 40, 60, 65, 85), not the lane's swapped distances. It goes on 50.0 and 50.3% of the time, so it is a clean coin.
- **-01, -02 hold:** named levels come back in 30 minutes 77.8 / 79.7%, ordinary prices 80.1 / 81.2%; they go on 49.6 / 49.4% against 50.0 / 50.3%. The fix did not hide an edge: with my control
  the money difference is -$0.64 and -$1.80 a micro, both ranges across zero.
- **-05 loses its A.** Round hundreds run farther in 2021-25 (+0.11 ATR), but in 2026 only +0.01 (p 0.56) and 00 is 4th of 20 endings.
- **-06, -07 hold, smaller:** 2.0 and 1.9 points less often back; 3.2 and 2.1% more volume. 00 is first of 20 endings in both periods. Between contract rolls: 20 and 21 of 22 stretches agree,
  so the three estimated gaps do not make it.
- **-09 holds** (prior-day volume clearly higher in both). **-10 holds** (heavy-volume sweeps back 2.7 and 7.0 points less). **-16, -19 stand** as read; I did not rebuild them.
- **-11, -15, -20, -26, -27:** too thin, one period, or a method note. Not A.
- **-03, -04:** the direction is right: no version of fading or going with every sweep pays in both periods after $2.90.
- 2026 had been seen in run 1 before the control was fixed. The fix is justified on its own (random must sit at 50/50), and my separate control agrees.

## k-papers, detail
- Opened again: 11 full texts and 14 abstracts. Every number I searched for in them is there (0.48 bp; $62,000 and $3.4bn; -0.45 tick; -0.775 and -0.058 bp; 0.84 to 0.12; 0.51 bp and 56.6%; NQ t 7.97; 5.3 / 8.7 / 64.0 / 31.2%).
- **Not checked by me:** 17, 22, 25, 26, 27, 31, 34, 35, 39, 40, 41, 42 (no open text or abstract; SSRN is off limits). 25, 26 and 35 go to C: one unreviewed 2026 paper each. 34, 41, 42 are older and widely cited, they stay B.
- The dollar conversions (01, 11, 17, 28) are labelled as scale and are right. 27's "speed matters at minutes" is a paper's number, not ours.
- **-40, the prop coin flip, does not carry to our firm** (z-skeptic/check_prop_coinflip.py). A no-edge trader passes our Builder 50K at most 40% of the time and can then take out at most
  the $2,000 he may lose, at 80%: +$548 an account at the very best, before trading costs. The simulation gives -$76 to +$457 with $23 a day in costs, and 85 to 99% of accounts lose the fee.
  The simulation counts losses only at the day's end, so the real number is lower.

## m-futures, detail (z-skeptic/check_m_futures.py, 4 seconds)
- Own rebuild from raw snapshots, day session only, 7 commodities and 2 index contracts: book imbalance +0.35 bp at 1 minute (t by day 7.4), 0.04 one minute later; index -0.26 (t -3.1), 0.03 one minute later. Same signs, same decay.
- Day clustering is right (day means give t 6.5). p = 0 is honest, and it is one regime. The commodity effect is mostly glass and iron ore (+1.2, +0.8), near zero in silver, copper and rebar.
- Costs: with no fee at all every book cell still loses the spread (-3.5 commodities, -1.4 index). Of all 78 cells only 6 are above zero after the spread alone, none with p < 0.05. The verdict does not lean on the fee.
- The Monday fix cannot touch my rebuild (I use no volume) and the result is the same. The aggressor side is inferred, so the delta rows are softer than the book rows.
- **The rule table should not be used to pick rules for the NQ year.** 3 of 20 index rules have p < 0.05, two of them losing; index and commodity ranks disagree.

## m-crypto, first result e176bcc22 (z-skeptic/check_m_crypto.py, 9 seconds; crypto, never an NQ result)
Source: Binance's own 1-minute klines, which hold the taker buys, so not the lane's trade files. US session, R after NQ-sized costs.
- **D08 repeats:** 1,435 trades, +0.090 R, PF 1.17 (lane 1,337, +0.090, 1.18). But 2025-26 is -0.075 (t -1.1) after +0.125 and +0.193. The same shock without one-sided flow: +0.001. So flow adds 0.09 R (t 2.3)
  in the US session, 0.02 (t 0.6) in EU + ASIA, 0.04 (t 1.8) in all. Hint, not proof.
- **S10 is mostly a big minute, not big traders.** I cannot rebuild S10 itself (klines do not show trade size). Twins that never look at who bought: biggest-volume minutes +0.078 R (PF 1.13), biggest-move minutes
  +0.057 (1.10); S10 has +0.092 (1.16). In EU + ASIA the twins do better than S10 before costs: +0.082 and +0.084 against +0.050.
- **D04:** not rebuilt. 534 trades, 2026 loses (PF 0.84), its own 50-lot version loses (-0.051 R).
- **The lane's price-twin control (1884b509b) is not neutral** (check_m_crypto_twins.py, 30 seconds). Rules that never look at who bought should add nothing over price look-alikes. They do: a pure
  price shock "adds" +0.049 R (t 2.7), biggest-move minutes +0.053 (t 2.7), biggest-volume minutes +0.080 (t 4.2). My D08 adds +0.078 (lane +0.082). Likely reason: the look-alikes of an extreme
  minute are less extreme. So about 0.05 to 0.08 of any "flow adds" is what a rule with no flow gets too. S10's +0.047 is not above that; D08's is about 0.03 above the pure shock.
- One minute late changes little for D08 and the twins (US): the holds are hours long. It is trend after a shock, not a fast flow signal.
- BTC and ETH: the lane's shared coin flip per date is right. The explained kline gate does not matter: my source is the klines, and D08 is the same.

## TOP.md, the owner's page (read at 09152b25)
Every number was matched to its claim. All figures are right; these lines say more than the evidence:
- **15** calls ideas "closed" that the 23 frozen rules still have to test on NQ (S01, S02, S04, S11, D02, D07 fade flow; D12 is ES leading NQ). Biggest problem.
- **14** the "no market order in the last 10 seconds" step rests on one S&P study (spread +5.3%), no cost of ours.
- **1** "all agree" is too wide: China commodities did show a next-minute effect, about 15 times too small to trade.
- **10** the $300 set is about five years of weekly files, not comparable to 90 free days.
- **3** these are blind sweep fades, not LIT's trades. **5 / 6** two different LIT cost numbers (sizes from the trade list, against a flat 5 micros).
- **8, 11, 12, 4** small wording.

## d-itch, final b911a717 (check_d_itch_first.py, 13 seconds)
- **p values are right:** one number a day, nine numbers, plain t. 64 tests counted, 10 pass; same with my own count. The six tiny links are real-looking and worth 5 to 11 cents.
- **Cut-off kept:** the rule was pushed at 21:17 UTC, before the look; the late day is shown apart and counted nowhere. One of the six links has the other sign on it, five the same.
- **"Rejected" was too strong** for nine days at 5 and 15 minutes: now C, waiting, "not shown". Only the 30-second money rule stays D.
- **"QQQ first" is mostly not shown.** In a made-up market where nobody leads, one-cent quotes give 0.00, but quotes 3 to 8 cents wide in the dear stocks give 0.09 to 0.12 of the 0.172.
- **$:** QQQ's move put on NQ prices. -$778 a day is 274 trades times $2.90, not an NQ loss.

## m-learn, final 8890732d (check_m_learn.py 40 seconds, check_m_learn_trees.py 2 minutes)
| claim | lane | own rebuild |
|---|---|---|
| 5 min, price / price + flow (trees) | 0.062 / 0.062 | 0.062 / 0.062 |
| 1 min, price / price + flow (trees) | 0.085 / 0.086 | 0.085 / 0.085 |
| flow adds (trees, 1 and 5 min) | +0.0007, +0.0002 | +0.0001 (t 0.5), +0.0002 (t 0.7) |
| flow beyond price by year | -0.023 to +0.003 | -0.023 to +0.004; yearly t -8.9, -6.7, -6.2, -3.6, -0.6, +1.3: a real fade, not noise |
| strongest 10%, MNQ-like cost, 1 / 5 min | +0.04 / -0.22 bp | +0.02 / -0.26 bp |
| strongest 1%, MNQ-like cost, 1 / 5 min | +0.90 / +1.88 bp | +0.84 / +1.29 bp; 2026 -0.52 / -0.26 |
- **Tiny p values are fair in size, not to the digit.** The p is by day with both coins in one number. By week, t is still 18 to 38, also at 60 minutes. Write "far below 0.001".
- **Look-ahead: none found.** Own features from the raw minutes, trained on earlier years only, give the same skill.
- **Cost scale.** 0.065 is NQ's 2021-26 average; NQ's range was 14 points in 2023 and 32 in 2026. With each year's own share the results stay: strongest 10% still loses, strongest 1% +0.70 / +1.15 bp, about zero in 2026.
- **With m-crypto there is no contradiction.** Moves under 2 sigma give a little back within 15 minutes; shocks over 3 sigma do not, and what follows them comes over an hour or more.
- **On NQ** a no-model version (fade the place in the last hour's range, 5 minutes) has rank corr +0.014 in all hours of 2021-25 and -0.001 in the day session. One look, set before running.

## m-crypto, final 816f1efe (check_m_crypto_sib.py, 12 seconds)
- **The new control ("same setup without flow") is fair for D08, tilted for S10.** 12 meaningless coin labels give +0.003 (S10 setup) and -0.008 R (D08 setup) on average, so the arithmetic is right. But inside heavy-volume
  minutes a plain price label also comes out negative: with a big move minus without, -0.045 R (t -2.0). So S10's -0.030 looks lower than it should, by about 0.05. Taken out, S10 is about +0.015: still nothing shown.
- My D08 gives the same as the lane: +0.092 R in the US session. All sessions p 0.065: not shown.
- **One minute late:** counting missed trades as zero, D08 US +0.108 on time and +0.130 late. In the other sessions late is equal or a little worse.
- **Power:** the lane pools all sessions. With US numbers only the best rule has 32% (before costs) or, for S10, 19% (after costs). The message stays: one year will probably not settle a single rule.
- S10 and D04 need trade sizes (89 GB); I did not rebuild them.

## a-reader, detail (z-skeptic/check_a_reader.py, 3 seconds)
- I rebuilt the key from the published seed: fingerprint 193ac748..., the one written down before the exam. Then I priced all 600 cases from other files (NQ 1-minute bars, Binance klines): 599 of 600 agree.
- Own grading: Brier 0.2513 / 0.2502 / 0.2505 / 0.2503 (flow, guide, price, slow), right side 48.1 / 50.2 / 48.9 / 49.3%. Better than 50/50: t -0.8 by day, -0.9 by reader. Boldest 60 on NQ -$28 (lane -$30).
- Odds follow the last 30 minutes at +0.68, the outcome at +0.03. True in all four versions (0.53 to 0.72), so -09 keeps its B.
- p by reader was asked for before grading but read after it; the worse of the two is in tests.csv and changes nothing.
- What it cannot say: nothing about slow, careful reads, faster data, or a hit rate under about 55%.

## d-close, NQ rules N1-N6 (z-skeptic/check_d_close.py, 3 seconds)
Same trades and the same net $ in all 24 cells (nq_rules.json at 810c3f6a). No rule is positive in 2021-25, 2026 H1 and Jul-Oct together, so all six are rejected by the lane's own bar.
The nice "fresh" numbers (Oct 17 on: N3 +$1,378, N4 +$1,613, N6 +$2,148 a micro) are 29 to 45 trades after years of losses: not a lead.

## d-close, auctions, final 4b39712e (check_d_close_1550.py)
- **The 15:50 jump holds:** 11 of 11 days, exact p 0.001, over in a second. Both the 15:50 and 15:55 jumps are signed by the 15:50 side, so nothing later is used.
- **It is real on NQ too** (247 days of 2026): the 15:50 minute moves 6.5 bp against 2.4 before it, about $37 a micro on average (median $28). That is the size of the minute, not a profit.
- **Nothing left a minute later:** from 15:51, -$5.17 a micro to 15:55 (t -0.8) and +$0.34 to 16:00 (t 0.5) after costs. One look, 2026 only.
- **Tests:** 43 rows, 43 p values. Two pass the count: the jump itself, and P1, which contains the jump and half the spread. Neither can be traded by us.
- "$20 a MNQ if NQ moves like QQQ" is right as arithmetic, but it reads like money on offer. Better: "about $28 to $37 is the usual size of that minute on NQ; we cannot be in before it".
- $15 a month for TotalView (non-professional, 2026) is in Nasdaq's price list. The closing price paper says 8.1 bp on average, but 2.7 for large stocks.
- The 41% and the $1.8B to $0.15B are medians over 11 days, 9 of them in three December weeks: a description. No claim rests on the deleted Telegram posts; -25 rests on four public posts I did not open.

## Data traps found on the way (tick-recorder store of night-1215-ofdata, against data/NQ_5m.csv)
- Contract change at 00:00 New York time on 2026-09-11 (+299 points). Only the evening part of that session is in the old contract: overnight high / low of 09-11 are wrong if mixed. d-nqflow moves
  the night by one median, so its 09-11 overnight level was off (1 of 84 sessions). 09-14 is clean. **Fixed by the lane** (bedbd2c36: both days out, six Friday bars from NQ_5m, 53.4% became 53.3%).
- **Stray prints in the 15:55 bar on six Fridays** (07-24, 08-21, 09-18, 10-02, 10-23, 11-20): the recorder's close is 21 to 130 points off, NQ_5m and NQ_1m agree with each other and with the next open.
  Use NQ_5m for the 15:55 close, day high and day low; this touches anything that exits at the close on recorder bars.
- 2026-12-11 in the store is a nearly empty night in another contract: leave it out.

## Luck check across lanes
Keeping cost measurements and repeats aside is fair, although it was decided late: it makes the bar harder. With only the 12 planned d-fills tests added, k-options Q1 and the prior-day cell come close to or under the line on borrowed luck.
The two that stand (k-pros T1b, T2b) are facts about how far price moves, not edges. Say so next to the table: **no trading edge stands.**

## Plans read (PREREG.md)
| lane | verdict on the plan |
|---|---|
| d-nqbook | good. Asked for 30-minute blocks (not 5) for error bars at 60 s and longer |
| d-fills | good. Two days cannot give a yearly cost: a range is needed; the 3 to 15 s delay row belongs in the headline |
| d-leadlag | good. Overlapping 60 s trades are not separate trades |
| d-close | good. 12 to 13 days: C at most. Only its NQ 5m part can decide a rule |
| d-itch | good. Test days counted as 10 days, not seconds |
| b-stops | very good: random-price control, real contract prices for round numbers |
| k-options, k-ai | good, and written before the runs (the plan is an older commit than the first numbers in both; later additions are marked) |

## Plans read in the evening (Dec 25)
- **a-reader:** the fourth arm was added before grading, fine. One reader answers 30 cases, so its answers hang together: p must also be shown clustered by pack, and the worse one counts.
- **m-learn:** sound. The one NQ look is frozen and rests on one model chosen on crypto. Say how small a skill 90 sessions could show.
- **m-crypto:** the price check failed its own 99.9% line (94-96%) and the reason given fits. Fine, as it was written before any profit number.
- **d-itch, d-close:** 10 to 13 days: nothing above C except d-close's NQ part (2021-26). Benjamini-Hochberg with the whole wave.

## Not checked
A, B and $ claims whose number I did not rebuild or see in its original source. "Read only" = I read the claim against the lane's own files, no more.
- **d-itch:** all numbers from the day files themselves (roughly 300 GB): read and recalculated from the lane's statistics only.
- **d-close:** the numbers from the 11 day files (-01 to -07, -14 to -21), read and recounted from the lane's statistics only; the four posts behind -25; the file list behind -26.
- **m-crypto:** S10 (-01, -28) and D04 (-02) need the 89 GB of trades; D03 (-04), the fade rules' own numbers (-26) and the file size (-30). D08 is rebuilt.
- **m-learn:** the one NQ look (-14, -15), the neural net (-09), trade-size inputs (-10), 5-second lateness (-07, -08), the frozen model (-13).
- **b-stops:** -16 and -19 read only.
- **d-fills:** -14, -15, -16 (limit entries), -21, -22 (jumps and the 16:29 pause), -23 (target fills), -28, -30 read only. Spreads, market costs, stops and the monthly money are rebuilt.
- **d-leadlag:** the one-day cells -03, -04, -05, -07, -10 and the 5-minute rejects -13, -14, -15 read only. **d-nqbook:** the signal rejects -09, -10, -18, -19 and -08 read only.
- **d-nqflow:** -02, -09, -11 read only; the power sums are redone.
- **k-ai:** papers behind -11, -13 to -19, -22, -24, -26, -29; our own old runs -04, -08; the hand-closing sum -35.
- **k-options:** papers behind -19 to -22, -24; web pages -40, -41; -03 and -39 read only. Rules -13, -14, -15, -17 cite our earlier runs, which I did not repeat.
- **k-data:** everything about the Syncster files (-02 to -05, -08, -09; no approval, so not opened) and the sellers' pages and prices (-10 to -13, -17, -19 to -24).
- **k-papers:** could not be opened: -17, -22, -25, -26, -27, -31, -34, -35, -39, -40, -41, -42.
- **library:** lines whose only source is a one-line summary of a run that is not in the repo (-010, -012, -013, -017, -018, -023: the PC's own run). I checked that the
  summary says the same, not that the run was right. Papers behind -002 (the 65%), -028, -031, -043, -061, -078: only through `LITERATURE.md`, `SOURCES.md` or the summary page.
