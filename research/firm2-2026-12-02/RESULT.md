# Firm 2: which prop firm can run the bot next to MFFU (2026-12-02)

**Question.** MFFU limits how many accounts one person can hold, and moves you live after 5 sim payouts. Which other futures prop firm can run the same fully automated bot? The bot is NinjaTrader 8 with its own strategy, run from a home PC on NQ/MNQ, intraday, holding winners up to 8R. And what does one account at that firm pay a month?

**Answer.** Two firms fit today, both by their own help-center text:
- **FundedNext Futures (Rapid Daily 50K):**
  - Bots are allowed.
  - Copying to your own accounts *at other prop firms* is explicitly allowed.
  - VPS and VPN are OK.
  - News is OK.
  - There is no consistency rule at any stage.
- **Lucid Trading (LucidPro 50K):**
  - Bots and copiers are allowed.
  - News is OK.
  - There is no consistency rule in the eval; the funded account has a 40% per-payout-cycle rule.
  - Hedging across firms is banned, but the bot never holds opposite positions.

The old note "only Topstep is conditionally usable beyond MFFU" is wrong. Topstep is the hardest fit:
- It has no NinjaTrader.
- Bots run only through its API, and the API is banned on Live.
- VPS is banned.

Rules with quotes and URLs: `docs/FIRM2_RULES.md`. Numbers: `results.json`. Sim: `firm2_sim.py`.

## $ a month per account (LIT's real trades, costs in)

**How it was run:**
- **Trades:** LIT's live-rule trades, 631 in 2021-11..2026-10 (120 in 2026), with $1.90 per micro round trip and 1 tick of slippage.
- **Engine:** the same rule engine as the October study (`tools/lit_funded_firms.py`). The path runs eval → activation → funded → payouts, over 6 months from buying the eval.
- **Re-buys:** a failed eval or a lost or finished account is bought again.
- **Samples:** 1,500 Monte Carlo paths.
- **Sizing:** the owner's live presets for every firm (eval two_week, room_f 0.4; funded 60% of the room, ≤ $1,500 a trade). The firms are compared on the same bot.
- **Prices:** discounted prices seen 2026-12-02 (list prices are in the rules doc).
- **Spans:** H1 = Jan-Jun 2026, H2 = Jul-Oct 2026 (the check: **quote H2**), 2021-25 = reference.

| Plan | price | eval pass ≤ 2 wk H1/H2 | pass ≤ 60 sessions H1/H2 | funded $/mo once funded (H2) | **6-month net $/mo H1** | **H2** | months 4-6 $/mo (H2) | 6 months lose money (H2) | 2021-25 $/mo |
|---|---|---|---|---|---|---|---|---|---|
| MFFU Builder 50K (baseline) | $91.80 | 48% / 42% | 77% / 94% | $914 | $771 | **$748** | $947 | 8.3% | −$14 |
| **FundedNext Rapid Daily 50K** | $149.99 | 48% / 42% | 77% / 94% | $700 | $915 | **$873** | $1,011 | **6.5%** | −$22 |
| **Lucid Pro 50K (DLL)** | ~$126 | 48% / 42% | 77% / 94% | $1,035 | $800 | **$800** | $1,072 | 10.5% | −$33 |
| Lucid Flex 50K | ~$124 | 2% / 1% | 56% / 86% | $989 | $486 | $570 | $904 | 13.6% | −$28 |
| FundedNext Flex 50K | $74.99 | 1% / 1% | 56% / 80% | $719 | $371 | $417 | $664 | 15.3% | −$17 |
| Topstep 50K (after an API port) | $63.50/mo + $149 | 14% / 21% | 77% / 89% | $1,008 | $524 | $673 | $1,009 | 9.2% | −$55 |
| Bulenox 50K Option 2 (EOD) | $175 + $148? | 53% / 55% | 84% / 95% | $1,732 | $1,103 | $1,072 | $1,876 | 10.6% | −$70 |

