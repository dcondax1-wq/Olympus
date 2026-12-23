# s-combo-fwd: red team of s-combo books A and A- (2026-12-23). Verdict: A BROKEN, A- FRAGILE. Forward paper log: YES (both)

Research only: no rule changed, nothing in engine/ or live files touched, no orders. Script: `redteam.py` -> `redteam.json`.
Checks copy research/foundry/s-regime-fwd/RESULT.md (which broke RG-MAIN).

**Plain words.** s-combo's numbers are real: the re-run gives byte-identical trades, the same CG-1 table and no look-ahead.
But **A's 2026 profit is a handful of trades**: take out its 3 best trades and every 2026 window loses money (whole 2026: +$4).
Take out its 5 best days and all of 2026 is -$3,848. Only one member (S4-5m, Power of Three) made money in 2026; O5 lost -$1,437
and WVB -$19, and WVB can't be traded on any MFFU account anyway. That is the same failure as RG-MAIN: **A is BROKEN.**
**A- (O5 + S4-5m + ACDC, the intraday part) holds up better but is FRAGILE:** each 2026 window flips to a loss without its 3 best
trades, but the whole of 2026 stays positive without its 3 best trades (+$2,954) and without its 5 best days (+$1,101). Its 2026
profit is S4-5m too (drop S4-5m: 2026 -$226). On MFFU, A- reaches a first payout from a Builder 50K eval about **1 time in 5**
(20% / 24%); funded 25K from $0 about **2 in 5**. Next to ATLAS it **lowers** ATLAS's 2026 payout odds (57% -> 42%): don't add it.
Both go on the forward paper log (frozen, parity passes); neither is a live change.

