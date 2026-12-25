# m-futures: does order flow predict the next hour in real futures? (Fri 2026-12-25)

**In plain words.** We tested 39 real Chinese futures (4 stock index, 35 commodity) over eight months, up to two price updates a second. Order flow explains the
minute it happens in, just as on NQ. It says almost nothing about the next 1 to 60 minutes. The clearest effect, a lopsided order book, is real but worth about
one fifteenth of the spread, and it is gone a minute later. Not one of 78 signal tests made money after costs, and none of the 22 frozen flow rules we could run
passed. In $: no profit to expect from trading raw flow signals on short holds, and a good reason to judge only a few of the 23 rules when the NQ year arrives.
This is a method lab, never an NQ result.

## Three limits, read first
1. **January to August 2025 only.** One regime. The question "per year, 2018 to 2026" is **not answered**; two halves (Jan-Apr, May-Aug) stand in for years.
2. **The aggressor side is inferred**, not recorded: 0.5-second snapshots, one level of book, no single trades. "Large trade" = top 1% of snapshot volume.
3. **The original vendor is not named.** The licence line relied on is `license: mit` in https://huggingface.co/datasets/EdisonFU2025/Domestic_Futures_ticks (README), given by the uploader.

The planned 2018-2026 set (`dwjoeikr/cn-futures-ticks`) says licence "other" and gives no terms, so it was not used. The CC-BY 2019 set (Zenodo 3886895) has no sizes and no bid / ask.
No grade above C, as agreed with the captain.

## Part A: 8 signals, 1 to 60 minutes (gross = before costs, bp = 0.01% of price)
| family | index 5 min: gross / net | index 30 min: gross / net | commodities 5 min: gross / net | commodities 30 min: gross / net |
|---|---|---|---|---|
| OFI | +1.01 / -2.78 | +1.71 / -2.10 | +0.23 / -3.89 | +1.35 / -2.73 |
| BOOK | -0.06 / -3.84 | -0.41 / -4.19 | **+0.21** / -3.90 | -0.04 / -4.15 |
| CONFIRM (delta + price) | +0.31 / -3.50 | +0.26 / -3.55 | -0.11 / -4.13 | +0.30 / -3.68 |
| DIVERGENCE | +0.03 / -3.76 | +1.80 / -1.97 | +0.35 / -3.09 | -0.56 / -3.85 |
| ABSORPTION | +0.79 / -3.14 | +3.22 / -0.71 | -0.16 / -4.18 | +0.26 / -3.73 |
| EXHAUSTION | +0.04 / -3.81 | +0.68 / -3.16 | -0.09 / -3.46 | -2.21 / -5.46 |
| LARGE | +0.16 / -3.66 | -0.19 / -4.04 | +0.12 / -4.01 | +1.17 / -2.90 |
| CONTROL: price only, no flow | +1.13 / -2.79 | +0.91 / -3.02 | +0.14 / -4.03 | +0.75 / -3.37 |

Everything, with halves and the one-minute-later entry: `scan.csv`. Fees used: index 2.53 bp (2.3 is CFFEX's same-day closing fee, notice of 2023-03-17; the 0.23 opening
part is an assumption), commodities 1.0 bp (assumption). **Without any fee** the picture is nearly the same: after the spread alone, no commodity cell is positive except
divergence at 60 minutes (+0.30 bp, 769 cases, p 0.16); a few index cells are, none with p under 0.05.

- **Five of 123 planned tests pass the luck correction** (Benjamini-Hochberg): book imbalance in commodities at 1 and 5 minutes (+0.21 bp each, t 13.7 and 5.1, the only two with the sign
  the family claims); and three with the wrong sign: book imbalance in index futures at 1 minute (-0.21), delta continuation (-0.07) and the price-only control (-0.19) in commodities at 1 minute.
- **By the bar written down first, only BOOK in commodities is a mechanism**, and it is not tradable: spread about 3.1 bp. Entry one minute later: 0.02 bp left.
- **Flow must beat price.** The best index result, OFI at 5 minutes (+1.01, p 0.016, does not pass the correction), is no better than the price-only twin (+1.13).
- **What we can rule out.** In 39 of 40 commodity cells and 29 of 38 index cells the top of the 95% range is still below full costs. The other 10 are "not shown", not "false".
- Yardstick only: one micro NQ round trip costs about 0.6 bp. Some index numbers are above that before costs, but none of those passes, and price alone does the same.

## Part B: the frozen rules, code unchanged (22 of 23; S08 not run, it needs five levels and every order)
Ranking formula fixed before the run: average t of gross result in index and commodities. n/a = under 30 trades, or not runnable (D12 needs an index leader).

