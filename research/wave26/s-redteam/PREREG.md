# s-redteam: pre-registration (written before the first run, Sat 2026-12-26 ~17:15 ET)

Job: attack every positive claim made in the repo since 12-12. This lane proposes no strategy and changes nothing live.

## Own code
`rt.py` reads `data/*.csv` itself and has its own calendar, signal and fill code. It imports nothing from `tools/`, `engine/` or `research/`.
Fills: market = next 5m bar open + 1 tick; stop checked before target in one bar; a gap through the stop fills at the open; $1.90 a micro;
$250 risk, whole micros, at least 1, at most 40; flat at the 15:50 bar's close; no hold across a contract switch.
Periods: A 2021-10-18..2025-12-31, B1 2026 Jan-Jun, B2 2026 Jul 1-Oct 16, F 2026 Oct 17-Dec 17.

## Claims under attack
| id | claim (source) |
|---|---|
| C1 | IB extension with the gap, no news days: CG-1 PASS, +$13,263 / +$6,308 (foundry/s-ibext) |
| C2 | IB extension entered 12:00-14:00: PASS (discretion/d-playbook, LEADERBOARD) |
| C3 | Opening drive when VIX is flat: PASS |
| C4 | Opening drive, all days: "2021-25 holds up", +$11,406 (s-opendrive-fwd) |
| C5 | Power of Three: PASS, +$11,179 / +$5,303 (foundry/ict) |
| C6 | Book of four (O5 + WVB + Power of Three + ACD C): PASS, +$57,311 (s-combo) |
| C7 | Opening drive / fade after a big overnight move, O5: best single member, PF 1.62 |
| C8 | Fisher ACD A: closest miss, +$22,669 |
| C9 | ATLAS "strongest thing we have", $248 a month 2021-25, $1,650-3,500 in 2026 (s-live-cg1) |
| C10 | LIT $2,216 / $1,855 a month in 2026 |
| C11 | ATLAS at 0.75 size on the Rapid 25K passes in all three periods (atlassize) |
| C12 | ATLAS funded: skip when 1 micro risks over 30% of the room (s-size-live) |
| C13 | CG-1 lets luck through only 0.7% of the time (s-gatecheck) |
| C14 | Payout odds quoted on "2026-like days" (s-live-cg1, s-size-live, s-jan) |

## Attacks (same list for each trade rule)
1. **Rebuild** from the written rule. OK = trade count and net within 5% of the claim in A.
2. **Look-ahead**: signals recomputed on bars cut at the decision time (200 random days); and entry one bar later.
3. **Clock**: volume must jump at 09:30 New York on both sides of every clock change; no bars in the 17:00-18:00 break; no duplicates.
4. **Contract switches**: price step at each switch; net without the 3 sessions around it.
5. **Luck of a few**: net without the best 1, 3, 5 trades.
6. **Costs**: 1, 2, 3 ticks a fill.
7. **Placebo**: 2,000 random sides on the same entries and stop distances; one-sided p.
8. **Tries**: best-of-many test on the family it was picked from: day-level sign-flip-free centred bootstrap (5-day blocks, 2,000) of the
   largest t over every playbook cell with 30+ / 20+ trades.
9. **Double counting**: share of days with the same trade (same side, within 60 minutes) between any two "passes".
10. **Survivorship**: which data chose it; what is left on days not used to choose it.
For ledgers (C9, C10): every stored trade replayed on the raw bars: does the entry price exist, was the stop touched before the stated
exit, duplicates, two trades open at once, day label, $ arithmetic.
For C11, C12: own small account model on the stored trades, plus a seed / block-length / split check. The comparison is broken when the winner flips.
For C13: own no-edge generator (random entries on real bars), and the pass rate when the best of N is taken.

## Grades (fixed now)
- **STANDS**: rebuild OK, no error found, positive in A and in 2026 at 2 ticks, survives losing the best 3 trades in A, tries test p < 0.10.
- **WEAKER**: numbers right, but it fails one or more of the last four.
- **BROKEN**: the number cannot be rebuilt, or an error changes the sign or the verdict.
Every attack is reported, whichever way it falls. Tests counted in RESULT.
