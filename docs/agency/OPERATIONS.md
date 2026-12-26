# The agency, run like a machine

Written by `python -m agency.deliver --docs` from `tools/web_public/agency/ops/services.json`: change it there, never here. Times are estimates until real jobs replace them. Prices: `agency/pricebook.json`.

**A new client in 3 steps**

1. `python -m agency.deliver --new client.json`, fill it in (or save the file the intake form makes).
2. `python -m agency.deliver client.json`
3. Open the run sheet it names, tick from the top. The zip in that folder is the client's part.

| # | Service | In the package | First time | Each month |
|---|---|---|---|---|
| 1 | Proposal and agreement | Starter, Call engine, 3D Signature | 25 min | - |
| 2 | Website | Starter, Call engine, 3D Signature | 2 h | - |
| 3 | Care plan | Starter, Call engine, 3D Signature | 15 min | 20 min |
| 4 | Local search | extra (no price in the price book yet) | 1 h 30 min | 45 min |
| 5 | Google Business Profile | Starter, Call engine, 3D Signature | 1 h | 30 min |
| 6 | Reviews | Call engine | 40 min | 40 min |
| 7 | Missed calls | extra (no price in the price book yet) | 45 min | 15 min |
| 8 | Social posts | extra (no price in the price book yet) | 1 h | 1 h 30 min |
| 9 | Ads | extra (no price in the price book yet) | 1 h | 1 h 40 min |
| 10 | Email and text | extra (no price in the price book yet) | 1 h 15 min | 45 min |
| 11 | Brand kit | extra (no price in the price book yet) | 45 min | - |
| 12 | Progress and monthly report | Starter, Call engine, 3D Signature | 5 min | 25 min |

**Starter:** about 3 h 45 min to launch, 1 h 15 min a month.

**Call engine:** about 4 h 25 min to launch, 1 h 55 min a month.

**3D Signature:** about 3 h 45 min to launch, 1 h 15 min a month.

## 1. Proposal and agreement

What we make, what it costs, and the one page you both keep.

**Steps**

1. Read the intake once, out loud. Call back about anything unclear. (5 min)
2. Make the files from the intake. Open the proposal and check the package and the price. (3 min, the tool)
3. Walk the owner through it by phone, then send it from your own mail. (12 min)
4. They reply "I agree" and make the first payment. Save both. (5 min)

**Checklist**

- [ ] Business name and address spelled the way they spell it
- [ ] The package is the one they said yes to
- [ ] Their yes is in writing
- [ ] The first payment has cleared, not just been promised

**Gate: the client does not see it before**

- Every price is in the price book
- No promise of rankings, calls or sales
- Your agency name, address and email are real

**Tools:** agency/deliver.py, agency/pricebook.json, docs/agency/AGREEMENT.md

## 2. Website

A fast site that puts your phone number one tap away.

**Steps**

1. Make the first version from the intake file. (3 min, the tool)
2. Put in their logo and 5 to 10 real photos. (30 min)
3. Read every word on a phone. Tap every button. (15 min)
4. Send the link. Make their changes, two rounds at most. (45 min)
5. Put it on their domain and send yourself a test message. (27 min)

**Checklist**

- [ ] Tap to call dials the right number
- [ ] The form reaches their inbox
- [ ] Hours match their Google profile
- [ ] Photos are theirs or they have the right to use them
- [ ] The owner said yes to the final version in writing

**Gate: the client does not see it before**

- Site check is 90 or more in all four scores
- Opens in under 2 seconds on a phone
- No sample review, no made-up claim
- The padlock shows on their own domain

**Tools:** agency/build_site.py, agency/sitecheck.py, Netlify or Cloudflare Pages (free)

## 3. Care plan

Hosting, small edits and a monthly check, so the site stays right.

**Steps**

1. Write down the host, the domain renewal date and who owns the login. (10 min)
2. Put the monthly check in your calendar, first week of the month. (5 min)
3. Each month: open the site on a phone, compare the hours, do their edits. (15 min, each month)
4. Send one line: what changed this month. (5 min, each month)

**Checklist**

- [ ] The domain is in the client's name
- [ ] A copy of the site is saved
- [ ] The renewal date is in your calendar, 30 days early

**Gate: the client does not see it before**

- Edits stay inside the minutes in the plan, bigger work is quoted first
- The client can leave with their files at any time

**Tools:** Your calendar, PageSpeed Insights (free), The host's own dashboard

## 4. Local search

The words people type, and the page that answers each one.

**Steps**

1. Open the word map. Strike out services they do not want more of. (10 min)
2. Search the first five phrases on a phone. Write down who shows up. (15 min)
3. Put the titles and descriptions on the pages. (20 min)
4. Fix the name, address and phone wherever they differ. (45 min)
5. Each month: write one page from the plan with the owner's own facts. (45 min, each month)

**Checklist**

- [ ] Search Console is connected and the sitemap is sent
- [ ] Name, address and phone are the same everywhere
- [ ] Each page answers one question only

**Gate: the client does not see it before**

- No town page without something true about that town
- No ranking promised, ever
- Titles under 60 characters, descriptions under 160

**Tools:** Google Search Console (free), Google's Rich Results Test (free), Bing Places (free)

## 5. Google Business Profile

Every field of your Google listing, written and ready to paste.

**Steps**

1. The owner adds you as a manager. Never take their password. (5 min, the client)
2. Paste the fields one by one from the sheet. (25 min)
3. Add 10 real photos: the van, the team, the work, the door. (20 min)
4. Check the listing the next day: Google may hold some changes. (10 min)
5. Each month: two updates, new photos, holiday hours. (30 min, each month)

