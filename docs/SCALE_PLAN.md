# Scale plan: the next 90 days of account buys (Dec 3 2026 - Mar 3 2027)

Paper plan, nothing bought by Claude. Sources: `research/fleetplan-2026-12-02/RESULT.md` (branch research-fleetplan),
`research/firm2-2026-12-02/RESULT.md` + `docs/FIRM2_RULES.md` (research-firm2), `research/payoutmax-2026-12-02/RESULT.md`
(research-payoutmax). Questions to the firms: `docs/OWNER_EMAILS.md`.

## The money first

| Piece | Expected cash to you | Bad market (2021-25-like) | New fees, max |
|---|---|---|---|
| MFFU fleet plan K (to Mar 31) | **+$9,072** Jul-Oct-like / +$13,806 Jan-Jun-like (worst 10%: +$222) | **-$845** | **$1,305** (2026-like worst path); $2,547 bad-market worst |
| + FundedNext Rapid Daily 50K (only after email 3 = yes) | about **+$870 / month** per account (6-month H2 avg; first ~1-2 months are the eval) | about -$22 / month | **$450** (cap: 2 evals in 90 days, $149.99 + $299.99 list re-buy) |
| + Lucid Pro 50K (only after email 4 = yes) | about **+$800 / month** per account | about -$33 / month | **$252** (cap: 2 evals, ~$126 each with the promo) |
| Rapid funded 1-micro mode under $100 room (owner yes/no, payoutmax) | +$65 to +$83 per Rapid in 90 days | +$6 | $0 |
| **Whole stack** | MFFU + FN + Lucid ≈ **$2,420 / month** on 2026-like markets (firm2 stack, 1 x 50K each) | ≈ -$69 / month; loses in 88% of paths | **at most $2,007** (2026-like) / **$3,249** (bad market) |

**Max fees at risk over 90 days: $2,007**, and never more than $3,249 even in the worst bad-market path. That is the whole
downside: evals cost fees, funded accounts start at $0 and cannot lose your money.

## The trigger for every buy (the W3 tripwire)

**W3 = LIT's last 40 trades summed in R** (Decide card `stop-buying-tripwire`, still open; recommend yes). Green = sum >= 0R
(today +30R). Red = below 0R: buy nothing new at any firm; open accounts keep trading. Green again when a free Sim eval passes.

| When | Buy | Cost | Only if |
|---|---|---|---|
| Dec 3 | 2 x MFFU Rapid EOD 25K (hold 3 Rapids) | $194.40 | W3 green; not already bought |
| A Rapid fails / its funded account is lost | 1 Rapid EOD 25K next morning (keep 3) | $97.20 | W3 green AND a funded slot is free (email 2) |
| A Builder fails / is lost / closes after payout 4 | re-buy it: 25K $63, 50K $91.80 | $63-$91.80 | W3 green; never take a Builder's 5th payout |
| FundedNext answers yes (email 3) | 1 x Rapid Daily 50K | $149.99 | W3 green AND the 2nd-firm work below (S + M items) is done and paper-tested |
| That FN eval fails | 1 re-buy, then stop for the 90 days | $299.99 | W3 green |
| Lucid answers yes (email 4), FN funded and paying 2+ weeks | 1 x LucidPro 50K | ~$126 | W3 green; cross-firm hedge guard live |
| That Lucid eval fails | 1 re-buy, then stop | ~$126 | W3 green |
| Bulenox | nothing in these 90 days | $0 | written approval + no $100 fee first (email 5) |

Phone line: `Buy only when W3 is green and a slot is free; 2nd firm only after its written yes.`

## Correlated-loss warning

Every account trades the same signals. They win together and **lose together**:
- MFFU plan K: **47% chance that 3+ accounts die in the same 2 weeks** (the Christmas stretch), vs 22% if you buy nothing.
  "Stop after 3 dead in a row" fires in half of the good winters; the brake is W3, not a dead-account count.
- A 2nd and 3rd firm add money, not safety: on 2021-25 every firm loses (the 3-firm stack loses in 88% of paths).
  One bad month hits every firm at once, so the fee cap above is the real limit.
- MFFU's 5th payout / a Rapid $10,000 day moves you live and puts every MFFU sim to sleep. The other firms keep trading.

## What the bot needs to trade a 2nd firm (no code here; S = hours, M = a day or two, L = a week+)

| Item | Size | Why |
|---|---|---|
| Per-firm NinjaTrader connection (FN = a 2nd Tradovate connection in NT8; Lucid = CQG/Rithmic) + allowlist entry per account | **S** | `engine/ninjatrader.py` already routes by account name with an allowlist and per-account lock |
| Per-firm rules file (DLL $1,000 FN / $1,200 Lucid, trailing $2,000, buffer $52,100, payout caps, Lucid 40% cycle) + sizing preset | **M** | the 50K firms are not MFFU Builder rules; size must respect each DLL |
| Router limits: one signal -> N accounts, max entries per firm, a firm-level kill, per-firm flat time (Lucid 4:45 PM) | **M** | today's router is MFFU-shaped |
| Cross-firm hedge guard (no opposite positions across all firms, LIT vs ATLAS lanes included) | **M** | Lucid bans hedging between firms; today's guard (`engine/account_b.py`) works inside MFFU |
| Payout + dashboard tracking per firm (balance shown as firm shows it; FN pays daily above the buffer) | **S** | money must reach the dashboard automatically |
| Topstep (API port) | **L** | not planned |

## Decide card proposal (the lead adds it to `tools/web_public/business/decisions.json` after FundedNext's written yes)

```json
{"id":"fundednext-start","question":"FundedNext said yes in writing: buy 1 Rapid Daily 50K ($149.99) and run the same bot on it, once W3 is green and the 2nd-firm wiring is paper-tested?","why":"A 2nd firm adds accounts past MFFU's 5-funded cap; FundedNext allows bots, VPS and copying to your accounts at other firms (official pages, 2026-12-02).","impact":"About +$870 a month per account (6-month avg, Jul-Oct-like; MFFU + FN stack $1,620/mo vs $748 MFFU 50K alone); about -$22 a month in a 2021-25-like market; max fees 90 days $450.","impact_usd":870,"options":["yes","no","later"],"status":"open","source":"docs/SCALE_PLAN.md; research/firm2-2026-12-02/RESULT.md","applies":"a buy + per-firm NT connection, rules preset, router limits, cross-firm hedge guard (lead builds; paper first)","added":"2026-12-03","usd_month":870,"usd_month_by":{"jan_jun":915,"jul_oct":873,"y2021_25":-22},"risk":"same signals as MFFU: a bad month hits both firms at once; $1,000 DLL caps size; payouts capped $1,000-$1,250 and the account ends after the 5th","recommend":"yes","recommend_why":"Lowest lose-money share of every firm tested (6.5% of 6-month paths) and the only firm that allows cross-firm copying in writing.","waiting_on":"FundedNext written yes (docs/OWNER_EMAILS.md #3)","valued":"2026-12-02","answered":null}
```
