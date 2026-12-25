# The skeptic's report (lane z-skeptic, Fri 2026-12-25)

**In plain words.** I try to break what the other lanes claim. "Holds" = I got the same number, or read it in the source. "Corrected" = true after a change.
"Broken" = not supported. "Not checked" is said when it is so. Corrections are in `z-skeptic/corrections.jsonl`; the checklist is `SKEPTIC_CHECKLIST.md`.

## Verdicts so far
| lane | state | verdict | why, in one line |
|---|---|---|---|
| z-library (127 seed claims) | first version | **114 stand, 13 corrected, 0 invented** | numbers match their files; the faults were grades (small smokes called "false") and two papers read wrongly |
| k-options | numbers in, no findings.jsonl yet | **holds** (Q1 rebuilt in my own code, rules rerun with its code) | gamma helps guess the day's range a little (0.99% less squared error) but that is 0.3 points better on a 94-point miss: worth $0 |
| k-ai test A | numbers in, no findings.jsonl yet | **holds** (rebuilt in my own code) | fading the first touch of yesterday's high or low: 591 trades, -$8,275 a micro. The opposite trade is **not proven dead**: see below |
| k-pros (32 claims, 5 tests) | final | **25 stand, 7 corrected, 0 broken** | every number repeats in my own code; four claims said more than the numbers do. p values and test count are fine |
| k-ai claims (36) | final | **attacked: 01, 02, 03, 09, 10, 12, 20, 31, 32. 4 hold, 5 corrected, 0 broken** | grade B on -03 is right, not A |
| k-options claims (41) | final | **attacked: 01, 02, 04, 05, 07-12, 25-27, 32, 33, 35. 1 corrected, 0 broken** | the rebalancing rule is written as a no; all 36 looks are in tests.csv |
| all others | running | - | - |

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

## Not checked
- Library lines whose only source is a one-line summary of a run that is not in the repo (library-010, -012, -013, -017, -018, -023: the PC's own run).
  I checked that the summary says the same, not that the run was right.
- Papers behind library-002 (the 65%), -028, -031, -043, -061, -078: read through `LITERATURE.md` / `SOURCES.md` only, or the summary page.
