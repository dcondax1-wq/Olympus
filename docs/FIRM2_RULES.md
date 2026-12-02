# Firm 2: futures prop-firm rules for the LIT / ATLAS bot (checked 2026-12-02)

What the bot is: fully automated, its own NinjaScript strategy driving NinjaTrader 8 through ATI, run from a home Windows PC (no VPS). It trades NQ/MNQ intraday only (flat before the close, nothing overnight), 2-4 trades a week. Many entries open at 08:30 ET, around news releases. It holds a winner to the target, up to 8R. The same signals also trade the MFFU accounts.

How this was checked: each firm's official help center, rules pages and terms were read on 2026-12-02. Quotes are verbatim, or near-verbatim where the fetch tool summarised the page.
- **[OFF]** = an official page that was read.
- **[OFF-snip]** = an official page that blocked the fetcher (Cloudflare 403); the quote comes from the search engine's copy of that page.
- **[SEC]** = a third-party page. Treat it as unconfirmed.

Prices are the promo or discounted prices seen on 2026-12-02. "List" marks the full price. Results by firm: `research/firm2-2026-12-02/RESULT.md`.

## Verdicts at a glance

| Firm | Bot (fully automated) | NT8 + own strategy | Same bot / copying at another firm | Home PC / VPS | News at 08:30 | Funded consistency | Fit for this bot |
|---|---|---|---|---|---|---|---|
| **FundedNext Futures** | allowed [OFF] | NT8 listed; "any platform integration that connects to Tradovate" [OFF] | **explicitly allowed** across firms, own accounts [OFF] | VPS and VPN allowed [OFF] | allowed on all models [OFF] | Rapid Daily: none; Rapid Pro: 40% | **fits** (Rapid Daily) |
| **Lucid Trading** | allowed: "Automated trading systems and trade copiers are permitted" [OFF] | NT8 on CQG [OFF] | no rule against it; **hedging across firms banned** [OFF] | not published | allowed on Flex / Pro / Direct [OFF] | Flex: none; Pro: 40% per cycle; Direct: 20% | **fits** (Pro or Flex) |
| Bulenox | own bot for personal use OK, but "must be reviewed and approved by the Bulenox management team" [OFF] | Rithmic + free NT license; a 3rd-party API to Rithmic costs $100/mo [OFF] | no rule published | not published | allowed, no blackout [OFF] | Master 40% [SEC, 2025]; Momentum 35% [OFF] | fits with changes (written approval, Option 2 EOD) |
| Topstep | allowed **only via the TopstepX / ProjectX API**; the API is not available on Live [OFF] | **no NT8** (TopstepX only) [OFF / SEC] | own TopstepX accounts; no cross-firm rule [OFF] | **VPS / VPN banned**, own device only [OFF] | **CPI / NFP / PPI ±5 min: no new NQ, MNQ ≤ 3** [OFF] | Standard: none; Consistency path: 40% | fits only after a port to the API (big change) |
| Tradeify | own bots OK, with proof of ownership and a live video [OFF] | NT8 via Tradovate [OFF] | "**using it across multiple firms is against Tradeify's policy**" [OFF] | no explicit rule | allowed [OFF] | Growth 35%, Select none | **no** (while the bot runs at MFFU) |
| TradeDay | bans only bots "purchased from a third party", > 200 trades a day, "bracketing data releases" [OFF] | NT8 via Tradovate [OFF / SEC] | not addressed | "VPN or VPS to mask the location" banned [OFF] | entries are OK; bracketing releases is banned | - | maybe: get it in writing first |
| Apex | "No Automation or Algorithm Usage allowed" [SEC quoting the official page; official pages 403] | - | - | VPN banned | allowed | 50% | **no** |
| Take Profit Trader | "We do not allow any automated or bot trading of any kind" [OFF-snip] | - | - | - | PRO: flat ±1 min of FOMC / NFP / CPI | - | **no** |
| Alpha Futures | "AI, bots, and other automated trading mechanisms is strictly prohibited" [OFF] | no NT8 [OFF] | - | VPS OK, VPN banned | qualified: no orders ±2 min | 40% | **no** |
| Elite Trader Funding | bots need written authorization; "The only automated trading tools currently authorized are the approved trade copiers" [OFF] | NT8 via Rithmic | - | VPS listed as prohibited [OFF] | funded: flat ±5 min | - | **no** |
| Phidias | "fully automated trading algorithms … not permitted" [OFF] | - | - | - | - | - | **no** |
| Top One Futures | "the use of Expert Advisors (EAs) or Bots is not allowed" [OFF] | - | cross-firm copying allowed | - | - | 25% | **no** |
| Earn2Trade | no official automation page found; copiers banned [SEC] | NT8 free | - | - | - | 30% | no / unclear |

