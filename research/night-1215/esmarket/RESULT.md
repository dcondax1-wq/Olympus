# ES as a second market for the same rules: FAIL (night 2026-12-15)

Pre-registered in `DESIGN.md` (commit 1bebe5b2) before any run. Code: `run.py` (reuses tools/e3_es_sessions.py +
tools/lit_more.py unchanged). Numbers: `results.json`. Paper research only. Nothing live was touched.

**Verdict: FAIL. 0 of 3 combos pass. Don't add ES to any MFFU account.** The ES copies of LIT and ATLAS still lose in
2 of 3 periods. Added to an NQ account, they lower 2026 profit in at least one half, double or triple the drawdown, and
cut the 2-week pass rate. No owner step.

## What was already done (not repeated)
- **E3 (2026-11-13)** ran LIT and ATLAS on ES, each on its own account, with data to Oct 16. Both rejected.
- **lit-more-setups** ran NQ LIT + ES LIT on one 50K. Rejected. C1 below only refreshes it with newer data.

**New tonight:**
- 8 more weeks of data, now up to **Dec 11 2026**.
- Same-day / same-direction overlap of the signals.
- **ATLAS NQ + ES on the same 25K**, which nobody had tested.

## Setup
- **Rules:** unchanged. ES settings are scaled by the price ratio (k 0.28, BE 0.75 ES pts), traded as MES ($5 a point = $1.25 a tick).
- **Costs:** $1.90 a micro round trip plus 1 tick of slippage. The "stress" column adds 1 more tick on each side.
- **Sizing:** LIT uses the live size on a Builder 50K with two_week eval sizing. ATLAS uses $500 a trade on a Builder 25K with the account-B preset.
- **Periods:** H1 = Jan-Jun 2026, H2 = Jul 1 - Dec 11 2026.
- **No ES data before 2025-04-14.** The "2021-25" check can only use **2025 Apr-Dec**.

## Each market alone (own account)
| Stream | Trades/wk H1 · H2 | PF H1 / H2 / 2025 | Net $ H1 / H2 / 2025 | $/month H1 / H2 / 2025 | Max DD H1 / H2 / 2025 | 2-wk pass % H1 / H2 / 2025 |
|---|---|---|---|---|---|---|
| NQ LIT (live) | 3.1 · 2.1 | 4.73 / 2.28 / 0.94 | +32,050 / +8,503 / -915 | +5,258 / +1,513 / -103 | -2,213 / -1,419 / -5,777 | 44.5 / 30.3 / 6.8 |
| **ES LIT** | 2.6 · 2.5 | 0.83 / 1.81 / 0.44 | **-2,930** / +10,593 / **-15,823** | -481 / +1,885 / -1,787 | -8,574 / -3,527 / -16,436 | 10.1 / 16.5 / 5.6 |
| NQ ATLAS | 4.2 · 3.2 | 2.97 / 2.47 / 1.28 | +45,313 / +24,243 / +13,228 | +7,434 / +4,314 / +1,493 | -2,385 / -2,794 / -8,871 | 50.4 / 45.9 / 20.9 |
| **ES ATLAS** | 4.9 · 4.6 | 0.85 / 1.05 / 0.95 | **-6,116** / +1,823 / **-2,717** | -1,003 / +324 / -307 | -8,843 / -11,222 / -16,047 | 25.2 / 39.4 / 17.5 |

- **ES LIT:** the 8 new weeks did not change the E3 picture. It made money only in H2 2026, when ES moved with NQ (daily corr 0.32).
- **ES ATLAS:** H2 goes from +$1,823 to **-$1,805** under the +1 tick stress. The edge is thinner than the costs.

## Do the signals overlap? (2026)
| Pair | Days both traded | Same direction | Entries within 60 min | Daily P&L corr (noise band) | Both lose / both win days |
|---|---:|---:|---:|---:|---:|
| NQ LIT vs ES LIT | 84 | 66% | 30% | 0.14 (0.13) | 28 / 28 |
| NQ ATLAS vs ES ATLAS | 129 | 70% | 59% | 0.14 (0.13) | 37 / 31 |
| NQ LIT vs ES ATLAS | 100 | 58% | 39% | 0.10 (0.12) | 25 / 14 |
| (reference) NQ LIT vs NQ ATLAS | 89 | 54% | 44% | 0.08 (0.13) | 20 / 29 |