**How to read the table:**
- **Why some evals are slow:** Lucid Flex and FundedNext Flex have a 40% best-day rule in the eval. The bot's "one winner passes" sizing then has to spread the target over several days.
- **Topstep's news window costs almost nothing:**
  - Only 1 trade in 5 years *opened* inside the 08:25-08:35 CPI / NFP / PPI window.
  - The bot's 08:30 trades were already open; the rule bans only new openings.
  - Topstep is slow for other reasons: the 55% eval rule, the monthly fee, the 5 winning days of $150+, and the payout capped at 50% of the balance.
- **Bulenox looks best but is the least certain:**
  - Its $2,500 drawdown allows 1.25× size.
  - Its payout caps after payout 3, and its $148 activation fee, come from a 2025 secondary source.
  - It needs written bot approval.
  - The NT8 API fee ($100/mo) is unknown and **not** in the numbers.
  - Treat it as a third option once those are answered.
- **On 2021-25 every firm loses** (LIT has PF ~1.0 there). Like the October study, this is a bet that 2026's edge continues.

### Stacked on the same signals (H2, mean over 6 months, net of fees)

| Accounts | $/mo (6 months) | $/mo months 4-6 | 6 months lose money | all accounts lose a funded account |
|---|---|---|---|---|
| MFFU Builder 50K alone | $748 | $947 | 8.3% | - |
| MFFU + FundedNext Rapid Daily | **$1,620** | $1,959 | 6.7% | 1.3% |
| MFFU + Lucid Pro | $1,548 | $2,019 | 8.2% | 1.1% |
| MFFU + FundedNext + Lucid Pro | **$2,420** | $3,030 | 6.9% | 1.1% |

On 2021-25 the 3-account stack is −$69 a month and loses money in 88% of the paths. The accounts take the same trades, so they win and lose together.

## Owner shortlist

**Top 2:**
1. **FundedNext Futures Rapid Daily 50K.**
   - About **+$870 a month per account** (H2, 6 months, net of the $150 eval).
   - It has the safest risk profile here: 6.5% of paths lose money.
   - Its official page is the only one that says, in writing, that copying to your accounts at other firms is fine.
   - Up to 5 funded accounts.
2. **Lucid Trading LucidPro 50K.**
   - About **+$800 a month per account**.
   - Bots and copiers are allowed in writing; news is allowed; there is no eval consistency rule.
   - Up to 5 funded accounts per household.

**What the bot would need changed (no code here):**
- One more NinjaTrader connection per firm:
  - FundedNext: a Tradovate login in NT8.
  - Lucid: CQG or Rithmic in NT8.
- The account router copies LIT's signal to the new account names with each firm's own size cap:
  - FundedNext Rapid Daily: $1,000 soft daily loss.
  - Lucid Pro: $1,200 soft daily loss.
- A per-firm rules entry in the account-rules table, so the dashboard and payout tracker know each firm's numbers:
  - **FundedNext:** buffer $52,100; payout max $1,000 ×3, then $1,250 ×2; the account ends after 5 payouts.
  - **Lucid:** buffer $52,100; payout max $2,000, then $2,500; a 40% best-day check per payout cycle, which delays the request and never risks the account.
- A guard that the bot never holds opposite directions across firms. Lucid bans cross-firm hedging. LIT already blocks an ATLAS entry against its open trade; keep that rule.
- Nothing changes for 8R holds or the intraday close: both firms use EOD trailing that locks at +$100, and both close at 4:45 PM ET or later.

**$ upside:**
- MFFU Builder alone: about $750 a month.
- Adding one FundedNext and one Lucid: about **$2,400 a month** (months 4-6: about $3,000).
- Each firm allows up to 5 funded accounts. More accounts add $ roughly per account, but all of them ride the same trades.

**Risks:**
1. **Same trades everywhere.** A bad month hits every account at once.
2. **2021-25 loses money.** The whole edge is 2026 (PF ~1.0 before).
3. **NT8 ATI is not named word for word at FundedNext.** Its page says "any platform integration that connects to Tradovate". Lucid lists NT8 but its Terms (VPS / home PC) could not be read.
4. **Small payout caps.** FundedNext pays at most $1,000-1,250 a request and ends the account after 5 payouts, so it needs a re-buy (included in the numbers).
5. **Rules change monthly.** Get written answers from support before buying; the questions are in `docs/FIRM2_RULES.md` → "Still unconfirmed".

Paper research only. Nothing live changed.
