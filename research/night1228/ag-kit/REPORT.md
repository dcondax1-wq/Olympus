# Sales kit for roofers (night of 12-28, branch `night-1228-ag-kit`)

Nobody was contacted, nothing was published, no price changed. No real shop is named in any commit; the call sheet with the names and numbers is a private file outside git.

| What | Result |
|---|---|
| Words for the phone | `agency/roofing_kit.json`: three openers by reason, who picks up, voicemail, the small ask, eight objections, the close, a next step after every call |
| Papers for the meeting | `agency/roofing/`: offer (1 page), agreement (1 page), proof report marked SAMPLE (1 page), first 7 days (2 pages, MHIC number on day 1) |
| Nightly machine | one setting, `agency/focus.json`: `roofing`, `remodelers` or `all` |
| First real run, 12-28 ~22:50 ET | 229 Maryland roofers within 35 miles; 97 with a true reason to call (68 no website found, 15 dead, 14 weak); 21 of them within 10 miles, 33 within 20; 16 websites not checked yet |
| Drafts written | 0, on purpose: no shop has proof of life on file yet |

$: the plan is about 200 calls to a first client (a guess). 97 shops with up to three tries each is at most about 290 calls, 20 working days at 15 a day: enough for about one client, not for five. After that: the 17 roofers with a dated site, a wider circle, or the switch to remodelers. One client = $500 + $299 a month = $1,397 in the first three months.

## 1. The numbers on his phone, today

1. In the Claude app, open a private chat on Olympus and send this one line (works once this branch is on `pc`):
   `Run "pip install duckdb && python tools/agency_bot.py run --check 260 --guess 60 --public-out ''", then send me data/agency_bot/today.html as a file. Commit nothing.`
2. About 4 minutes later, tap the file. It lists the next 40 roofers, nearest first: **1. Look on Google Maps**, **2. Call**, and what to say.
3. Five times yes on their Google listing, then call: it says roofer, 10 or more reviews, 4.3 stars or better, a review from the last 12 months, nobody writes that they took money and vanished.

Not tested: whether the Claude app lets the Call button dial from inside a file. If it does not, the number can be typed, and the Google listing has its own Call button.

**Do Not Call list.** The numbers are not checked against it yet. Business lines are outside that list, a one-person shop's cell may not be (`docs/COLD_CALLING_RULES.md`). Until the check, he calls only
when the Google listing shows the same number. To do the check: a free account at telemarketing.donotcall.gov, five area codes free: 301, 240, 410, 443, 667. His hands only: it asks for his details and his word on the rules. Then
`python -m agency.dnc_scrub` and the machine drops listed numbers by itself.

On the PC (when it is back): `python tools/agency_bot.py sheet`, then open `data/agency_bot/today.html`.

## 2. The public phone list, `tools/web_public/agency/portal/calllist.json` (findings only, nothing removed)

| Question | Answer |
|---|---|
| Is it public? | Yes, twice: in the public repo, and live at `/agency/portal/calllist.json` on his site (opened 12-28: 4,929 shops, 4,483 with a phone) |
| Who needs it? | The hired caller's page (`agency/portal/`). That page is locked with "Not set up yet" because no passphrase was ever set, so nobody can use the list there today |
| Who else reads it? | the top 100 page, for the phone number of a shop (`agency/leads/top100io.js`); JARVIS's 120-shop list is made from it (`tools/bizpack_list.py`), the finished list has no phones |
| Tools | `agency/dnc_scrub.py`, `agency/nightly/callgate.py`, `agency/nightly/hold.py`, `agency/nightly/proof.py` (phone of a proven shop), `agency/trade_scripts.py --coverage`, `tools/dial_sheet.py`, `tools/site_factory.py` (copies it to the neutral host) |

**What breaks without it** (tried in a throwaway copy, eight suites with and without the file):