The earlier note "only Topstep is conditionally usable beyond MFFU" is **wrong as of 2026-12-02**:
- FundedNext and Lucid both allow fully automated bots on their own help-center pages.
- FundedNext also explicitly allows copying between your own accounts at other prop firms.
- Topstep is the *hardest* fit: it has no NinjaTrader, the API is banned on Live, there is a Tier-1 news window, and VPS is banned.

## FundedNext Futures

| Item | Rule | Quote | URL |
|---|---|---|---|
| Bots | allowed in the Challenge and funded; HFT, latency abuse and order flooding banned | "FundedNext Futures allows the use of automated trading systems, including Expert Advisors (EAs) and trading bots." | https://helpfutures.fundednext.com/en/articles/14298560-is-the-usage-of-automated-trading-systems-eas-and-bots-allowed-in-fundednext-futures |
| Platform | Tradovate, NinjaTrader, TradingView | "Use automated strategies through any platform integration that connects to Tradovate." | https://fundednext.com/general-rules/futures/what-is-allowed |
| Cross-firm copying | allowed when the trader owns every account | "Copy trading between FundedNext and other prop firms is allowed if the trader owns all accounts involved." | https://helpfutures.fundednext.com/en/articles/17230319-what-is-copy-group-trading-policy-at-fundednext-futures |
| VPS / VPN | allowed | "A trader may use a VPS (Virtual Private Server) or VPN (Virtual Private Network)." | https://helpfutures.fundednext.com/en/articles/14264100-can-i-use-vpn-vps-to-trade-in-fundednext-futures |
| News | allowed | "News trading is allowed across all account models with no restrictions on timing or news event type." | https://fundednext.com/general-rules/futures/what-is-allowed |
| Consistency | Rapid Daily none; Rapid Pro none in eval, 40% funded; Flex 40% in eval, none funded | "Rapid Daily has no consistency rule at any stage." | https://helpfutures.fundednext.com/en/articles/17230245-is-there-any-consistency-rule-to-be-followed-in-the-fundednext-futures-challenge-fundednext-account |
| Drawdown (50K) | Rapid Daily: $2,000 EOD trailing, locks at $50,100, **$1,000 DLL**; Rapid Pro: same with no DLL; Flex: $1,500 | "updates once per day based on your highest balance that day" | https://helpfutures.fundednext.com/en/articles/18568768-fundednext-futures-rapid-daily |
| Payouts | Rapid: $500 cycle profit, $250 min, max $1,000 (payouts 1-3) then $1,250 (4-5), 90% split; Rapid Daily pays daily above a $52,100 buffer; **the account concludes after the 5th reward** | - | (model pages above) ; https://helpfutures.fundednext.com/en/articles/16522296-road-to-live-trading-rapid-flex-direct |
| Caps | 5 active funded accounts per user / household; 10 issued a month | "Up to $750,000 in total allocation at any one time." | https://helpfutures.fundednext.com/en/articles/17225812-how-many-accounts-can-i-hold-with-fundednext-futures-and-what-is-the-maximum-allocation-available |
| Price (50K) | Rapid Daily list $299.99, **$149.99** first purchase; Flex list $141.99, **$74.99** with FNFLEX | - | https://helpfutures.fundednext.com/en/articles/17228899-what-are-the-available-account-sizes-and-their-prices-in-fundednext-futures |
| Breakers for 8R / intraday | none hard. The small payout caps ($1,000-1,250) cut the gain from big 8R days. The $1,000 DLL caps the size. | | |

## Lucid Trading (support.lucidtrading.com, every row [OFF])

