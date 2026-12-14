# PLAN 6K: the honest road to $6,000 a month

Written 2026-12-14. Paper plan only: nothing bought, armed or changed. Every $ comes from a repo file (listed at the
bottom) or is marked **assumption**. "$6,000 a month" here means **$6,000 kept after tax**, which is about **$8,000 a month
before tax** (25% rough tax pot; payouts are contractor income, nobody withholds tax for you).

## 1. The answer in 6 lines

1. **It is reachable on paper by about month 6 (June 2027), but only in the good branch:** the NQ market keeps
   behaving like Jul-Oct 2026, the bots keep their edge, and you grow from 5 accounts to the best MFFU mix plus a side business.
2. **Today's 5 accounts top out near $3,700 a month before tax** (about $2,800 kept) even in that good market.
3. **The trading edge is not proven yet.** Before 2026 the same rules made about $0. In a 2021-25-like market every account
   just loses its fee. The project's own planning rule says to plan on 25% of 2026's edge: about $1,400 a year.
4. **We find out by about Jan 15-20.** Four checks (section 4). Spend on new accounts only if they pass.
5. **The second leg is the website business with a caller who is paid only per sale.** It is the only lane that does not
   depend on the NQ edge. It has $0 sales so far, so its numbers are guesses too.
6. **Keep both jobs for now.** The quit rule is in section 10.

## 2. Where you are today (real money vs sim money)

| What | Number | Source |
|---|---|---|
| Real cash paid out to you so far | **$0** | research/business/payouts.csv (empty) |
| Spent on evals since Oct 19 | **$392.20** (5 accounts; you still need to confirm) | expenses_draft.csv, card confirm-purchases |
| Sim profit in the accounts (not cash) | +$2,802 | aegis/fleet/FLEET.md s.1 (Dec 10) |
| Builder 50K eval (LIT) | +$1,565, needs $1,435 more | same |
| Builder 25K FUNDED (ATLAS) | +$635, 0 payouts; first $250 request at $1,350 | same + ACCOUNT_RULES.md |
| Builder 25K #2 eval | +$454, needs $1,046 | same |
| Rapid EOD 25K eval / #2 eval | +$256 / -$108; need $1,244 / $1,608 | same |
| Bot down or frozen Oct 19-Dec 9 | 12-17% of trading time, about $1,700 a month in backtest money | AEGIS_SUMMARY item 3 |

## 3. The trading lane: what each MFFU account is worth

Your real prices. Pass % and $ are from 1,000 simulated runs per row (tools/web_public/nq/roi.json, 2026-12-12).
"Good" = a Jul-Oct 2026-like market. "Bad" = a 2021-25-like market.

| Account (your price) | Pass % good / bad | Sessions to pass | Cost per pass good / bad | $ a month, first 6 months, good / bad |
|---|---|---|---|---|
| Builder 50K ($91.80) | 83% / 19% | 7 | $110 / $488 | **$1,204** / -$100 |
| Builder 25K ($63) | 82% / 19% | 8 | $77 / $335 | **$482** / -$58 |
| Rapid EOD 25K ($97.20) | 85% / 7% | 26 | $114 / $1,495 | **$770** / -$54 |
| Rapid EOD 50K ($165) | 91% / 10% | 23 | $181 / $1,650 | **$2,183** / -$101 |
"Cost per pass" = price / pass rate (resets = buying again at your CLUB price). "$ a month" = payouts after MFFU's cut minus
fees, averaged over the first 6 months including the wait for the first payout (1.6-2.7 months after the buy).

MFFU rules that cap the money (docs/ACCOUNT_RULES.md, research/lit/mffu_rules.json):
- **5 sim-funded accounts at most** (Builder 50K x1, Builder 25K x2, Rapid EOD 25K x3, Rapid EOD 50K x3), 10 evals.
- **Builder:** you keep 80%. Each request is $250-1,000 (25K) or $500-2,000 (50K). **The 5th payout moves you to a live account
  and every sim account goes to sleep**, so the bot stops at 4. Most a Builder can ever pay you (4 payouts x 80%): about
  **$2,600-3,200 (25K) / $5,200-6,400 (50K)**; the lower figure applies if the first payout is a small one. After that you
  close it and buy a new one.