- **ES ATLAS is mostly the NQ ATLAS trade again**, at a higher cost.
  - Same direction 70% of shared days in 2026 (H1 75%) and 78% in 2025.
  - In 2025 it had 46 both-lose days and only 18 both-win days.
- **ES adds no diversification.** NQ ATLAS already pairs with LIT about as loosely (corr 0.08) as any ES stream does (0.10-0.14).

## Same account: ES added to the NQ account
Pass bar: more net $ in H1, H2 and 2025, drawdown no more than 10% worse, and the eval no worse.

| Combo | Trades/wk H1 · H2 | Net $ H1 / H2 / 2025 (vs NQ only) | Stress net H1 / H2 / 2025 | Max DD H1 / H2 / 2025 | Worst day | 2-wk pass / fail % H1 · H2 · 2025 | Verdict |
|---|---|---|---|---|---:|---|---|
| C1 NQ LIT + ES LIT, 50K, 1 per market a day *(refresh)* | 5.7 · 4.6 | +25,571 (**-6,479**) / +17,035 (+8,532) / -12,534 (**-11,619**) | +23,632 / +15,596 / -16,010 | -4,171 / -3,211 / -17,174 (about 2-3x) | -1,290 (vs -763) | 42.9/0 · 32.1/0 · 6.8/**2.3** | FAIL |
| C2 ATLAS NQ + ES as one book, 25K (max 2 a day, one position at a time) | 6.3 · 6.0 | +22,209 (**-23,104**) / +19,573 (**-4,670**) / +11,687 (**-1,541**) | +18,449 / +16,250 / +4,540 | -7,179 / -7,000 / -10,511 (about 3x) | -1,156 (vs -1,009) | 40.3/0 · 41.3/0 · 28.8/0 | FAIL |
| C3 ATLAS one position per market, max 2 a day per market, 25K | 9.1 · 7.8 | +39,197 (**-6,116**) / +26,066 (+1,823) / +10,511 (**-2,717**) | +34,314 / +21,995 / +1,410 | -7,065 / -8,468 / -21,603 (about 3x) | -2,086 (vs -1,009) | 40.3/0 · 41.3/0 · 28.8/0 | FAIL |

**C2 (one book):** ES setups often fire first and take the day's slot from a better NQ setup.
- That costs **$23k in H1 2026**.

**C3 (one position per market):** this just adds ES ATLAS's own result on top of NQ.
- 2026 H1 and 2025 lose.
- The drawdown triples, and the worst day doubles to -$2,086. That is more than a 25K's $1,000 daily loss limit.
- It runs at 8-9 trades a week, over the owner's 2-4.

**Eval:** C2 and C3 have the same eval rows because the eval sizing takes at most the first 2 trades of a day.
- ES then only replaces NQ trades: 2026 2-week pass falls from 50.4% to 40.3% (H1) and from 45.9% to 41.3% (H2).
- 2025 improves (20.9% to 28.8%), but both 2026 halves are worse.
- The ATLAS 25K engine shows 0% fails on every row, as it did in E3, so it cannot separate the rows on fails. Drawdown does.

## Why (same as E3, confirmed)
- ES's stops are about 2.5x smaller in MNQ-equivalent points, but the tick is the same 0.25.
- So costs take 7-13% of R on ES, against 2.5-5% on NQ.
- The ES signals mostly repeat the NQ ones. Where they don't, they're weaker.

## Answers to the lane's questions
1. **Do LIT and ATLAS keep an edge on ES?** No. Both lose in H1 2026 and in 2025. Only H2 2026 is positive.
2. **How correlated are the ES and NQ signals?** On days both trade, they point the same way 66-70% of the time. Daily P&L correlation is 0.14, about the noise level. ATLAS NQ and ES enter within an hour on 59% of shared days.
3. **Would running both on one MFFU account help?** It adds 2-5 trades a week. Net is lower in at least one 2026 half and in 2025, drawdown is 2-3x, the worst day breaks the 25K daily loss limit, and the 2026 pass rate drops. **No.**