**Checklist**

- [ ] The owner stays the primary owner
- [ ] The business name is the real name, no extra words
- [ ] Home address hidden if customers do not visit

**Gate: the client does not see it before**

- Description under 750 characters, no phone and no link in it
- Hours match the website
- The first category is the main trade

**Tools:** business.google.com (free)

## 6. Reviews

A card, a link and a kind way to ask every customer.

**Steps**

1. Copy the review link from their Google profile into the intake. Make the files again. (5 min)
2. Scan the code on two phones. Then print the cards. (15 min)
3. Show the team when to ask: right after "thank you". (20 min)
4. Each week: draft an answer to every new review. The owner approves. (10 min, each week)

**Checklist**

- [ ] Every customer is asked, not only the happy ones
- [ ] No gift, discount or prize for a review
- [ ] Each reply was read by the owner first

**Gate: the client does not see it before**

- The code opens the real review page
- No review is written, bought or filtered
- Replies never share a customer's private details

**Tools:** agency/upsells/qr.py, Any printer

## 7. Missed calls

What to say, and what to text back, when you cannot pick up.

**Steps**

1. Ask how calls are answered today, and who has the phone after hours. (10 min)
2. Record the voicemail greeting from the script. (10 min, the client)
3. Save the text replies on the owner's phone as shortcuts. (15 min, the client)
4. Call at lunch and after hours. Write down what happens. (10 min)
5. Each month: count missed calls and how fast they were called back. (15 min, each month)

**Checklist**

- [ ] The voicemail says when they call back
- [ ] The reply asks one question only
- [ ] Emergencies hear what to do first

**Gate: the client does not see it before**

- Automatic texts stay off until the phone company has registered the number
- A person who says STOP is never texted again

**Tools:** The owner's own phone, The call log sheet

## 8. Social posts

A month of posts with pictures and words, ready to publish.

**Steps**

1. Make the files from the intake. A month of posts is planned for the trade and the season. (2 min, the tool)
2. Ask the owner the yes or no questions. Remove what is not true. (10 min)
3. Swap at least four pictures for real job photos. (30 min)
4. Load them into Meta Business Suite as scheduled posts. (18 min)
5. Each week: answer comments, save the best question for next month. (10 min, each week)
6. Each month: plan, check and load the next month. (50 min, each month)

**Checklist**

- [ ] Every question on the list was answered by the owner
- [ ] Customers in photos said yes
- [ ] The next month is planned by the 25th

**Gate: the client does not see it before**

- No offer the owner did not approve
- Every post reads well with the sound off
- Every picture has a description

**Tools:** agency/content/make_posts.py, Meta Business Suite (free)

## 9. Ads

Search ads by service, and the numbers to know before spending.

**Steps**

1. Fill in the break-even sheet with the owner. No numbers, no ads. (15 min)
2. Import the campaign file. Everything starts paused. (15 min)
3. Set the towns, the hours and the daily budget they agreed to. (15 min)
4. Call the number from a test click before switching on. (10 min)
5. The owner adds their own card and switches it on. (5 min, the client)
6. Each week: read the search terms, block the bad ones, send the report. (25 min, each week)

**Checklist**

- [ ] The ad account belongs to the client
- [ ] The client pays the ad platform directly
- [ ] Calls and forms are counted before day one
- [ ] The daily budget is written down and agreed

**Gate: the client does not see it before**

- Break-even is known
- Headlines 30 characters or less, descriptions 90 or less
- No claim the client cannot prove

**Tools:** Google Ads Editor (free), The break-even sheet

## 10. Email and text

Six short message series, from the first hello to the yearly check.

**Steps**

1. Ask which list they own, and how people got on it. (10 min)
2. Read all six series with the owner. Change the words to theirs. (30 min)
3. Load them into the client's own mail tool as drafts. (25 min)
4. Send a test to yourself. Tap unsubscribe. (10 min)
5. Each month: one seasonal message, then read the replies. (45 min, each month)

**Checklist**

- [ ] Everyone on the list gave permission
- [ ] Texts go only to people who agreed to texts
- [ ] The postal address is in every email

**Gate: the client does not see it before**

- Unsubscribe works
- The subject line is true
- Texts only between 8 AM and 9 PM their time
- The owner presses send

**Tools:** The client's own mail tool, The .eml drafts

## 11. Brand kit

Colors, a mark, a business card and an email signature that match.

**Steps**

1. Ask for the logo file. If there is none, use the letter mark. (5 min)
2. Check the colors against their van, sign or shirt. (10 min)
3. Print one card on plain paper. Read it at arm's length. (10 min)
4. Put the signature on their mail and the mark on every profile. (20 min)

**Checklist**

- [ ] The logo is theirs to use
- [ ] The phone number on the card was dialed once
- [ ] The code saves the right contact

**Gate: the client does not see it before**

- Text on the brand color is easy to read (4.5 to 1)
- The mark still reads at 32 pixels

**Tools:** Any printer, A print shop, paid by the client

## 12. Progress and monthly report

Where the work stands, and what happened each month.

**Steps**

1. Tick what is done and send the progress page with each update. (5 min)
2. On the 1st: ask for calls and jobs, copy the numbers from Google. (10 min, each month)
3. Type them into the report. Leave a box empty when you do not know. (5 min, each month)
4. Write what you did and the one next step. Save as PDF and send. (10 min, each month)

**Checklist**

- [ ] Every number has a source
- [ ] A bad month is said plainly
- [ ] One next step, not five

**Gate: the client does not see it before**

- No number is guessed
- It fits on one page

**Tools:** Google Business Profile performance, Search Console (free)
