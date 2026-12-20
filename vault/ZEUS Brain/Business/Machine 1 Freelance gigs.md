---
tags:
  - zeus/business
  - business/machine
type: "machine"
n: 1
source: "docs/MONEY_MACHINES.md"
---

# Money machine 1: Freelance gigs

Freelance gigs(Fiverr first, then Upwork and Contra; 8 gigs in `docs/GIG_PACK.md`)

| Startup cost | Hours / week | At 3 months | At 12 months |
|---|---|---|---|
| $0 (Upwork Plus $19.99/mo optional later) | 6-10 | $0-400 | $500-2,000 |

> [!warning] Risk
> Low money risk. Account ban if a platform rule is broken. Slow start (new sellers wait weeks for the first order).

## First steps

1. Fiverr seller account in your real name, finish the ID check. 2. Publish the logo and Google-profile gigs today (their tools are ready). 3. Answer every message the same day; deliver with the checklist.

## The plan in full

> [!note]- docs/MONEY_MACHINES.md
> The pack: **`docs/GIG_PACK.md`** (generated from `money_machines/gig_pack.json`): 8 gigs, each with title, 5 search tags,
> description, 3 priced packages, FAQ, buyer questions, the delivery checklist, the exact command that makes the deliverable and the
> revision policy, plus Upwork proposal templates and the daily routine.
>
> | Gig | Packages ($) | Owner's time (min) | Tool that makes it | Ready? |
> |---|---|---|---|---|
> | Fast mobile website for a local business | 120 / 260 / 480 | 35 / 55 / 90 | B1 site generator (`python -m agency.build_site`) | when the agency kit is merged |
> | Simple logo + brand kit | 25 / 55 / 95 | 20 / 35 / 50 | `python -m money_machines.brand_kit` (built here) | yes |
> | Google Business Profile set-up + checklist | 35 / 75 / 140 | 25 / 50 / 75 | `python -m money_machines.gig_pack checklist` (built here) | yes |
> | Honest review system (QR card + scripts) | 30 / 60 / 110 | 15 / 30 / 50 | B4 review booster (`agency/upsells/make_review.py`) | when merged |
> | Website speed + SEO fix report | 35 / 70 / 140 | 25 / 45 / 90 | B3 website grader (`agency/storefront/grade.py`) + PageSpeed Insights by hand | when merged |
> | Landing page | 70 / 140 / 250 | 25 / 45 / 75 | B1 site generator (one page) | when merged |
> | A month of social posts + images (12 or 20) | 45 / 85 / 140 | 30 / 45 / 70 | B5 social-post machine (`agency/content/make_posts.py`) | when merged |
> | Chat widget install | 25 / 55 / 95 | 15 / 35 / 55 | a free chat service by hand, or B4's widget (`agency/upsells/make_chat.py`) | by hand yes |
>
> A paid order becomes the agency tools' input with one line: `python -m money_machines.gig_pack order --gig <gig> --name ... --category ...
> --city ...` writes `lead.json` (for B1's site generator) and `client.json` (the shared client record B4's and B5's tools read) and prints
> the next command. `python -m money_machines.gig_pack --check` prints which tools are installed. Prices are launch prices inside the ranges competing gigs
> showed on 2026-11-14 (websites $150-800 for 3-6 pages and $400-1,200 in Fiverr's own guide; landing pages $25-250; 30 posts with
> graphics $30-115; logos mostly $15-50 basic; review QR cards from $25; Google profile gigs "up to $50"). Raise them about 30% after 5
> five-star reviews. **Fiverr keeps 20%**, so a $120 order pays $96. What the brand kit makes: `docs/shots/money_machines/brand_kit_concepts.jpg` (3 concepts for one
> client; the full kit adds 4 logo layouts, dark/light versions, favicon, profile picture, banner, business cards, palette and a guide).
>
> ### The platforms' rules (searched 2026-11-14; check the official page before relying on a number)
>
> | | Fiverr | Upwork | Contra | Freelancer.com |
> |---|---|---|---|---|
> | **Identity** | Government ID + a live selfie, done on a phone, when Fiverr asks; 14 days to finish or the account is restricted; 5 tries. One account per person (a Team seat is the only exception). | Passport, driver's licence or national ID; sometimes a short video call with an agent; 7 days to finish; profile photo must clearly be you and the country must match. | Identity check (Persona) before the wallet / payouts. | Can refuse any account; the KYC steps were not in the search results: check the site. |
> | **Bots and automation** | Bans automated mass messages, scraping (Terms 8.8, even by hand), ranking manipulation, and services that automate other platforms against their rules. | Bans any script, program or browser extension that acts faster than a human; only an approved API key is allowed, and even then no proposal spam or scraping. Its own **MCP server** (2026-08-10) lets an AI tool find jobs and draft proposals with **your confirmation on every action**. | Nothing specific found: treat it like Upwork. | Bans bots that cheat or get around its systems. |
> | **AI use** | Hiding AI use is a breach of trust; generic, unedited AI output fails its quality standard; follow a client's no-AI request. | User Agreement 3.2: no generative AI where the client restricts it; Upwork recommends telling clients up front. | Nothing found. | Nothing found. |
> | **Fees** | 20% of every order. The buyer pays a 5.5% service fee (+ $3.50 on orders under $200). | Variable service fee, 0-15% per contract (since 2025-05-01; often about 10%). Connects $0.15 each, 6-16 per proposal; 10 free a month; Freelancer Plus $19.99/mo = 100. | 0% commission on client work; the free plan has fees on some client payments; Pro $29/mo; Stripe fees apply. | 10% or $5 (fixed price), 10% hourly; about 6 free bids a month. |
> | **When you get paid** | 14 days after the order completes (7 days for Top Rated, Seller Plus and Pro); early payout 1% for those eligible. | Fixed price: the client has 14 days to approve, then a 5-day security hold. Hourly: billed weekly, released the following week. | Through Stripe (bank, debit card or USDC). | When the client releases a milestone. |
>
> **What stays human (always):** the account (one, in his real name, verified by him); every message to a client (AI may draft, he sends);
> accepting orders and prices; the final check of every deliverable on his phone; honesty about AI; payments only on the platform.
>
> **What we never build** (it breaks the platforms' rules): auto-bidding or auto-proposal bots, scrapers of jobs or profiles, mass-message
> bots, fake / bought / swapped reviews or review gating, a second account or a hidden location, anything that promises rankings or results.
>
> **Daily routine** (about 20 minutes before work + 35 after): answer both inboxes; on Upwork pick at most 2 jobs by hand from 2 saved
> searches and send at most 2 personal proposals; deliver what is due within 48 h with the tool + checklist; log each order. Sunday: change
> one thing on the weakest gig. Start on Fiverr (free); add Upwork Plus only after 3 Fiverr reviews (10 free Connects a month cover 1-3 proposals).
>
> ---

Back to [[ZEUS Business]]
