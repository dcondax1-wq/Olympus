# More funded slots outside MFFU: which firms can run the same bot (checked 2026-12-07)

The problem: MFFU caps sim-funded accounts at 5 in all, so the bot's income stops growing there.
The question: which other futures prop firms allow the SAME fully automated NinjaTrader 8 bot (NQ/MNQ intraday, 2-4 trades a week, stop 1 tick beyond the sweep, one target up to 8R)?

Builds on the 12-02 study (`docs/FIRM2_RULES.md`, `research/firm2-2026-12-02/RESULT.md`, 13 firms with quotes and URLs). Re-read on 2026-12-07 on each firm's own help pages:
[OFF] = firm's own page read today, [OFF-12-02] = firm's own page read 12-02, [SEC] = third-party page (unconfirmed). Nothing bought, no account opened, no order placed.

## Comparison (50K accounts)

| Firm | Bot allowed? | Same bot at MFFU too? | NinjaTrader | Funded cap | Price | Drawdown / daily loss | Consistency | Payouts | Inactivity | Verdict |
|---|---|---|---|---|---|---|---|---|---|---|
| **FundedNext Rapid Daily** | yes [OFF, 2026-04-09]. Banned: latency abuse, order flooding, "an EA that incorporates third-party applications such as Telegram" [OFF FAQ 17225788] | **yes, in writing**: "Copy trading between FundedNext and other prop firms is allowed if the trader owns all accounts involved" [OFF 17230319, 2026-09-30]; may check same name | via Tradovate [OFF-12-02] | 5 per household | $149.99 first (list $299.99), then $179.99 | $2,000 EOD, locks at $50,100 / $1,000 daily | none [OFF 18568768, 2026-12-03] | 90%, $250 min, $1,000 max (payouts 1-3), $1,250 (4-5); daily above the $52,100 buffer once the cycle has $500; **ends after payout 5** | 30 days [OFF 17228935] | **#1** |
| **LucidPro (DLL ON)** | yes: "Automated trading systems and trade copiers are permitted" [OFF 11404728] | not addressed; **hedging across firms banned** | via CQG [OFF-12-02] | 5 funded, 5 live, 10 evals per household [OFF 11404617] | list $180, ~$126 with promo [SEC] | $2,000 EOD, locks at $50,100 / $1,200 soft daily | eval none; **funded best day <= 40% of each cycle** [OFF 12890109] | 90%, $500 min, $2,000 first then $2,500; buffer = max loss + $100; live needs >= 1 payout [OFF 12890092, 16558826] | 30 days | **#2** |
| **Bulenox Option 2 EOD** | own bot OK, but must be "reviewed and approved by the Bulenox management team" [OFF-12-02] | not addressed | Rithmic + free NT license; "$100 monthly fee" for a third-party API [OFF qualification] | 5 | $175 + ~$148 activation [SEC] | $2,500 EOD | 40% [SEC] | 90%, weekly (Wednesdays) | not found | **#3 after a written OK** |
| Topstep | only via TopstepX API, not Live; "VPS, VPNs, and remote servers is prohibited" [OFF 11187768] | own accounts only | no NT bot | 5 + 1 Live | $49/mo + $149 | $2,000 EOD | eval 55% | max $2,000 | - | needs a rewrite: no |
| Tradeify | yes with proof + live video | **NO**: "using it across multiple firms is against Tradeify's policy"; scans for similar orders [OFF 10468318, 2026-10-17] | Tradovate | 5 | - | EOD | 35% | - | - | **no: ban risk** |
| Apex | **NO**: bans "fully automated trading systems" (immediate closure) | - | - | - | - | - | 50% | - | - | no |
| Take Profit Trader | **NO**: "We do not allow any automated or bot trading of any kind" | - | - | - | - | - | - | - | - | no |
| Alpha Futures | **NO** [OFF 9508585] | - | no NT | - | - | - | 40% | - | - | no |
| Earn2Trade | effectively no (copiers banned, "unfair advantage" software ban) | - | NT | - | - | - | 30% | - | - | no |
| Elite, Phidias, Top One, YRM | **NO** [OFF-12-02] | - | - | - | - | - | - | - | - | no |
| TradeDay | bans only bought bots, >200 trades/day, bracketing data releases [OFF-12-02] | not addressed | Tradovate | - | - | - | - | - | - | maybe, written yes first |

Prices are list prices (promo codes change often). No real price has been paid at any of these firms.

## $ a month per extra account

Long-run model (12-02 study: LIT's real Jul-Oct 2026 trade list through each firm's rules, 6 months from the eval buy, costs and re-buys in). A good week like Nov 30 - Dec 4 (Zlarior +$905, ATLAS +$578) = about +$905 on a same-size 50K copy.