| Part | Without the file |
|---|---|
| Caller page | "Could not load the list"; it is locked anyway |
| Top 100 page on the phone | the shops stay, their phone numbers go |
| Website factory's export | refuses: "portal file missing: calllist.json" |
| Tests that then fail | web_portal, w26_a_leads, w26_v-private, w26_j-dnc, agency_nightly, trade_scripts, site_factory |
| Nightly machine, focus, roofing kit | nothing |

**Removing this one file does not make the numbers private.** Every one of its 4,383 different numbers is also in other public repo files: `agency/portal/first100.json` and `next500.json` (both also live on the site),
`agency/leads/leads.json` and `agency/leads/towns/*.json` (also streets and emails; the site holds them back, the repo does not), `research/web_leads/counties/*.json`. Together those hold 20,678 numbers. Old versions stay in the
repo's history either way. All of it is free public map data, so this is about looks and rules, not a leak of his own data.

Advice: (1) stop publishing the three portal lists to the site (small, one skip rule plus the top 100 page saying "number on your private sheet"); (2) move the lists to a private repo as one job, with the seven suites reading a made-up list.
Both need the lead: they touch the site build.

`renaissance/agency_bot.json` on `pc` still names 30 real shops as waiting drafts. The first nightly run with the focus on replaces them with "A roofer in Frederick".

## 3. For a lawyer to read, before the first signature

| What | Why |
|---|---|
| Two agreements that do not agree | `agency/makers/papers.py` (the one in this kit): cap = 12 months of payments, the finished pages are theirs once paid, work pauses after 30 days late. `agency/billing/render.py`: cap = 3 months, design only licensed while they pay, six months' price to buy it out. Pick one. I used the first: it is one page, fairer and easier to sell |
| 3-month minimum, then month to month | the words for renewal, stopping (30 days' notice) and charging a card every month |
| "Reply I agree by email" | whether that is enough instead of a signature |
| Ownership and "you may use everything you send us" | photos of customers' houses |
| Maryland sales tax, 3% | whether it applies to the setup, the monthly work, both or neither |
| Review requests to the roofer's customers | texts need the customer's consent; every customer is asked, no gift |
| MHIC number in ads | the roofer's duty, but we make the ad. The checklist stops the launch without the number |
| Insurance words | the kit bans "free roof", paying a deductible and handling a claim |
| A sales tax number and business registration of his own | before the first invoice |

## 4. For the lead: wiring and open points

1. `agency/roofing_kit.json` is not published. `objections.cheaper` names a competitor and `switch` is our own call math: keep both off public pages.
2. The openers say "I built a sample site for roofers". True only when the page session's sample is online. Not before.
3. The nightly cloud job needs no new command: it reads `agency/focus.json`. A cloud run has no private folder, so it finds and ranks but drafts nobody. To get drafts, the proof has to live somewhere private that the job can read: his private notes repo is the
   natural place. Not built.
4. The bot has no page change: the Agency page's cards show "A roofer in <town> (name on your private sheet)", a wording it already had for person-named shops.
5. `agency/trade_scripts.json` says never a third call; this kit and the top 100 page use up to three tries (day 0, 3, 7). Pick one rule.
6. "Live in 5 days" comes from the offers file, not from the price book.
7. Open owner question, not used anywhere: first three roofers at $0 to start, if we may show their numbers.
8. Tests: `python tests/run_area.py agency` = 38 of 44 suites pass. The other six (agency_storefront, agency_upsells, web_expert, web_audit, web_demos, web_showcase) stop at their browser part because this cloud machine has no
   Python Playwright; nothing else in them fails. This branch changes no screen. Run them once on a machine that has it before landing.
   `run_area.py privacy` = 17 of 22: two need `fastapi` (not here), three stop at older files (names and digits in files this branch does not touch); none names a file of this branch. Smoke 11 of 11.
9. Fixed on the way: a stray capital in every agreement's "What we do"; the Call engine's second email offered a "free sample" nobody makes; an old script sheet had stale counts; a bot test carried a real roofer's name.
