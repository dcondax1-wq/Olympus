# s-atlas-sr (wave 5, 12-23): ATLAS's S/R member ALONE on the ATLAS funded 25K vs full ATLAS. Research only.

PREREG 1bf8ea83 (committed before the run). **Selection bias:** this idea came from looking at s-atlas-native's 9 rows (S/R
looked best on the funded account), so its 2026 funded numbers are partly selection. Same simulator (reproduces the live route
to the cent), $250 a trade, max 20 micros, costs in. MFFU = s-prop mffu_sim (Builder 25K funded rules), 4,000 paths, seed 7,
126 funded days = 6 months, day-block bootstrap.

## Blunt answer
**NO card. S/R alone fails the live proof rule badly and fails the pre-registered account rule. CG-1: fails ES only (same as
full ATLAS).** It is calmer, not better:
- **Money:** S/R makes about a quarter of what full ATLAS makes in every period: 2021-25 $4,522 vs $19,000, 2026 H1 $5,438 vs
  $21,326, Jul-Oct $1,208 vs $4,884, fresh $695 vs $5,000. Live rule: FAIL in all 3.
- **Funded 25K, 2026 days:** first payout 90% vs 78%, blown in 6 months 12% vs 24%. **But** owner $/month $264 vs $352, and
  the first payout takes 39 vs 22 trading days. Jul-Dec 2026 days alone: S/R is worse on both: 70% vs 73% first payout,
  $114 vs $262 a month. Account rule: FAIL (2026 days, 2026 H1, Jul-Dec).
- **All days since 2021:** S/R loses fewer accounts (blown before payout 54% vs 74%; first payout 45% vs 27%; $74 vs $63 a month).
  2021-25 kills most accounts either way.
- **Read:** S/R trades the account more safely but slower and for less money. In a good market (2026) full ATLAS pays more;
  in the newest half (Jul-Dec) S/R is not even safer. Nothing here beats running full ATLAS.

## The consistency rule (important for the account, either way)
The ATLAS account is a **Builder 25K funded**: at each payout request the best day must be <= **50%** of the cycle's profit
(the 30% best-day rule belongs to the **Rapid EOD eval**, docs/ACCOUNT_RULES.md; the Builder funded account has no 30% rule).
| | full ATLAS | S/R alone |
|---|---|---|
| best day / profit when the account first reaches $1,350 (median, 2026 days) | **85%** | 31% |
| ... over 50% (the Builder rule blocks the request) | **96%** of accounts | 0% |
| ... over 30% (what a 30% rule would block) | 100% | 63% |
| eligible days blocked by the 50% rule (all days / 2026 days) | **97% / 95%** | 31% / 45% |
| Rapid 25K eval pass with its 30% rule (all / 2026 days) | 11% / 59%, median 37-38 days | 27% / 63%, median 35-36 days |
Plain words: **full ATLAS almost always reaches the payout line on one big VIX-target day, so MFFU's 50% rule makes it keep
trading until other days catch up** (that is already in every payout number above, and in today's live account). S/R's
biggest day is one 2R win (~$500), so it never trips the 50% rule, but under a 30% rule it would be blocked 63% of the time.

## Tables ($250 a trade, costs in)
| stream | period | trades/wk | PF | net $ | $/month | max DD $ | win % |
|---|---|---|---|---|---|---|---|
| S/R alone | 2021-25 | 1.50 | 1.10 | 4,522 | 90 | 3,323 | 36 |
| S/R alone | 2026 H1 | 1.12 | 3.95 | 5,438 | 914 | 405 | 66 |
| S/R alone | Jul 1-Oct 16 | 1.04 | 1.90 | 1,208 | 340 | 1,171 | 50 |
| S/R alone | fresh Oct 17-Dec 22 | 0.94 | 1.85 | 695 | 316 | 351 | 44 |
| full ATLAS | 2021-25 | 4.98 | 1.13 | 19,000 | 377 | 12,810 | 37 |
| full ATLAS | 2026 H1 | 4.22 | 3.06 | 21,326 | 3,586 | 1,062 | 54 |
| full ATLAS | Jul 1-Oct 16 | 3.24 | 2.18 | 4,884 | 1,377 | 1,321 | 54 |
| full ATLAS | fresh Oct 17-Dec 22 | 3.34 | 2.40 | 5,000 | 2,272 | 1,121 | 44 |

| check | S/R alone | full ATLAS |
|---|---|---|
| CG-1 | FAIL: es (-$1,958 on MES) | FAIL: es (-$1,650) |
| placebo side / time | 0.005 / 0.005 | 0.005 / 0.005 |
| DSR n=1 / n=9 (honest count after picking) | 0.981 / 0.693 | 0.999 / 0.938 |
| neighbours 2021-25 (stop x0.8 / x1.25) | $415 / $3,536 | $13,927 / $17,858 |
| best month share | 15% | 15% |
| live rule (beats full ATLAS 21-25 / H1 / Jul-Oct) | NO / NO / NO | - |
| daily $ correlation with full ATLAS | 0.29 | - |

Funded Builder 25K from $0, 6 months (first payout % / median days / blown before payout / blown in 6 months / payouts per
6 months / owner $/month):
| pool | S/R alone | full ATLAS | account rule (payout odds, $/month) |
|---|---|---|---|
| all days | 45% / 39 / 54% / 73% / 0.82 / $74 | 27% / 22 / 74% / 81% / 0.48 / $63 | yes, yes |
| 2026 days | 90% / 39 / 9% / 12% / 2.50 / $264 | 78% / 22 / 22% / 24% / 2.66 / $352 | yes, **no** |
| 2021-25 days | 34% / 37 / 66% / 83% / 0.55 / $47 | 17% / 21 / 83% / 89% / 0.28 / $36 | yes, yes |
| 2026 H1 days | 98% / 30 / 2% / 3% / 3.46 / $387 | 80% / 18 / 20% / 21% / 3.04 / $404 | yes, **no** |
| 2026 Jul-Dec days | 70% / 54 / 23% / 29% / 1.26 / $114 | 73% / 29 / 27% / 30% / 1.99 / $262 | **no, no** |

Evals for reference (pass %, median days; all days / 2026 days): S/R B50 34% / 69% (32 / 31 days), B25 30% / 64%, Rapid 25K
27% / 63%; full ATLAS B50 37% / 75% (6 / 8 days), B25 39% / 79%, Rapid 25K 11% / 59%.

## Limits
No open-loss (MAE) data: s-prop's default -0.5R for every trade, both streams. The funded sim starts at $0 (not today's $429).
Consistency counters come from this lane's own loop around s-prop's Acct (same rules, same paths as its payouts).

## Files
`run.py` (imports s-atlas-native/native.py) -> results.json, ~20 s.
