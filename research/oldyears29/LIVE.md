# Books B and C on a real account, no MFFU rules (plan written 12-29 ~5:33 PM ET, before the run)
**Why:** owner 12-29 ~5:32 PM: "when we test strictly off of mffu rules we lose value in our strategies ... see how a live account would treat it, risking properly based on setups/ conditions etc."
**Trades:** the frozen books, untouched. 2016-21 in today's size (266-point days), 2021-26 at the real prices of each day. $1.90 a round trip, 4 ticks worse in, 2 on stops. No tax.
**Account:** starts at $5,000, $10,000, $25,000 or $50,000. No trailing limit, no payout rules, no split, no fee. A trade risks a fixed share of the balance that morning: 0.5, 1, 2 or 3%. Micros = that amount / (distance to the first stop x $2 + costs), rounded DOWN; under 1 micro = no trade. At most 1 micro per $1,000 of balance. All 16 pairs are reported.
**Risk by setup and condition (one version):** four facts known at entry: the rule (big gap, first-hour break, noise area); another rule of the book already in on the same side today; the 20-day range above its own 250-day middle (wild market); the trade goes with the 50-day average. From **2016-21 only**: a rule's weight = its average result per $ at risk / the average of all, held between 0.5 and 1.5; a yes / no fact gives 1.25 to its better side and 0.75 to its worse side only if the two differ by more than one standard error, else 1. Weights multiply, held between 0.25 and 2, then scaled so the average risk equals the flat plan.
**Read on 2021-25 and 2026:** graded risk is worth it only if profit per $ of worst drop beats flat risk in BOTH, for that book. Otherwise flat stays.
**Look at the future:** 4,000 one-year paths of 5-day blocks, 2016-21, 2021-25 and 2025-26 days, full edge, half, none: average and middle year in $ a month, worst 1 in 10, chance of being down 30% at some point. Beside it: the same money in a plain Nasdaq fund over the same stretches.
**Check first:** the rebuilt 2021-26 trades must give the known $ a month (Book C 378 / 522, Book B 636 / 772 within 5%).
**Nothing live follows.** Real money is the owner's word only.

# Result (first written 12-29 ~5:36 PM ET, CORRECTED ~7 PM ET, paper only, nothing live changed)
**Correction.** The practice-lane helper found a mistake in this test and it was confirmed here: trades entered on the same bar were listed in the order they CLOSED, so the fact "another trade already points the same way" could see the future. Fixed in `live.py` (only trades entered on an earlier bar count), weights learned again on 2016-21, everything run again. The even-risk numbers and Book C did not change. The graded ones did, and the verdict turned.

**MFFU's rules cost these books most of their money: that stands. Risking more on the better setups does NOT hold up: every trade gets the same risk.**

**1. Risk by setup and condition** (weights from 2016-21 only, read on the later years; profit per $ of worst drop, flat -> graded)
| | 2021-25 | 2026 | verdict |
|---|---|---|---|
| Book B | 6.85 -> 7.19 | 2.47 -> 2.30 | **no: worse in 2026, flat stays** (first written, with the mistake: 7.63 and 3.70) |
| Book C | 8.61 -> 7.69 | 0.88 -> 1.79 | no: one of the two is worse, flat stays |

**2. A $25,000 account, average $ a month over one-year paths, after costs, before tax**
| | 2016-21 | 2021-25 | 2025-26 | at half the edge | down 30% at some point |
|---|---|---|---|---|---|
| Book B, flat, 1% a trade | +528 | +1,185 | +465 | +27 / +377 / +49 | 31% / 11% / 16% of years |
| Book C, flat, 2% a trade | +360 | +1,312 | +668 | +19 / +651 / +234 | 9% / 2% / 4% |
| The same money in a plain Nasdaq fund | +557 | +249 | +312 | | worst drops 29 / 35 / 23% |
| For scale: one MFFU 50K, size follows the market | +70 to +123 | +205 to +302 | +132 to +227 | | |

**3. By account size** (2016-21 / 2021-25 / 2025-26): Book B flat at 1%: $10,000 +65 / +222 / +107, $50,000 +1,401 / +2,721 / +1,287. Book C at 2%: $10,000 +28 / +358 / +171, $50,000 +883 / +2,892 / +1,724. $5,000 is too small: one Book C trade needs $165 to $190 of room at 1 micro, so most are skipped.

**Read it with care:** at half the edge Book B earns less than the plain fund in two of the three stretches. Most of Book B at equal $ risk is the noise area, the one part that failed the stricter old-years check. 3% a trade shows bigger averages and a 30% drop in nearly every Book B year. Drops are counted at the end of each day, so the real low is a little deeper. Own money can be lost; an eval can only cost its fee.

**4. Year by year** (added 12-29 ~18:09 ET, `live.py years`; the real order of days, every period started fresh with $25,000; worst drop of the period in brackets where it was kept). The graded column is the corrected one, shown for the record only: it is not used
| | Book B, 1%, graded (rejected) | Book B, 1%, flat | Book C, 2%, flat | plain Nasdaq fund |
|---|---|---|---|---|
| 2016-06-27 to 12-30 | -$6,036 (33%) | -$2,652 | -$3,848 (22%) | +$4,035 (5%) |
| 2017-01-03 to 12-29 | +$5,010 (22%) | -$680 | +$7,529 (15%) | +$7,652 (5%) |
| 2018-01-02 to 12-31 | +$64,547 (36%) | +$36,067 | +$7,687 (12%) | -$671 (23%) |
| 2019-01-02 to 12-31 | -$720 (21%) | -$4,449 | -$4,131 (24%) | +$9,315 (11%) |
| 2020-01-02 to 12-31 | +$6,393 (30%) | +$5,564 | +$15,213 (16%) | +$11,196 (29%) |
| 2021-01-04 to 10-15 | +$10,470 (8%) | +$7,664 | +$3,881 (13%) | +$4,822 (11%) |
| 2021-12-01 to 12-31 | +$1,096 (4%) | +$1,332 | -$2,075 (11%) | +$709 (5%) |
| 2022-01-03 to 12-30 | +$13,503 (16%) | +$12,858 | +$18,000 (14%) | -$8,287 (35%) |
| 2023-01-03 to 12-29 | +$10,434 (14%) | +$7,336 | +$1,710 (16%) | +$13,882 (11%) |
| 2024-01-02 to 12-31 | +$21,216 (20%) | +$29,971 | +$32,482 (15%) | +$6,727 (14%) |
| 2025-01-02 to 12-31 | +$1,453 (20%) | +$3,663 | +$14,296 (14%) | +$5,062 (23%) |
| 2026-01-02 to 12-23 | +$7,965 (17%) | +$3,279 | -$1,021 (19%) | +$2,648 (20%) |

Average $ a month: 2016-21 (years the rules had never seen): Book B flat +$638, Book C +$404, fund +$558. Without 2018: +$103 / +$353 / fund +$700. 2022-26 (where the rules were found, so kind): Book B flat +$934, Book C +$1,071, fund +$328.
Checked: 2018 is spread over nine winning months of twelve, no single bad price; it is one big year of the noise area plus growth of the balance. Book B wins 27 to 40 of 100 trades, Book C 33 to 55.
**Read:** in the never-seen years without 2018 the plain fund beat both books. The honest expectation sits between the two blocks, and one year can carry the total. The owner is holding on a live account ("I am holding on the live account for now just want to know the data", 12-29).