| Firm (50K) | Cost to start | Model $/mo net of fees | Months 4-6 | A +$905 week becomes |
|---|---|---|---|---|
| MFFU Builder 50K (baseline) | $91.80 | $748 | $947 | 80% split, $500-2,000 a request |
| FundedNext Rapid Daily | $149.99 | **$873** | $1,011 | ~$815, next day above the $52,100 buffer |
| LucidPro (DLL) | ~$126 | **$800** | $1,072 | ~$815, may wait for more days (40% rule) |
| Bulenox Option 2 | $175 + ~$148 (+ maybe $100/mo) | $1,072 (before the $100/mo) | $1,876 | 90%, Wednesdays |

Stacked on the same signals: MFFU + 1 FundedNext + 1 LucidPro ~ **$2,420 a month** vs ~$750 MFFU alone. On 2021-25 data every firm loses money (LIT PF ~1.0 there): all numbers assume the 2026 edge continues.

## Top 3
1. **FundedNext Rapid Daily 50K**: the only firm that says in writing copying to your accounts at other firms is OK; no consistency rule; news allowed; same $2,000 EOD and 4 minis / 40 micros as the Builder 50K (sizing carries over); lowest losing-path share (6.5%). Downsides: $1,000-1,250 requests, account ends after 5 payouts, the Telegram question (risk 2).
2. **LucidPro 50K (DLL ON)**: bots and copiers allowed in writing; no eval consistency; payouts $2,000 then $2,500; cheapest start (~$126); the bot is already built for it (`docs/LUCID_SETUP.md`, off until Lucid's written yes). Downsides: funded 40% best-day rule slows payouts after an 8R day; same-bot-elsewhere not addressed.
3. **Bulenox Option 2 50K**: $2,500 drawdown = most size, highest model $. Downsides: management must approve the bot in writing; NT ATI may cost $100/mo; payout caps and activation fee only from third-party pages.

Not on the list: Topstep (bot rewrite, no Live), every other firm (bans the bot or cross-firm use).

## Risks and ban rules
1. **Never put this bot on Tradeify while it runs at MFFU** (cross-firm ban, order scanning). Apex, TPT, Alpha, Earn2Trade, Elite, Phidias, Top One ban the bot itself.
2. **FundedNext bans "an EA that incorporates third-party applications such as Telegram"**: our bot sends one-way Telegram alerts. Ask in writing, or turn Telegram off for that account.
3. **MFFU Terms 23.1.3** forbid using accounts to "mirror, copy, or coordinate trades in a manner that provides an unfair advantage" (23.3: MFFU decides). Same signals at another firm is most likely fine, but unconfirmed in writing (owner chose not to ask on 11-20).
4. **Never long at one firm and short at another** (Lucid and MFFU ban cross-firm hedging): keep the hedge guard on every new account.
5. **Same trades everywhere**: a bad week hits every account at once; the edge exists only in 2026 data.
6. **Payout reputation (unverified 2026 reviews)**: Lucid Trustpilot ~4.5 (~3,800 reviews, fast payouts; one May 2026 report of 3 unsent payouts then a disabled account). FundedNext ~4.5, 24 h payout guarantee, isolated withheld-payout complaints. Take the first payout small and early at each new firm.
7. **Rules change monthly** (FundedNext 12-03, Tradeify 10-17, Topstep this week): re-check the day you buy and keep the written yes.

## Owner questions before buying (hands only)
- FundedNext chat: "My own fully automated NinjaTrader strategy (through Tradovate) would trade my Rapid Daily account and my accounts at another prop firm. It sends itself Telegram alerts but takes no signals from Telegram. Is that allowed?"
- Lucid chat: the question in `docs/LUCID_SETUP.md`, step 1.

Paper research only; nothing live was changed.

Sources (help-center article ids above): FundedNext helpfutures.fundednext.com/en/articles/ 14298560, 17230319, 18568768, 17228935, 17225788; Lucid support.lucidtrading.com/en/articles/ 11404728, 11404617, 12890109, 12890092, 16558826; Tradeify intercom.help/tradeify/en/articles/10468318; Topstep help.topstep.com/en/articles/11187768; Alpha help.alpha-futures.com/en/articles/9508585; Bulenox bulenox.com/help-center/qualification; Earn2Trade help.earn2trade.com 12034590, 9286647; Apex support.apextraderfunding.com; TPT takeprofittraderhelp.zendesk.com 15171769361053; reviews trustpilot.com/review/lucidtrading.com, propfirmmatch.com.
