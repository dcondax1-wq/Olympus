---
tags:
  - zeus/business
  - business/machine
type: "machine"
n: 2
source: "docs/MONEY_MACHINES.md"
---

# Money machine 2: Instagram: local business growth tips

Instagram: local business growth tips(feeds the agency)

| Startup cost | Hours / week | At 3 months | At 12 months |
|---|---|---|---|
| $0 | 3 | $0-100 | $100-600 (agency clients it brings, not Instagram pay) |

> [!warning] Risk
> Low. Slow growth; posting alone does not sell.

## First steps

1. New Instagram, switch to a Professional account. 2. Schedule the 30-day plan in Meta Business Suite (free). 3. Send interested owners to the free website check.

## The plan in full

> [!note]- docs/MONEY_MACHINES.md
> ### The rules that matter (searched 2026-11-14)
>
> - **Automation:** Instagram's terms ban automated data collection and artificial likes, follows and comments, and Meta has sued
>   automation services. Scheduling and publishing through Meta's own tools or the official API is allowed. So: **we post, we never
>   like, follow, comment or DM by bot.**
> - **The free scheduler:** Meta Business Suite (Planner) schedules Instagram posts, carousels, Reels and Stories, reported as up to
>   **75 days ahead** (older pages say 29) and about 25 scheduled posts a day. No token, no code, free.
> - **The publishing API (Instagram Graph API):** a **professional account** (Business or Creator); a free Meta developer app with
>   `instagram_business_content_publish` (Instagram Login, no Facebook Page needed) or `instagram_content_publish` (Facebook Login +
>   a Page). For your own account the app's Standard Access works while you have a role on the app (third-party guides say no App
>   Review is needed; check Meta's page). Images: **JPEG on a public https address**, 4:5 to 1.91:1, up to 8 MB. Two calls: create a
>   container, then publish. **Limit: 100 API posts per rolling 24 h in Meta's guide, "currently 50" on its reference page:** read
>   `content_publishing_limit` before each post. Tokens: short-lived 1 hour, long-lived **60 days**, refresh after the first 24 h.
> - **Hashtags:** Instagram has been rolling out a **5-hashtag limit** since December 2025 (some 2026 pages still say 30). We use at most 5.
> - **FTC (US):** disclose any paid or affiliate relationship **in the caption, before "more"**, not only in the bio or in a pile of
>   hashtags; "#ad" or "Ad" works. Fake reviews and sentiment-based rewards are banned by the 2024 rule. Earnings claims must be
>   typical and backed up ("results not typical" does not fix a misleading claim); the FTC proposed in January 2025 to extend its
>   earnings-claim rule to money-making and coaching offers.
> - **Trading content:** CFTC Rule 4.41 requires a set warning when simulated results are shown by trading advisors; whether a creator
>   counts as one is a legal question we avoid by **never showing results, simulated or real**: only rules, routines and labelled math examples.
>
> ### The two accounts
>
> | | **Main Street Growth** (`local_growth`) | **The Eval Journal** (`eval_journal`) |
> |---|---|---|
> | For | local business owners | traders in prop-firm evaluations |
> | Makes money by | sending owners to the agency's free website check (one client = the Starter site, $1,500 + $79/mo since Nov 21) | the eval tracker product ($17), later disclosed affiliate links, sponsored posts once it has an audience |
> | Plan | 30 posts from Mon 2026-11-16, 11:45 ET; Thanksgiving, Black Friday, Small Business Saturday and holiday-hours posts land on their days | 30 posts from Mon 2026-11-16, 07:30 ET (before the open); a holiday-week post on 11-23 |
> | Look | AGORA ivory (light) | AGORA night (dark) |
> | Hard rules | no ranking promises; examples labelled; honest-review advice only | education only; every caption ends with the risk line; numbers only in "Example only" posts; no results, profits, passes, payouts or signals; a paid link starts the caption with "Ad" |
> | Plan files | `money_machines/plans/local_growth_30d.md` (+ `.json`) | `money_machines/plans/eval_journal_30d.md` (+ `.json`) |
> | Sample image | `docs/shots/money_machines/local_growth_day01.jpg` | `docs/shots/money_machines/eval_journal_day04.jpg` |
>
> Make the images (Chromium, about 10 seconds for 30): `python -m money_machines.content_plan --all --render` writes
> `money_machines/out/content/<account>/dayNN.jpg` (1080 x 1350 JPEG), `index.html` (the posting sheet: image, caption, alt text) and
> `schedule.csv`. A new month: `--fresh` (next Monday) or `--start YYYY-MM-DD`. When team B5's content kit is installed
> (`agency/content/designs.py`), the cards use its embedded open fonts (Fraunces, Manrope) like the agency's own posts; `--style FILE`
> overrides colours and fonts.
>
> ### How to post (simplest first)
>
> 1. **Meta Business Suite, by hand (recommended):** open the posting sheet, then Planner > Create post: upload the image, paste the
>    caption, add the alt text, pick the time. A week takes about 15 minutes. No token, nothing to break.
> 2. **The API, automatic (optional, later):** make a free Meta developer app, add your own Instagram as a tester, put the long-lived
>    token in a private file outside the repo (`~/.config/olympus/instagram.json`), put the images online at a public https folder, then
>    once a day: `python -m money_machines.ig_post --plan money_machines/plans/local_growth_30d.json --image-base-url https://.../ --live`.
>    Without `--live` it is a dry run. It reads Instagram's own limit first, posts at most 1 a day (our cap, never above 25), keeps a
>    ledger so a day is never posted twice, stops on any rate-limit error and never prints the token.
>
> **Stays human:** replying to comments and DMs (no auto-DM tools), approving each week's posts, the accounts themselves.
>
> ### Growth and money, honestly
>
> - There is no good public data for brand-new accounts. Buffer's 2026 benchmark is about 7.5% follower growth a month across its
>   accounts, and Socialinsider reports engagement down about 24% year on year. **Plan for 100-1,000 followers in the first 3 months**
>   at one post a day (our estimate, not a promise).
> - Sponsored posts: published 2026 rate cards put nano creators (1k-10k followers) at about **$10-250 a post** and micro (10k-100k)
>   at $100-1,500, with finance 2-3x higher. Instagram's own pay features need followers first (Gifts about 500, Subscriptions about 10,000).
> - So the money is **indirect**: agency clients from the local account, product sales and disclosed affiliate links from the eval journal.
>   Prop-firm affiliate programs are team B6's research; join one only with a clear "Ad / affiliate link" first line every time.
>
> ---

Back to [[ZEUS Business]]
