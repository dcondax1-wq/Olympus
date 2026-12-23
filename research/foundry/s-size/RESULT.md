# s-size RESULT (Foundry W4 row 14, night 12-23): ONE card. ATLAS funded at 20% of the room (live 40%) earns more AND blows up less. Evals: keep 40%. Fleet cap: no.

PREREG 7c0cea16 (committed alone, before any run). Research only: no engine/, live_model*.json, server.py change; no orders.
Engine = d-risk's live-sizing MFFU engine (night-1223-d-risk @ 7e23fccb), restructured per trade, + s-funded's fix (open loss
counts against the floor). Reproduction: with the open-loss check off, LIVE gives d-risk's published numbers exactly
(B50 97.5% / 0.2% / $749 ...). 2,000 block-bootstrap paths, seed 23, same paths for every variant, costs + owner fees in.
Re-run: `python -X utf8 research/foundry/s-size/run.py` (~40 s), table: `python research/foundry/s-size/table.py`.
Full table (every variant x account x period, walk PF / DD, January): RESULT_TABLE.md.

## Owner $/month vs live (2026 Jan-Jun / Jul-Dec / 2021-25), and blow-ups
| account | live $/mo | 10% room | 20% room | 30% room | x(1-DD/limit) | fixed $250/$500 | fixed $400/$800 |
|---|---|---|---|---|---|---|---|
| Builder 50K eval | 749 / 315 / -38 | -90 / -163 / +24 | -9 / -29 / +23 | -5 / -10 / +14 | -502 / -176 / +23 | +87 / +92 / **-26** | +23 / +32 / -50 |
| Builder 25K eval | 341 / 124 / -24 | -135 / -124 / +14 | -12 / -20 / +14 | -2 / -12 / +10 | -292 / -108 / +14 | +127 / +110 / -9 | +66 / +80 / -32 |
| Rapid EOD 25K eval | 2,821 / 579 / -41 | -1,986 / -572 / +26 | -170 / -169 / +31 | **+212 / +23 / +16** | -2,466 / -522 / +10 | -547 / +126 / -36 | -453 / +57 / -42 |
| **ATLAS funded 25K from $0** | 297 / 119 / -4 | -2 / -13 / +12 | **+29 / +24 / +7** | +13 / +3 / +3 | -230 / -75 / +5 | +122 / +116 / +3 | +56 / +42 / -21 |

Blow-ups: every smaller size (10-30%, and the DD scaler) cuts eval blow-ups to ~0% in 2026 and from 44-81% to 0-12% in
2021-25, but mostly by leaving the eval alive and unfinished, not by passing it (2021-25 pass odds fall). Fixed $ risk RAISES
blow-ups a lot (B25 eval 1% -> 13-17% in H1, 54% -> 71% in 2021-25): it fails the safety rule everywhere.

## Verdict (PREREG rule: higher $/mo in all 3 periods, Holm p < 0.05 over 31 tests, blow-ups not higher)
- **CARD: A20 on the ATLAS funded account** (risk 20% of the room a trade instead of 40%). +$29 / +$24 / +$7 a month; funded
  accounts lost per 6 months 0.24 -> 0.00 (H1), 0.30 -> 0.00 (H2), 1.21 -> 0.53 (2021-25); first payout odds 92 -> 96% / 74 -> 81%,
  median 26 -> 22 / 44 -> 36 sessions; Holm p ~1e-34. Why it works: near the floor, 20% of the room no longer fits 1 micro on
  wide-stop ATLAS trades, so those are skipped instead of risking the account (PF 3.06 -> 3.44 in H1).
- Near miss, no card: Rapid EOD eval at 30% (+$212 / +$23 / +$16, safer) but Holm p 0.58 (Jul-Dec gain is thin, p 0.02 alone).
- Builder evals: 40% stays. 20-30% are safer but earn less in 2026 (B50 -$9 / -$29, B25 -$12 / -$20).
- Fixed $ (C1/C2): more money in 2026 but far more blow-ups. DD scaler (B): kills the money. No.
- **Fleet cap (one signal across the 5 accounts):** $500 cap -$4,480 / -$1,427 a month; $1,000 -$882 / +$164; $1,500 +$3 / +$126 /
  +$5 (not significant, Holm 1.0). No card: d-review's leak 2 does not survive as a cap rule.

## January from today's balances (18 sessions from Jan 5; 2026 pool / 2021-25 pool)
| account | live: pass or 1st payout / blown | ATLAS-funded at 20% |
|---|---|---|
| Zlarior B50 eval (+$1,238) | 72% / 0%  (26% / 4%) | - |
| Zlarior 25K #2 (+$155, $273 room) | 35% / 4%  (7% / 27%) | - |
| Rapid EOD 25K (+$238) | 14% / 1%  (1% / 26%) | - |
| Rapid EOD 25K #2 (-$114) | 9% / 1%  (0% / 26%) | - |
| ATLAS funded ($429, $546 room) | first payout 31% / blown 7%, $79 to you  (6% / 58%) | **30% / 0%, $76  (7% / 0%)** |

## Limits (honest)
- The p-values compare variants on the SAME resampled paths of ONE history: they show the difference is not path noise, not
  that the future repeats. The card's 2021-25 gain is small (+$7/mo); its strength is the safety, in all 3 periods.
- Live ATLAS funded also has streak_shrink 2, max 2 trades a day, never opposite LIT: not in the sim, so live is already a bit
  safer than "LIVE" here and the real gap may be smaller.
- Open-loss fix: at live room-based sizing a full stop never reaches the floor, so it changed nothing for LIVE; it bites only
  the fixed-$ variants. News bans, the Jan 5 pause, and the 7-day rule are not modelled.
- Card = owner yes/no only. The setting exists (engine/account_b.py funded_room_pct, allowed 0.1-0.6, today 0.4).