- **Rapid EOD:** you keep 90%. Payouts can be daily, at least $500, with **no top limit and no payout count**. It goes live
  (all sims sleep) after a $10,000 day or when MFFU's risk team decides. Their own example: about $7,000 paid.
- Open conflict: the Builder 50K guide says only one Builder can be funded per person. If MFFU reads it that way, the 50K
  cannot fund while ATLAS's 25K is funded. MFFU decides when the 50K passes.

What the whole fleet pays (research/aegis/fleet, Dec 10, real account floors, every MFFU rule, 1,000 runs):

| Today's 5 accounts | Good (Jul-Oct-like) | Great (Jan-Jun-like) | Bad (2021-25-like) |
|---|---|---|---|
| Month 1 (Dec 10-Jan 8, with the holidays) | $674 | $971 | -$19 |
| Average a month, 6 months | $2,975 | $5,302 | -$108 |
| Average a month, 12 months | $3,505 | $6,398 | -$117 |
| Accounts blown up per 6 months | 2.4 | 1.4 | 14.4 |
Before tax, after MFFU's cut and new fees. Months 3-6 in the good market average about **$3,660**.

### How many accounts it takes to keep $6,000 (about $8,000 before tax)
| Market | What it takes | Can we get there? |
|---|---|---|
| Good (Jul-Oct-like) | MFFU's best 5: Builder 50K + Builder 25K + **3 Rapid EOD 50K** = $1,204 + $482 + 3 x $2,183 = **about $8,200** | Yes, but that is MFFU's limit with no room for error. 1-2 accounts at a second firm give the margin. **Math** (adds up the rows above, not one full run) |
| Great (Jan-Jun-like) | Today's 5 already make $6,400; the best 5 make far more | Yes |
| Plan-on (25% of 2026's edge) | Today's accounts make about $120-310 a month | No: it would take 25-60 accounts, and the caps stop that |
| Bad (2021-25-like) | Every account loses its fee | No, at any number of accounts |
The one full model of the "scale" path (writeups/fleet-plan-2026-11-22.md: buy a Rapid EOD 50K, then FundedNext 50Ks, about
$300 a month on fees) says **$7,454 a month averaged over 6 months** in a good market and **-$131** in a bad one. If MFFU moves
a Rapid live at $7,000, it says **$4,583**. That run uses an older engine and assumed the buying started in November.

**Time from today (good market):** a Rapid 50K takes about 23 sessions to pass. Its first payout comes about 2.2 months after
the buy. It needs a free funded slot, which opens when a Rapid 25K dies or a Builder closes after payout 4. Buy #1 on ~Jan 15,
then about one a month: all 3 are paying by about June-July 2027.

## 4. What proves the edge, and when

| Check | Green line | Ready by | Needs |
|---|---|---|---|
| A. LIT on 1-minute bars, 2021-25 (82% of LIT's 2026 profit comes from 1-minute entries never tested before 2026) | Makes money in both 2021-25 halves at real costs | 1-2 weeks after the download | You: free ~15 GB and start the NinjaTrader download (litbase/DATA_REQUEST.md) |
| B. LIT's next 10 trades after Dec 3 | Above -4.19R (about -$1,256). Below that = "probably broken" | about mid-January | PC data reaching the cloud (repo private) |
| C. ATLAS's real entry cost at 20 signals (9 so far, +4.9 ticks) | Under about +5.7 ticks (break-even for its 2021-25 history) | about late January | same |
| D. First real cash | ATLAS payout lands (median request about $710 = about $570 to you; median ~19 sessions from Dec 10) | about Jan 8-15 | You: MFFU KYC + Riseworks once (20 min) |
Also watch the 50K eval: good-market pass in 30 days is 79%, median 7 sessions (FLEET.md s.4).
**All 4 green → scale. Any red → stop buying, let today's accounts run, and put your hours into the side business.**

## 5. The 5 biggest risks

1. **The edge itself.** LIT's 2021-25 result is break-even (PF 0.98-1.01). ATLAS's 2021-25 result is -$77,290 at today's cost
   model, or +$5,294 at the measured cost (only 9 signals). LIT lost $1,382 over its last 10 trades (Oct 17-Dec 3), a 4%
   chance for a healthy LIT. Live so far: 1 eval passed in 8 weeks and $0 paid out.
2. **Every account takes the same trade.** Dec 9: -$1,094 across all 5 at once. About 1 day in 20 loses about $2,482. Three or
   more accounts can die in the same 2 weeks (21-47% of runs). More accounts make the swings bigger; they do not make you safer.
   Ten caps were tested and all 10 cost more than they saved.
3. **Payout caps and the live move.** Builder: 4 payouts, then close. Rapid: if MFFU moves one live, every sim account stops.
   The more you win, the closer this gets. The defensive option is to close a Rapid at about $6,500 paid
   (Nov 22 plan: $35,320 vs $27,500 in 6 months if MFFU moves at $7,000).
4. **One firm.** An MFFU rule change hits everything at once (the PC checks 46 rules every weekday). A second firm spreads firm
   risk but not strategy risk: it trades the same signals.
5. **The PC.** It was offline 12-17% of trading time, it sleeps on battery, and NinjaTrader sometimes does not log back in.
   The fixes are cheap minutes of your time (section 9).

**Is a second firm sensible?** Yes, but later: as a hedge against MFFU's 5-account cap and the live move, and only once
(1) the checks are green, (2) the MFFU slots are full, (3) the firm says yes in writing to the bot and to copying it.
FundedNext Rapid Daily 50K (~$150): about **$870 a month** for LIT alone, up to about $1,546 with ATLAS. Lucid Pro 50K
(~$126, not verified): about **$800 a month**. Both lose money in 2021-25 (firm2-2026-12-02/RESULT.md, cards). The open
questions are in docs/FIRM2_RULES.md. You said "MFFU only", so this one is your yes/no.

## 6. The non-trading lanes the project already built

All are built and $0 is earned so far. All $ are **estimates** (docs/BUSINESS.md, docs/AGENCY.md, docs/MONEY_MACHINES.md,
`python -m agency.money`, money_machines/money_door.json). None needs a paid service to start.

| Lane | $ a month at month 1 / 3 / 6 | Your hours a week | Start cost |
|---|---|---|---|
| **Website agency + a caller paid per sale** | $0 / $0-1,200 / $0-2,600 | about 2 | $0 (free Netlify + Stripe; the caller gets $300 only after a client pays) |
| AI receptionist (an add-on for agency clients) | $0 / $0-130 / $100-500 | about 0.5 | the phone bill (~$40-60 a client) is paid from the client's fee |
| AI training tasks (rating and writing for AI firms) | $0-200 / $200-500 / $200-500 | 3-5 | $0 |
| Fiverr gigs (8 ready) | $0-100 / $0-400 / $200-800 | 6-10 | $0 (Fiverr keeps 20%) |
| Kalshi K8 (paper) | about $0-50 | 0 | $55 bankroll, your key + phrase |
| Digital products / Instagram | $0-50 / $0-100 / $0-100 | 1-3 | $0 |

**Agency details.** Prices are Starter $1,500 + $79 a month, or $149 a month for 12 months with nothing upfront
(agency/pricebook.json). The market rate for a small-business site from a freelancer is $1,500-5,000, and care plans run
$39-200 a month (Clutch 2025, Seahawk/TDL 2025, Levitate 2026, cited in docs/AGENCY.md), so Starter sits at the low end.
The model: about 32 calls per sale (call rates are **guesses**); 2 clients a month = $3,925 in month 6 before the caller's
$300 per sale; 3 a month = $5,887. Lead lists exist: 812 businesses with no website in the first towns. Your state's law bans AI or
robot sales calls without signed consent, so a **real person dials**. You said you will not dial, so the plan uses a
commission caller (the job ad is ready: research/handoff/2026-11-20/caller-job-ad.md).
- Claude does: leads, a free concept site for each business, the call script, email drafts, proposals and invoices, the final
  site, hosting, monthly care edits and reports.
- You do: your business details (once), a Stripe account, picking and paying the caller, a 10-minute call with each owner who
  wants one, and approving each site.
**AI receptionist:** Answering incoming calls is legal; it must say it is an AI and that the call is recorded. The market rate
is $30-300 a month (RingCentral $49 for 100 minutes, Dialzara from $29, Smith.ai from $150: docs/COLD_CALLING_RULES.md,
read 2026-11-14). Our plan is $129 a month + $149 setup at a cost of about $42-62, so roughly $67-87 a client kept. Sell it
only to clients who already pay. Medical offices need a vendor that signs a HIPAA agreement. It is built in simulation, OFF.
**Kalshi:** paper since Nov 19: 26 bets of $2.50, 65% won, +$16.62. History says about +$12 a week at $2.50, but that is
in-sample only. It is not a $6K lane: even 10 times bigger is about $500 a month, and nobody has tested whether the market
can take that size.

## 7. Ranking (money per hour of YOUR time, certainty, time to first $)

| # | Lane | $ per your hour | Certainty | First $ |
|---|---|---|---|---|
| 1 | Keep the 5 accounts alive + fix PC uptime | very high (~$800/h good market) | low-medium | ~Jan 8-15 |
| 2 | Run the 4 checks (prove or kill the edge) | decides everything | - | ~Jan 15-20 |
| 3 | Website agency with a commission caller | ~$300/h if it sells, $0 if not | low (0 sales yet) | 4-8 weeks |
| 4 | Scale MFFU with Rapid EOD 50Ks | very high | low (same edge) | ~2.2 months after each buy |
| 5 | Second firm (FundedNext) | high | low + bot OK still unconfirmed | ~5 weeks after the buy |
| 6 | AI receptionist add-on | medium | low-medium | after the first clients |
| 7 | AI training tasks | $15-30/h | medium (the only "sure" hourly pay) | 1-3 weeks |
| - | Park: Fiverr, products, Instagram, Kalshi live | under $40/h | low | slow |
AI training is the only near-certain cash. It eats the hours you don't have and never gets you out of the jobs, so it is
optional, not the plan.

## 8. The recommended path, month by month

**Base case** = good market + all 4 checks green + Rapid EOD 50K #1 bought ~Jan 15, then about one a month as slots free (plus
FundedNext from month 4 if you say yes) + the agency closes 1 sale in month 2 and about 2 a month after.
**Bad case** = the checks go red, no new buys, the agency closes 1 sale a month from month 4 ($0 if no caller is found).

| Month | Accounts held | Trading | Side | Total before tax | **Kept (~75%)** | Bad case total |
|---|---|---|---|---|---|---|
| 1 Dec 14-Jan 13 | 5 (1 funded) | $700 | $0 | $700 | **$525** | $0 |
| 2 Jan 14-Feb 13 | 6 (+Rapid 50K #1) | $2,300 | $500 | $2,800 | **$2,100** | $0 |
| 3 Feb 14-Mar 13 | 6-7 | $3,500 | $1,200 | $4,700 | **$3,525** | $0 |
| 4 Mar 14-Apr 13 | 7 | $4,300 | $1,800 | $6,100 | **$4,575** | $600 |
| 5 Apr 14-May 13 | 7-8 | $5,400 | $2,200 | $7,600 | **$5,700** | $800 |
| 6 May 14-Jun 13 | 8 | $6,300 | $2,600 | $8,900 | **$6,675** | $1,000 |
Trading months 1-3 = the AEGIS fleet (good market) minus $165 per Rapid 50K bought. Months 4-6 add about $1,400 a month per
Rapid 50K once it pays, over the Rapid 25K it replaces (STATE.md: +$1,495), plus ~$900 from FundedNext. **Math, not one run:**
Claude re-runs it in week 1. Side = `agency.money` at 2 clients a month, less the $300 per sale, rounded down.
**Plan-on case** (25% of 2026's edge): trading about $100-300 a month, agency 1 sale a month: about **$1,500-2,000 a month
before tax by month 6**. In that world the side business is the main road and the $6K takes longer than 6 months.

Rules the path follows:
- No new eval purchase before the Jan 15-20 check date. After it, buy only while LIT's last 40 trades add up above 0R
  (card stop-buying-tripwire: answer YES). Pay for new accounts from payouts. Keep about **$1,500** aside for fees in a bad
  stretch (business-planner-2026-11-26).
- Replace dying Rapid 25Ks and the Builder 25K #2 with Rapid EOD 50Ks, not like for like. Never take a Builder's 5th payout.
- Expect month 1 at $0-700: holiday weeks have been weak in past years.

## 9. The first 7 days (Mon Dec 14 - Sun Dec 20)

**You do (about 80 minutes in total):**
1. **Mon, 5 min (most urgent):** PC plugged in, Windows sleep set to "Never", NinjaTrader "Connect on startup" ticked (skip
   any already done). All 5 accounts' 7-day clock runs out **Wed Dec 16**. The keep-alive trades are Tue Dec 15 at 3:30 PM ET
   and fire only if the PC is on.
2. **Mon-Tue, 10 min:** make the GitHub repo private and add it to the cloud environment (already on your list). That lets
   the PC's trades reach Claude, which checks B and C need.
3. **Sat, 20 min hands-on, then it downloads by itself:** free ~15 GB on the PC and start the NQ 1-minute 2021-25 download
   (research/aegis/litbase/DATA_REQUEST.md). This is check A, the one test of whether LIT is real.
4. **One evening, 30 min:** fill in agency/config.json on the PC (agency name, city, phone, email, mailing address), open a
   free Stripe account, and post the caller ad on one free job board.
5. **1 min each, yes/no:** (a) the stop-buying tripwire: YES (b) Rapid EOD 50K #1 on ~Jan 15, only if all 4 checks are
   green (c) ask FundedNext in writing now, buy only later.

**Claude does:**
1. Watch the PC post and the 7-day clocks every day. One phone line only if something is red.
2. Re-run the scale plan on today's engine: today's 5 → Rapid 50K upgrades → plus FundedNext. Same runs, 4 markets
   (good / great / plan-on / bad), 6 and 12 months. This replaces the "math" rows above with real model numbers.
3. Write the Jan 15-20 decision card: the 4 lines, today's values, and what each answer triggers.
4. Prepare the ATLAS first-payout steps (KYC, Riseworks, the click path) for the day the phone says REQUEST PAYOUT.
5. Agency: 20 concept sites for the first town, the caller pack and portal check, the payment-link texts. No client or lead
   data goes into the repo while it is public.
6. Draft the FundedNext and Lucid questions (docs/FIRM2_RULES.md "Still unconfirmed") for you to send or skip.
7. When the 1-minute data lands, run the pre-registered LIT check (litbase/PREREG.md) and report it in one table.

## 10. The 3 numbers to watch every week (and the quit rule)

1. **Real cash this month** (payouts that landed + side income − fees) against the "Kept" column. The first test is the
   ATLAS payout by about Jan 15.
2. **Bot health:** uptime of 95% or more of trading hours (it was about 83-88%). LIT's trades since Dec 3 stay above about
   -$1,256 over 10 trades. ATLAS's last 40 trades stay above about -$474 (if not, move ATLAS to 1 account).
3. **Agency demos seen:** business owners who looked at their free site this week. Target about 4 a week (about 1 sale every
   2 weeks). Zero for 3 weeks in a row means the caller or the offer is not working.

**Quit rule:** keep both jobs until **real cash kept after tax is at least the take-home of the job you would drop, 3 months in
a row**, and you have 3-6 months of bills saved. Then drop the worse job first. Sim balances and backtests do not count.

## Sources (all in the repo, read-only)
STATE.md; docs/ACCOUNT_RULES.md; research/lit/mffu_rules.json; research/aegis/AEGIS_SUMMARY.md; research/aegis/fleet/FLEET.md
+ results_pc.json (6 and 12 months); tools/web_public/nq/roi.json + payfan_state.json; tools/web_public/business/decisions.json
(cards plan-rapid50k-max2-rebuys, rapid-eod-50k, stop-buying-tripwire, plan-fundednext50k-max2-rebuys, confirm-purchases);
research/writeups/fleet-plan-2026-11-22.md, business-planner-2026-11-26.md; research/fleetplan-2026-12-02/RESULT.md;
research/firm2-2026-12-02/RESULT.md; STRATEGY.md (LIT 2026: 2.9 trades/week, PF 4.07; Jul-Oct PF 2.69; 2021-25 PF 1.01);
docs/AGENCY.md, BUSINESS.md, MONEY_MACHINES.md, COLD_CALLING_RULES.md; agency/pricebook.json; `python -m agency.money`;
research/kalshi_k8_live/EDGE.md; research/business/payouts.csv + expenses_draft.csv. No web search was needed: the market
prices above are the repo's own cited sources from 2025-2026.
