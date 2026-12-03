# MFFU rules re-check 2026-12-02 (before the Dec 3 Rapid EOD 25K buy; WORKLIST #14)

How: `python -X utf8 tools/rules_watch.py` (the daily watcher, network) + 14 MFFU pages fetched and read by hand (help center + the
Builder / Rapid EOD plan pages; text kept in the session scratchpad, not committed). Compared with `docs/ACCOUNT_RULES.md` and
`research/lit/mffu_rules.json`. **Nothing that sizes or trades was changed.**

**Result: 46 / 46 watched rules unchanged** (`{"ok": 46, "changed": 0, "missing": 0, "unreachable": 0}`): targets, MLL, soft DLL,
max micros, consistency (Rapid eval 30%, Builder funded 50%), buffers $1,100 / $2,100, payout min / max, 2 traded days a cycle,
5 Builder sim payouts, accounts per user, inactivity 7 days, T1 news 2 minutes, the Rapid $10,000 live day.

## Prices (the Dec 3 buy)
| Plan | MFFU today | Ours | Same? |
|---|---|---|---|
| Rapid EOD 25K | "One-time fee **$97** Based on current promotions", list **$162**, $0 activation ([plan page](https://myfundedfutures.com/plans/rapid-eod)) | $97.20 | yes |
| Builder 50K | $153 list, "Discounted Price (40% OFF - 2 uses only) $92", 30% off $107 ([50K guide](https://help.myfundedfutures.com/en/articles/14290805-builder-plan-50k-a-comprehensive-guide)); site banner "Save 40% On Any Plan With Code CLUB" | $91.80 | yes (already in the rulebook note) |
| New-customer promo | "New to MFFU? Get 50% off your first eval." (Builder plan page) | not us (not a new customer) | - |

## What is new or worth a line (4)
| # | MFFU's words (page) | Ours before | Money / risk | Done here |
|---|---|---|---|---|
| 1 | **Rapid EOD live path is now published.** "Live transition on Rapid EOD 25k Plan follows the same rules as standard Rapid 25K." ([Rapid EOD 25K](https://help.myfundedfutures.com/en/articles/16727601-rapid-eod-25k-a-comprehensive-look)); "Both versions of Rapid EOD follow the existing Rapid Live values for their account size, with the same triggers, Live parameters, and Reserve." ([DLL version](https://help.myfundedfutures.com/en/articles/18337038-rapid-eod-with-dll-a-detailed-look)). Standard Rapid: "$10,000 net profit achieved in a single trading day (automatic transition), or Consistent payout performance reviewed and approved by our Risk Management Team" ... "any profit exceeding $10,000 for that trading day is forfeited" ([Rapid live](https://help.myfundedfutures.com/en/articles/13134718-understanding-rapid-live)) | rulebook `rapid_eod_25k.live` = "not published for Rapid EOD", status unknown; the bot already warns at a $6,000 Rapid day (engine/payout_autopilot WARN_10K_AT) | a live move puts EVERY sim account to sleep ("You cannot trade both Sim and Live data at the same time") | rulebook -> confirmed, ACCOUNT_RULES rows updated; the warn guard is branch `e1-asks` (#20) |
| 2 | Rapid live account: "Drawdown Floor: Max Loss threshold stops at $0" (not +$100); Rapid 50K live 3 / 30 micros (the plan page's third rules table, which shows the same $0 floor, says 4 / 40 for the 50K: unclear, not ours) ([Rapid live](https://help.myfundedfutures.com/en/articles/13134718-understanding-rapid-live), [plan page](https://myfundedfutures.com/plans/rapid-eod)) | not in ACCOUNT_RULES | none while sim | note only |
| 3 | Payout speed: "All payouts are processed in 6-12 business hours **excluding holidays**" ([first payout](https://help.myfundedfutures.com/en/articles/11542406-guide-to-your-first-payout-quick-and-easy-process)); "Most payouts are approved instantly. If a manual review is required, processing may take up to 6-12 business hours **on weekdays**" ([payout policy](https://help.myfundedfutures.com/en/articles/13745661)) | STEPS says "Paid in 6-12 business hours" | a request on Dec 24 afternoon can land after Dec 28 | holiday line in the payout alert: branch `e1-holiday` (#10) |
| 4 | Pass -> funded is fast: "Barring an account needing to undergo a brief review (typically in less than 24 hours) you'll be notified ... and have the ability to insta-upgrade to a sim-funded account via your dashboard" ([eval to funded](https://help.myfundedfutures.com/en/articles/16498635)) | WORKLIST #25 feared "days to weeks" | a passed eval waits about a day, not weeks: the 7-day inactivity risk is small; still asked in docs/MFFU_SUPPORT_ASKS.md | note only |

## Unchanged, quoted (the ones the Dec 3 buy and the 50K pass depend on)
- Account limits ([eval to funded](https://help.myfundedfutures.com/en/articles/16498635), Sep 4 2026): "up to **5 active Sim-Funded
  Accounts** when holding only $25K and/or $50K"; "Rapid EOD $25K: Maximum of 3 ... Builder $25K: Maximum of 2 ... Builder $50K:
  Maximum of 1"; "10 active Evaluation Accounts".
- **The conflict is still there**: 50K guide (Oct 21 2026) "Only one Sim Funded account may be active per user at any time on the
  Builder Plan" and "Active Accounts Allowed: 1 Builder Account per user"; Builder plan page "One account per user. Built for focus,
  not for stacking."; but the 25K guide "Traders may have up to 2 Sim Funded accounts, per user, at any time on the Builder 25k Plan".
  ATLAS (Builder 25K funded) + a passed 50K = the open question #1 in docs/MFFU_SUPPORT_ASKS.md. Ask before the 50K passes ($921 to go).
- Inactivity ([inactivity](https://help.myfundedfutures.com/en/articles/16596524)): "7 consecutive calendar days ... This includes
  simulated funded accounts. An inactivity breach on a Sim Funded account results in the forfeiture of all profits"; "Traders taking a
  vacation should notify the customer support team if they will not be trading for more than 7 days."
- Holidays ([permitted times](https://help.myfundedfutures.com/en/articles/9558251)): "During holiday trading hours, auto-liquidation
  will not occur at the half-time market close, and the trader is responsible for closing the positions." (the bot flattens itself).
- Rapid EOD 25K eval: $1,500 target, $1,000 EOD MLL, 30% consistency, 4 days, 2 / 20, $0 activation; funded: buffer $1,100, $500
  min, daily, 90/10, "Net Profit Since Last Payout $250", T1 news "Not allowed" ([plan page](https://myfundedfutures.com/plans/rapid-eod)).

## Nothing for the owner to decide from this check
The one rule that changed status (#1) makes the bot's existing $6,000 Rapid-day warning a confirmed rule, not a guess. Next full
check: before the 50K pass or Dec 9, whichever comes first.