| Item | Rule | Quote | URL |
|---|---|---|---|
| Bots | allowed; HFT banned; microscalping (> 50% of profit from holds ≤ 5 s) banned | "Automated trading systems and trade copiers are permitted" | https://support.lucidtrading.com/en/articles/11404728-other-trading-activities |
| Platform | NinjaTrader, Tradovate and TradingView on CQG; Rithmic platforms | "CQG supported platforms: NinjaTrader, Tradovate, TradingView" | https://support.lucidtrading.com/en/articles/11404614-lucid-trading-supported-platforms |
| Cross-firm | no rule against the same strategy; **hedging across firms banned** | "Hedging between different firms or funded platforms" is prohibited | https://support.lucidtrading.com/en/articles/11404734-prohibited-hedging |
| News | allowed on Flex / Pro / Direct (banned only on LucidDaily) | "Traders may enter or exit positions around scheduled or unscheduled news events… without it being a breach" | https://support.lucidtrading.com/en/articles/11404728-other-trading-activities |
| Consistency | Flex: 40% in eval, none funded. Pro: none in eval, **40% per payout cycle** funded. Direct: 20%. | "Your largest single-day profit must be no more than 40% of your total profit during the payout cycle." | https://support.lucidtrading.com/en/articles/12890109 |
| Drawdown (50K) | $2,000 EOD trailing, locks at $50,100 once the account closes above $52,100; DLL $1,200 (soft) on Pro | "Once the account exceeds the trail, the MLL locks at the initial balance plus $100" | https://support.lucidtrading.com/en/articles/12890136 |
| Payouts | 90/10, $500 min. Flex: 5 days of $150+, 50% of profit capped at $2,000, no buffer. Pro: $500 cycle goal, buffer $52,100, max $2,000 then $2,500. 5 payouts, then a live review. | "Traders may take up to 5 payouts from each LucidFlex account after which they will be moved live." | https://support.lucidtrading.com/en/articles/12945796 ; https://support.lucidtrading.com/en/articles/16558826-new-live-structure |
| Caps | 10 evals, 5 funded, 5 live per household | "Up to 5 active funded accounts per household or family." | https://support.lucidtrading.com/en/articles/11404617-maximum-number-of-accounts |
| Price (50K) | Flex list $177 (no DLL) / $127 (DLL); Pro list $223 / $180. With the 30% promo (SOPF, 2026-12-02): Flex ~$124, Pro (DLL) ~$126 [SEC] | "One-time fee, no monthly rebilling" | https://saveonpropfirms.com/prop-firms/lucid-trading/accounts |
| Breakers | Flex funded scaling plan: 20 micros to +$1K, 30 to +$2K, then 40. Flat by 4:45 PM ET. Pro's 40% cycle rule delays payouts after a big 8R day. | "All positions must be closed by 4:45 PM EST" | https://support.lucidtrading.com/en/articles/12945808-lucidflex-scaling-plan |
| VPS / home PC | not published (Terms page returned 403) | | |

## Bulenox

| Item | Rule | URL |
|---|---|---|
| Bots | Terms: "any third-party algorithm, automated trading software … must be reviewed and approved by the Bulenox management team before use". The FAQ allows tools you built yourself "for the account owner's personal use". "Scalping algorithms" and the DTC bridge are banned. | https://bulenox.com/legal/Terms_of_Use.pdf (updated October 2026) |
| Platform | Rithmic + free NinjaTrader license. "If a trader chooses to connect to Rithmic through a Third-Party API … a $100 monthly fee applies" (does NT8 ATI count? ask). | https://bulenox.com/help-center/qualification |
| Drawdown | Picked at purchase, for life. **Option 1** = trails in real time **including open profit** (bad for 8R holds). **Option 2** = EOD trailing + scaling + soft DLL. | https://bulenox.com/accounts-pricing |
| News | "CPI, FOMC, NFP — no blackout windows" | https://bulenox.com/ |
| Payouts | 90/10, weekly on Wednesdays (Master); funded (real) considered after 3 payouts. Per-payout caps / 10 days / $1,000 minimum come only from a 2025 secondary source. | https://bulenox.com/help-center/funded ; https://tradingfinder.com/props/bulenox/rules |
| Caps | "Up to five Master-level accounts at once" | https://bulenox.com/accounts-pricing |
| Price | Qualification 50K $175 one-time (30 days); coupon BULENOX (amount not shown) | https://bulenox.com/accounts-pricing |

