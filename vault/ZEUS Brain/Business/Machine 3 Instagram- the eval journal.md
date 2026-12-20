---
tags:
  - zeus/business
  - business/machine
type: "machine"
n: 3
source: "docs/MONEY_MACHINES.md"
---

# Money machine 3: Instagram: the eval journal

Instagram: the eval journal(trading routines, no results)

| Startup cost | Hours / week | At 3 months | At 12 months |
|---|---|---|---|
| $0 | 2-3 | $0-30 | $50-400 (tracker sales + disclosed affiliate links) |

> [!warning] Risk
> Medium: strict rules (no profit claims, #ad on every paid link).

## First steps

1. Second Instagram, Professional account. 2. Schedule the 30-day plan. 3. Link the eval tracker in the bio.

## The plan in full

> [!note]- docs/MONEY_MACHINES.md
> ### Where to sell them (fees and rules, searched 2026-11-14)
>
> | | Payhip (free plan) | Gumroad | Etsy |
> |---|---|---|---|
> | Fees | 5% a sale + Stripe/PayPal fees; Plus $29/mo = 2%, Pro $99/mo = 0% | 10% + $0.50 a sale (30% on sales its Discover page brings); card fees on top in third-party 2026 guides | $0.20 a listing (4 months) + 6.5% + 3% + $0.25 processing (US); Offsite Ads 12-15% only on sales they bring |
> | You keep from $17 | about **$15.36** | about **$14.01** | about **$14.94** |
> | Paid out | straight to your PayPal / Stripe | to your bank; a 2026 newsletter reports a $100 minimum until you verify identity ($10 after) | Etsy Payments to your bank |
> | Rules that matter here | sells digital files; tax handling not confirmed in the search | lists "prohibited investments" and reviews online-trading and stock-market products more closely | digital files must be your own work (no resold templates); AI-made items are "designed by" and disclosed in the description |
> | Best for | the first store (lowest fee, no monthly cost) | a second store (its Discover page can bring buyers) | search traffic for templates and planners |
>
> ### Built end to end: the Prop Eval Tracker ($17)
>
> `money_machines/products/eval_tracker/`: **`Prop_Eval_Tracker.xlsx`** (Rules, Log, Dashboard, Size; works in Excel and Google Sheets;
> 1,424 formulas, recalculated with LibreOffice: 0 errors), **`prop_eval_tracker.html`** (the same tracker as an offline web page with a
> chart, CSV export and backups; a Content-Security-Policy blocks every network call), **`How_to_use.pdf`** (2 pages), `LICENSE.txt`,
> `README.txt`, the listing copy (`listing.md` / `listing.json`: title, description, 13 Etsy tags, FAQ, fee table, rules), and the
> pictures (`cover.jpg` 1280 x 720, `cover_square.jpg` 2000 x 2000, `app_screenshot.jpg`).
>
> - It tracks **the buyer's own rules**: EOD trailing, intraday trailing or static max loss, where the trail stops, daily loss limit,
>   consistency rule, minimum days; per day the net P&L and, if known, the day's low and high. It shows drawdown left, the max-loss
>   level, target left, the consistency check and a status (OK / CAREFUL / DAILY LIMIT / BREACHED / TARGET MET), and sizes the next
>   trade with our "size follows the stop" rule (contracts = risk / (stop x $ per point + costs)).
> - One math in three places: `eval_math.py` (Python), the spreadsheet formulas and the web page's JavaScript. LibreOffice recomputes the
>   spreadsheet in 3 scenarios and Chromium runs the JavaScript: both equal the Python (`--verify`, `tests.test_money_machines e`).
> - It names no prop firm, shows no results, promises nothing and says it is not affiliated with anyone; the description says AI coding
>   tools helped (Etsy's rule).
> - The upload file: `python -m money_machines.products.build_eval_tracker --zip` packs the 5 buyer files into
>   `money_machines/out/products/prop_eval_tracker_v1.0.zip` (plain Python, works on the PC). Rebuilding the files themselves (no flag) needs openpyxl and Chromium.
>
> **List it (owner, about 20 minutes):** 1. Free Payhip account. 2. New product > Digital download: upload the zip, paste the title and
> description from `listing.md`, add `cover.jpg` and `app_screenshot.jpg`, price $17. 3. Put the link in the Eval Journal bio.
>
> ### Built: four more (team D2, 2026-11-14; `money_machines/products/catalog.json`, tests `tests.test_digital_products`)
>
> | Product | Price | You keep per sale (Payhip / Gumroad / Etsy) | What the buyer gets | Upload zip |
> |---|---|---|---|---|
> | **Website templates** for local businesses (`site_templates/`) | $24 | $21.80 / $20.10 / $21.27 | 5 one-page sites (trades, home & garden, cafe with a menu board, salon and barber with price lists), the offline **Site Editor** (fill in a form, add photos and a colour, download `index.html`), a step-by-step PDF guide (free hosting, own domain, launch check, review rules) | `python -m money_machines.products.build_site_templates --zip` |
> | **30-day social media kit** for local businesses (`social_kit/`) | $14 | $12.59 / $11.39 / $12.22 | the offline **Post Maker** (30 editable designs in 12 layouts, 8 colour looks or own brand colours, logo and photo upload, 4:5 / 1:1 / story sizes, PNG or a zip of all 30 + captions sheet), 150 captions in 13 groups with the name filled in, the 30-day plan (PDF + CSV), a how-to guide | `python -m money_machines.products.build_social_kit --zip` |
> | **First clients agency starter kit** (`agency_kit/`) | $19 | $17.20 / $15.75 / $16.75 | a 30-day plan PDF, 7 editable .docx (outreach scripts with the CAN-SPAM lines, discovery call, proposal, service agreement **marked NOT LEGAL ADVICE**, onboarding, honest reviews and referrals, service checklists), an agency tracker (prospects with DUE follow-ups, dashboard, pricing calculator, invoice log) and an invoice + quote spreadsheet | `python -m money_machines.products.build_agency_kit --zip` |
> | **Trader's daily routine planner** (`trader_planner/`) | $14 | $12.59 / $11.39 / $12.22 | 16 undated printable pages in US Letter and A4 (plan, rules, pre-market routine, daily plan, trade log, reviews, habit tracker, mistake log, if-then plans, playbook, emotion check-in) + a spreadsheet journal with a process dashboard; process only, no signals, no results | `python -m money_machines.products.build_trader_planner --zip` |
>
> All five zips at once: `python -m money_machines.products.build_all --zip` (plain Python; writes `money_machines/out/products/`). Each product folder
> holds `buyer/` (exactly the zip's content), `shop/listing.md` (title, description, 13 tags, FAQ, refund line, the price reasoning with the
> comparables, the fee table, the listing rules) and 6 covers (`cover_1..3.jpg` 1280 x 720 for Gumroad / Payhip, `cover_1..3_square.jpg`
> 2000 x 2000 for Etsy). Rebuilding the files (not needed to sell) needs openpyxl, python-docx, LibreOffice and Chromium.
>
> **Why these four (the catalogue's plan, judged):** the website templates and the social kit stayed, upgraded: an editor turns HTML templates
> into something a non-coder can use, and the Post Maker replaces "Canva links" (which need the owner's own Canva work) with designs that
> work without any account. The $9 Google-profile checklist and the $11 review kit were the weakest: thin content that the platforms' own help
> pages give away, a price where the fixed fees take about 10%, and (for reviews) the most misuse risk. Both are now documents inside the
> $19 agency kit (`07_Service_Checklists.docx`, `06_Reviews_and_Referrals.docx`). The trader planner takes the fourth place: it pairs with
> the $17 eval tracker for the Eval Journal audience (a $25 bundle later).
>
> **Honest rules built in (and tested):** no outside links in any buyer file (`kit.SHOP_HOSTS` is empty until there is a shop), no
> third-party brand names (81 names checked in every file and the listing text, so the listings say "spreadsheet" and "social media", never an
> app name), no income, result, ranking or pass promises, neutral file metadata, the "made wi

Back to [[ZEUS Business]]
