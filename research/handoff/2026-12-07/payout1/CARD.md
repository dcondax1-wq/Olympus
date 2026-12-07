# ATLAS first payout: $1,350 or $1,600? (ASC-006, decision card `atlas-first-payout`)

Paper research only. Nothing live changed; the owner decides. Re-run 2026-12-07 15:09 ET of the payodds payout-schedule engine
(`research/payodds/paysched.py` -> `research/payoutmax-2026-12-02`), ATLAS funded only, 1,000 paired paths per market, 126 sessions
(6 months), today's live sizing, costs in, MFFU Builder 25K funded rules (buffer $1,100, $250-$1,000 a request, best day <= 50%,
80% to you). Script + raw numbers: `payout1.py`, `payout1.json` (this folder).

**Start state = today's board (15:05 ET):** ATLAS +$867 profit, floor -$117 (room $984), unchanged since the payodds run, so the
6-month cash numbers reproduce paysched.json exactly ($2,441 / $2,528 Jul-Oct-like). Data ends 2026-10-16 (the Oct-Nov drought is not in it).

| | **A: $1,350** (today: ask the $250 minimum as soon as allowed) | **B: $1,600** (ask once $500 sits above the buffer) |
|---|---|---|
| Still to make from +$867 | **$483** | **$733** |
| First payout within 2 weeks (10 sessions) | 40% Jul-Oct-like / 60% Jan-Jun-like / 21% 2021-25-like | 33% / 45% / 14% |
| First payout within 4 weeks (20 sessions) | 66% / 82% / 28% | 59% / 74% / 21% |
| First payout ever (6 months) | 98.3% / 98.0% / 38.2% | 98.3% / 97.7% / 32.8% |
| Median wait for the first payout | 14 / 8 / 10 sessions | 16 / 11 / 13.5 sessions |
| Median first payout to you (after 80%) | $495 / $441 / $472 | $639 / $651 / $690 |
| Paid to you in 6 months (mean) | $2,441 / $2,583 / $268 | **$2,528 / $2,731 / $281** |
| vs A (paired, +- 1 s.e.) | - | **+$87 +-8 / +$147 +-11 / +$13 +-5** |
| No first payout at all (blown or stuck under $100 room) | 1.7% / 2.0% / 61.8% | 1.7% / 2.3% / 67.2% |

**$ at risk while waiting (B):** the account carries ~$250 more profit before the first cash; if it dies in that stretch, the
first payout A would already have banked (median ~$441-495 to you) is gone. That happens in 0 / 0.3 / 5.4 more runs in 100
(Jul-Oct / Jan-Jun / 2021-25-like). The account's own floor does not change ($1,000 EOD trailing, locks at +$100).

**In plain words:** B pays a little more in every market tested (about +$15-25 a month in 2026-like markets, ~$2 a month in a
2021-25-like one) because the first request is bigger. A gets the first cash about 2-3 trading days sooner and, in a bad market,
5 in 100 more runs reach a first payout at all. Your Nov 23 reason for A ("take it sooner ... so we can immediately buy more
accounts") still holds; B is only worth it if the cash is not needed this month.

**On YES ($1,600):** the lead changes the ATLAS first-payout alert line only (engine/funded_life / account_b first_at_min -> the $500-above
line, push text only; never sizing, never an order). **On NO:** nothing changes. Claude never requests a payout.

Honest limits: ~40 independent 2026 weeks behind the bootstrap (the real spread is wider); payout state assumed as payodds (48 h done,
earlier best day $634 in this cycle); no data after Oct 16.