| rank | rule | family | trades idx / com | gross bp idx / com | p idx / com | PF after costs idx / com | score |
|---|---|---|---|---|---|---|---|
| 1 | D08 | CONFIRM | 5 / 700 | 8.7 / 4.8 | n/a / 0.12 | 1.38 / 1.01 | 1.57 |
| 2 | D07 | FADE | 58 / 249 | 3.1 / 2.0 | 0.23 / 0.38 | 0.88 / 0.89 | 1.05 |
| 3 | S09 | BOOK | 120 / 637 | 1.3 / 0.7 | 0.33 / 0.48 | 0.66 / 0.72 | 0.85 |
| 4 | S03 | CONFIRM | 608 / 5131 | 4.5 / -0.6 | 0.02 / 0.46 | 1.04 / 0.75 | 0.80 |
| 5 | S01 | DIVERGENCE | 299 / 1379 | 0.9 / -0.6 | 0.08 / 0.27 | 0.48 / 0.59 | 0.32 |
| 6 | D11 | EXHAUSTION | 279 / 1970 | 0.2 / 0.3 | 0.88 / 0.63 | 0.60 / 0.72 | 0.32 |
| 7 | D01 | OFI | 172 / 1492 | -2.1 / 1.9 | 0.46 / 0.22 | 0.62 / 0.87 | 0.25 |
| 8 | S10 | LARGE | 252 / 3160 | -2.7 / 1.5 | 0.30 / 0.22 | 0.66 / 0.86 | 0.10 |
| 9 | S05 | CONFIRM | 270 / 3267 | 1.4 / -0.6 | 0.60 / 0.63 | 0.87 / 0.76 | 0.03 |
| 10 | D02 | ABSORPTION | 51 / 460 | 3.4 / -1.8 | 0.38 / 0.29 | 0.97 / 0.63 | -0.09 |
| 11 | D03 | TOXIC | 259 / 2209 | -1.3 / 0.4 | 0.45 / 0.72 | 0.62 / 0.79 | -0.20 |
| 12 | D06 | CONFIRM | 569 / 4470 | -1.5 / 0.2 | 0.49 / 0.81 | 0.72 / 0.80 | -0.23 |
| 13 | D10 | CONFIRM | 214 / 4853 | 0.6 / -0.5 | 0.73 / 0.25 | 0.68 / 0.52 | -0.41 |
| 14 | S02 | ABSORPTION | 73 / 1934 | -0.2 / -0.4 | 0.87 / 0.51 | 0.45 / 0.63 | -0.41 |
| 15 | D12 | OFI | 378 / n/a | -0.3 / n/a | 0.68 / n/a | 0.43 / n/a | -0.42 |
| 16 | D04 | LARGE | 68 / 547 | -1.8 / -0.6 | 0.52 / 0.78 | 0.54 / 0.72 | -0.47 |
| 17 | D09 | VALUE | 80 / 925 | -0.9 / -1.1 | 0.71 / 0.48 | 0.63 / 0.65 | -0.54 |
| 18 | S11 | TRAPPED | 154 / 1041 | -0.6 / -1.4 | 0.78 / 0.12 | 0.64 / 0.60 | -0.92 |
| 19 | S04 | EXHAUSTION | 446 / 1490 | -2.3 / -0.2 | 0.04 / 0.86 | 0.47 / 0.73 | -1.10 |
| 20 | S06 | OFI | 562 / 5004 | -0.8 / -0.4 | 0.21 / 0.06 | 0.41 / 0.41 | -1.56 |
| 21 | D05 | CONFIRM | 89 / 2155 | -5.5 / -0.8 | 0.02 / 0.37 | 0.25 / 0.53 | -1.63 |
| 22 | S07 | BOOK | 2 / 816 | -7.7 / -1.3 | n/a / 0.08 | 0.00 / 0.53 | -1.76 |

- **None passes.** Best raw p: S03 in index futures, 0.02 of 43 tests; PF 1.04 after costs there, 0.75 in commodities; second half net -0.03 bp.
- **The order is mostly noise.** D08's first place rests on commodities alone (5 index trades). After the fact: index ranks against commodity ranks -0.1; first half against
  second half +0.38 (index), +0.19 (commodities).
- **This table cannot pick a rule; at most it argues against S06, D05 and S04.** S03's p of 0.02 is what luck gives in 43 tests: three of the index rules are under 0.05
  and two of them lose (D05, S04). (Text corrected after the z-skeptic review; no number changed.)
- Rules under 100 trades in a group are "waiting" there, not false: D02, D04, D05, D07, D08, D09, S02, S07 in index futures.

## Method and checks
- Test plan `PREREG.md`, commit afd7f03d, pushed before any return was computed: 123 planned tests, 121 run (divergence and exhaustion at 60 minutes cannot occur in a two-hour index session). `tests.csv` has all of them; two have no p.
- Errors are clustered by trading day (all contracts of a day together). Entry at the first quote after the signal minute, real spread paid.
- Look-ahead: every threshold comes from the 5 previous trading days; no window or hold crosses lunch, night or a roll in Part A.
- **One correction after a 3-contract smoke run (IF, RB, MA; then IF, IM, RB), before the full run:** the vendor has no data after midnight on Saturdays, so Monday's first
  snapshot carried the missing volume as fake flow (silver: 117 x a normal minute, 14 x after the fix). Flow now counts only inside a session. No rule or threshold was changed.
- Proof line: inferred flow against the same minute's move is +0.37 to +0.65 in all 39 contracts.
- `check.py`: independent rebuild of 832 minutes = identical; random sides give p < 0.05 in 7% of 200 draws; a planted 0.3 bp edge is found at t 7.4.
- Not done: parameter neighbours (planned only for a rule that passes), single-contract claims, bonds. The commodity fee and the index opening fee are assumptions.

## Run it again (raw data goes to a temp folder, never into the repo)
Download the `*9999_*.parquet` files as `<raw>/<CODE>.parquet`, then: `python build.py <raw> <min>`, `python scan.py <min>`, `python rules.py <min>`, `python rules.py <min> --late`,
`python check.py <raw> <min>`, `python finish.py`. Quick slice (12 s): `python build.py <raw> <small> --only IF,IM,RB --days 40`, then `scan.py` and `rules.py` with `<small> --smoke`.