## Topstep (help.topstep.com, all [OFF])

| Item | Rule | Quote | URL |
|---|---|---|---|
| Bots | API only | "Custom automated strategies and bots are allowed via the TopstepX / ProjectX API" | https://help.topstep.com/en/articles/11187768-topstepx-api-access |
| Live | no API | "No, Live funded accounts are not allowed to trade through the ProjectX API." | same |
| Device | home PC only | "All trading activity must originate from your personal device… Running automation on a VPS can result in account suspension" | same |
| News | CPI / NFP / PPI | "Minis (ES, RTY, YM, NQ…): No new opening transactions permitted during the 10-minute window surrounding the release (5 minutes before, 5 minutes after)." | https://help.topstep.com/en/articles/13613539-risk-adjustments-high-risk-high-volatility |
| Eval consistency | 55% of the target; going over raises the target, it is not a fail | "Your single best day of profit must stay at or below 55% of your Profit Target." | https://help.topstep.com/en/articles/8284208-consistency-at-topstep |
| Payout | 90/10, min $125, 50% of the balance, 50K cap $2,000 (Standard path, 5 winning days ≥ $150) | "Minimum Payout: $125" | https://help.topstep.com/en/articles/8284233-topstep-payout-policy |
| Call-up | all XFAs close when moved Live | "When the call-up comes, all Express Funded Accounts (XFA) close." | https://help.topstep.com/en/articles/10657969-live-funded-account-parameters |
| Caps / price | unlimited Combines, 5 XFAs, 1 Live; 50K $49/mo + $149 activation per XFA; API $14.50/mo with a code | | https://help.topstep.com/en/articles/14289835-topstep-pricing-and-payment-questions |

## Tradeify (official help center mirrored at intercom.help/tradeify)

- **The rule that blocks this bot:** "While you may use the bot on your personal accounts, using it across multiple firms is against Tradeify's policy." / "We will also require a live video of you enabling the code on your own PC." Source: https://intercom.help/tradeify/en/articles/10468318-guidelines-for-traders
- **What fits otherwise:**
  - NT8 via Tradovate.
  - News allowed.
  - EOD drawdown with a lock at $52,100.
  - 5 funded accounts.
  - "We scan to ensure there are no similar orders on other accounts."

## Banned outright (official or official-snippet quotes)

- **Apex:** the official pages returned 403. QuantVPS (2026-11-08) quotes the Prohibited Activities page: "No Automation or Algorithm Usage allowed." Source: https://www.quantvps.com/blog/apex-trader-funding-automated-trading-bots
- **Take Profit Trader:** "We do not allow any automated or bot trading of any kind"; "All trades must be manually executed by the trader". Source: https://takeprofittraderhelp.zendesk.com/hc/en-us/articles/15171769361053
- **Alpha Futures:** "The use of AI, bots, and other automated trading mechanisms is strictly prohibited across all account types." Source: https://help.alpha-futures.com/en/articles/9508585-prohibited-trading-practices
- **Elite Trader Funding:** "The only automated trading tools currently authorized are the approved trade copiers listed above." Source: https://elitetraderfunding.app/help/trade-copier-disclaimer
- **Phidias:** "The use of robots, fully automated trading algorithms, or any other form of automated trading is not permitted." Source: https://phidiaspropfirm.com/rules
- **Top One Futures:** "No, the use of Expert Advisors (EAs) or Bots is not allowed on your accounts." Source: https://intercom.help/top-one-futures/en/articles/10907920-can-i-use-ea-s-bots

## Still unconfirmed

Ask in writing; a written answer is what protects a payout.
- **FundedNext:**
  - Does NT8 ATI on a Tradovate-routed account count as an allowed "platform integration"?
  - Is the Rapid Daily eval target $3,000 on 50K? (The figure is from the October study.)
- **Lucid:**
  - Is a home PC / VPS fine? (The Terms page could not be read.)
  - What is the Flex DLL amount?
- **Bulenox:** written approval of the bot; whether ATI triggers the $100/mo fee; the Master payout caps.
- **Apex:** re-read the official pages from a normal browser (they returned 403 here).