## 1. Re-run: CONFIRMED exactly
`combo.py` + `neighbour_detail.py` + `cg1.py` re-run in a scratch copy: `book_trades.csv` byte-identical, `results_full.json`,
`results_neighbour.json`, `results_cg1.json` identical (except the build stamp). Rule M picks the same 4 / 3 members.
| period | A trades | A net $ | A PF | A max DD $ | A- trades | A- net $ | A- PF | A- max DD $ |
|---|---|---|---|---|---|---|---|---|
| 2021-10..2025-12 | 1546 | +57,311 | 1.29 | 5,447 | 786 | +33,480 | 1.34 | 3,871 |
| 2026 H1 | 170 | +1,124 | 1.05 | 4,680 | 82 | +2,473 | 1.26 | 2,060 |
| Jul 1-Oct 16 | 107 | +2,278 | 1.16 | 5,143 | 50 | +1,110 | 1.22 | 2,310 |
| FRESH Oct 17-Dec 17 | 49 | +1,656 | 1.26 | 1,720 | 22 | +1,494 | 1.58 | 991 |
| 2026 all (to 12-17) | 326 | +5,058 | 1.11 | 5,143 | 154 | +5,077 | 1.29 | 2,310 |
(max DD here is per period with the equity starting at 0; s-combo's table carried the running equity, so H1 / fresh differ a little.)

## 2. Concentration (the break)
| test | A 2021-25 | A H1 | A Jul-Oct | A fresh | **A 2026** | A- 2021-25 | A- H1 | A- Jul-Oct | A- fresh | **A- 2026** |
|---|---|---|---|---|---|---|---|---|---|---|
| as published | +57,311 | +1,124 | +2,278 | +1,656 | +5,058 | +33,480 | +2,473 | +1,110 | +1,494 | +5,077 |
| drop 3 best trades | +49,270 | **-2,792** | **-969** | **-1,068** | **+4** | +26,600 | +606 | **-396** | **-332** | +2,954 |
| drop 5 best trades | +45,049 | **-4,324** | **-2,442** | **-2,081** | **-1,840** | +23,520 | **-387** | **-1,260** | **-1,315** | +1,862 |
| drop 5 best days | +41,619 | **-6,798** | **-3,844** | **-2,161** | **-3,848** | +23,145 | **-1,306** | **-1,277** | **-1,034** | +1,101 |
| drop S4-5m | +46,132 | **-2,466** | +2,042 | +179 | **-244** | +22,301 | **-1,117** | +874 | +17 | **-226** |
| drop O5 | +38,825 | +2,253 | +1,693 | +2,549 | +6,495 | +14,994 | +3,602 | +525 | +2,387 | +6,513 |
| drop WVB (= A-) | +33,480 | +2,473 | +1,110 | +1,494 | +5,077 | - | | | | |
| drop ACDC | +53,496 | +1,113 | +1,989 | +746 | +3,847 | +29,665 | +2,461 | +821 | +584 | +3,866 |

Per member, 2026 to 12-17: S4-5m **+$5,302**, ACDC +$1,211, WVB -$19, O5 **-$1,437**. O5 was the top-Sharpe pick of rule M and
lost in H1 and fresh. The 2021-25 side is solid (drop 5 best days: still +$41.6K / +$23.1K).

Per year ($250 risk):
| year | A trades | A net $ | A PF | A max DD $ | A- trades | A- net $ | A- PF | A- max DD $ |
|---|---|---|---|---|---|---|---|---|
| 2021 (Oct-Dec) | 74 | +5,248 | 1.61 | 2,378 | 39 | +5,645 | 2.31 | 1,368 |
| 2022 | 353 | +15,564 | 1.35 | 2,929 | 172 | +6,209 | 1.29 | 2,320 |
| 2023 | 372 | +6,384 | 1.13 | 3,764 | 193 | +1,490 | 1.06 | 3,083 |
| 2024 | 365 | +16,140 | 1.35 | 5,447 | 191 | +11,528 | 1.49 | 3,828 |
| 2025 | 382 | +13,976 | 1.29 | 4,715 | 191 | +8,608 | 1.39 | 2,130 |
| 2026 (to 12-17) | 326 | +5,058 | 1.11 | 5,143 | 154 | +5,077 | 1.29 | 2,310 |
Losing months: A 22 of 63 (2026: 5 of 12), A- 23 of 63 (2026: 3 of 12); worst month 2022-08 (A -$2,058, A- -$1,874).
Biggest trade: O5 2024-04-15 +12.3R ($3,071). A has 16 trades >= 5R, A- 7.

## 3. Look-ahead / timestamps: CLEAN (one small exit bug)
| member | trades = raw lane file | entry_t epoch s | entry on a 5m bar | trade day = bar day | fill = bar open + 1 tick | entry clock ET | before 09:30 | held overnight |
|---|---|---|---|---|---|---|---|---|
| O5 | 317 = 317 | yes | 100% | 100% | 100% | 10:00 only | 0 | 4 (bug, below) |
| WVB | 932 = 932 | yes | 100% | 100% | 100% | 09:35-15:55 | 0 | 626 (by design) |
| S4-5m | 427 = 427 | yes | 100% | 100% | 100% | 08:35-11:00 | 261 | 0 |
| ACDC | 196 = 196 | yes | 100% | 100% | 100% | 10:10-15:00 | 0 | 0 |
- **The //10**9 bug is in s-combo too** (members.py, its s-trend branch: C6s / C7s / C8s entry_t 1000x too small), but none of
  those is in A or A-, and rule M's daily P&L is keyed by `day`, so the pick is unchanged. The 4 members load epoch seconds.
- Code read, every member: O5 decides at 10:00 from the 09:30-09:55 bars (close of the 09:55 bar) and the prior-day ATR (shift 1),
  fills at the 10:00 open. S4-5m uses the prior-evening Asia box, the London box (02:00-05:00) and the midnight open, then the NEXT
  bar's open after a close through midnight. ACDC uses the 09:30-09:45 range, ADR30 shifted one day, enters the bar after the
  confirming close. WVB uses the prior day's range and today's 09:30 open, enters the bar after the trigger bar; its exit ("first
  profitable open") is checked at each open as it comes. No future data anywhere.
- Tiny same-bar effect: WVB skips a day when both stop levels sit inside one 5m bar (5 days in 2021-26; live you'd be filled).
- **Bug found (O5, small):** on holidays / half days there is no 16:00 bar, so O5's "flat at 16:00" lands on the next session's
  18:00 open (2021-11-26 and 2025-07-04 held over a weekend). 4 trades. Flat at that day's close instead: A +56,993 / +1,135 /
  +2,278 / +1,656 (2026 +5,069); A- +33,162 / +2,484 / +1,110 / +1,494 (2026 +5,087). Does not change any verdict. Not fixed in the
  frozen forward rule (frozen = as tested); a half-day O5 trade in the forward log will carry the same hold.
- Delay test (each member's own signal entered one 5m bar later): O5 2021-25 **+$18,486 -> +$8,145** (half its edge is the exact
  10:00 fill), S4-5m +$11,075 -> +$9,343 (fresh +$1,473 -> -$24), ACDC unchanged (+$3,815 -> +$4,245), WVB +$23,831 -> +$13,157.

## 4. Overlap
| | A | A- |
|---|---|---|
| max open at once / $ at risk at once | 3 / $750 | 2 / $500 |
| trades opened while another was open (same direction) | 504 (411) | 41 (34) |
| days with 2+ / 3+ trades (max in a day) | 605 / 93 (4) | 128 / 5 (3) |
| worst day / days < -$500 / days < -$750 | -$771 (2023-02-27) / 175 / 14 | -$761 (2024-09-09) / 22 / 1 |
A's stacking is mostly WVB (open overnight) next to an intraday member: S4+WVB 228 days, O5+WVB 176. A- rarely stacks.

## 5. Selection: how often does rule M on 36 random-entry members pass?
500 draws. Each draw rebuilds all 36 candidate rules as random entries (random side AND random day +-1..20 sessions, same clock,
same stop / target / hold: s-combo's own replay rebuild), then runs rule M (2021-25 only) for A (cap 0.30) and A- (cap 0.20).
| | random books |
|---|---|
| rule M forms a book | 76% (median 2 members; median 1 rule passes M1+M2) |
| book +$ in 2021-25 / median | 76% / +$13,076 |
| passes in-sample CG-1 parts (DSR n=1, both neighbours, best month) | 44% |
| passes CG-1 (1) all 4 periods > 0 | 14% |
| **passes CG-1 checks 1 + 3 + 5 + 6** | **10.6%** |
| 2021-25 >= A's +$57,311 / A-'s +$33,480 | 3.0% / 11% |
| **2026 >= A's +$5,058 / A-'s +$5,077** | **3.8% / 3.8%** |
Placebo (2) and ES (4) are not run per draw (200 re-shuffles x 500 books). A random book's own placebo p is roughly uniform, so
both p <= 0.05 is ~2-5%: full CG-1 for a random-pool book ~0.2-0.5%, in line with s-gatecheck's ~0.7%. Read: rule M does not
manufacture passes, and the real books' 2026 profit beats 96% of random-pool books (p ~0.04, one test). Caveat: the 36 rules were
written by lanes that had seen 2026 data (their 2026 numbers are not fully blind); this test does not cover that.

## 6. Block bootstrap of daily P&L: odds the next 3 months (63 sessions) are net < 0
| book | pool | block 5 | block 10 | block 20 | median 3-mo $ | 5% worst | odds < -$2,000 |
|---|---|---|---|---|---|---|---|
| A | 2021-10..2026-12 | 21.5% | 20.7% | 19.9% | +2,881 | -2,980 | 8.9% |
| A | 2026 only | **37.2%** | 36.0% | 34.0% | +1,181 | -4,851 | 19.0% |
| A- | 2021-10..2026-12 | 22.8% | 22.6% | 22.6% | +1,720 | -1,986 | 4.9% |
| A- | 2026 only | 25.6% | 24.0% | 22.2% | +1,259 | -1,908 | 4.6% |

## 7. MFFU (s-funded's copy of s-prop's sim, 4,000 paths, seed 7, $250 a trade on 25K / $500 on 50K; all years / 2026 only)
Real open losses: each A- trade's worst open loss from the 5m bars between entry and exit (exit bar included for stop / target),
minus exit slip + commission; stop trades = their realised R. Median -0.88R (winners -0.36R; 68% of trades dip past -0.5R, mostly
the losers that go on to -1R). ATLAS: s-funded's fix (its stored mae_r made negative) + whole-micro stop sizing.
| book | account | pass eval | first payout odds | median trading days | blown first | owner $/month | $ per account bought (6 mo, minus price) |
|---|---|---|---|---|---|---|---|
| **A- (real MAE, whole micros)** | Builder 50K | 46% / 49% | **20% / 24%** | 46 / 55 | 78% / 71% | $98 / $116 | $495 / $602 |
| | Builder 25K | 47% / 47% | **20% / 19%** | 46 / 43 | 79% / 80% | $48 / $49 | $222 / $233 |
| | Rapid 25K | 19% / 19% | **8% / 8%** | 64 / 60 | 69% / 71% | $43 / $43 | $162 / $163 |
| | Funded 25K from $0 | - | **42% / 41%** | 25 / 22 | 57% / 59% | $99 / $102 | $595 / $612 |
| A- (real MAE, flat $250 / $500) | Builder 50K | 43% / 45% | 19% / 21% | 39 / 49 | 80% / 77% | $89 / $94 | $445 / $473 |
| | Funded 25K from $0 | - | 40% / 47% | 19 / 22 | 60% / 53% | $96 / $105 | $575 / $630 |
| A- (s-combo's run: -0.5R default, flat) | Builder 50K | 44% / 44% | 18% / 20% | 38 / 47 | 82% / 78% | $88 / $93 | $435 / $466 |
| **A- + ATLAS (real MAE both)** | Builder 50K | 40% / 67% | 11% / **42%** | 23 / 22 | 88% / 58% | $65 / $392 | $298 / $2,258 |
| | Builder 25K | 39% / 67% | 11% / 39% | 23 / 22 | 89% / 61% | $31 / $184 | $126 / $1,043 |
| | Rapid 25K | 15% / 51% | 5% / 30% | 46 / 40 | 84% / 60% | $27 / $407 | $65 / $2,346 |
| | Funded 25K from $0 | - | 30% / 62% | 15 / 13 | 70% / 39% | $83 / $285 | $501 / $1,710 |
| ATLAS alone (real MAE) | Builder 50K | 36% / 76% | 9% / **57%** | 32 / 29 | 90% / 43% | $45 / $543 | $178 / $3,168 |
| | Builder 25K | 38% / 80% | 10% / 61% | 33 / 33 | 90% / 39% | $21 / $277 | $64 / $1,599 |
| | Rapid 25K | 9% / 60% | 2% / 46% | 52 / 54 | 83% / 36% | $12 / $850 | -$25 / $5,000 |
| | Funded 25K from $0 | - | 24% / 77% | 23 / 21 | 75% / 23% | $55 / $351 | $329 / $2,108 |
| A (reference only: WVB not allowed) | Builder 50K | 41% / 36% | 14% / 10% | 28 / 26 | 86% / 90% | $72 / $45 | $341 / $176 |
Real open losses change A- very little (the -0.5R default was a touch pessimistic for its winners). Whole-micro sizing rounds
size down, which helps a little. The sim takes trades one after another: A-'s 41 overlapping trades could hit the floor together
a bit sooner than shown. **Adding A- to ATLAS: 2026 payout odds fall on every account (50K 57% -> 42%, funded 77% -> 62%), all-years
odds rise 1-6 points. Same answer as s-combo: do not add to ATLAS.** Label in s-prop terms: NO (no account reaches 50%).

## Verdicts
- **A: BROKEN** - numbers confirmed, no look-ahead, but the 2026 profit is ~3 trades (drop them: H1 -$2,792, Jul-Oct -$969, fresh
  -$1,068, all 2026 +$4) and one member (drop S4-5m: 2026 -$244); 37% odds of a losing next quarter on the 2026 pool; WVB cannot
  run on MFFU. Same break as RG-MAIN.
- **A-: FRAGILE** - numbers confirmed, no look-ahead, whole 2026 survives dropping the 3 best trades (+$2,954) and the 5 best days
  (+$1,101), selection test p ~0.04 for 2026; but each 2026 window flips without its 3 best trades, 2026 is S4-5m alone (O5 lost),
  O5 halves with a 5-minute entry delay, 154 trades in 2026, and it was picked after seeing the book. MFFU: ~20% eval payout odds.
- Forward paper tracking: **YES** for both.

## Forward paper tracking (set up, running)
`forward/run.py` (s-regime-fwd pattern): imports each member's OWN lane code (s-overnight o5(), s-volbreak wvb(), ict s4_po3(),
orb s_acd C), lifts H.END to the last complete day, 6 rule hashes in `forward/frozen.json`, START 2026-12-23. **Parity passes**
(`--parity` reproduces A +57,311 / +1,124 / +2,278 / +1,656 and A- +33,480 / +2,473 / +1,110 / +1,494 exactly).
Decision pre-registered, each book on its own: at 40 forward trades net > 0, PF >= 1.15, forward random-side placebo p < 0.10;
early reject at -$2,000 after 20 trades; deadline 2027-12-31. A ~6.7 trades a week -> ~6 weeks (early Feb 2027); A- ~3.2 a week ->
~12.5 weeks (late March 2027). The 3 unseen days 12-18..12-22 (before START): A 3 trades +$546, A- 2 trades +$336; not counted.

Re-run: `python -X utf8 research/foundry/s-combo-fwd/redteam.py` (~6 min) and `python -X utf8 research/foundry/s-combo-fwd/forward/run.py`.
