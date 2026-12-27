# Agency wave, Sat Dec 26 night: the marketing agency, much better

**The owner, 11:30 PM ET, word for word:** "I want you to build the marketing agency more. So we're going to start brainstorming names and get tons more drafts. I want the bot or the Olympus to constantly have leads and building websites, more improvements, because there's like 4 on there. I saw a car detailing one and like a storm one. You can do way better than those. So I want a pretty good team on the marketing tonight. Make the intro better, improve everything overall."

He is a trader, not a coder, starting a small website agency around Frederick, Maryland (roofers, HVAC, landscapers, detailers, dentists, med spas, restaurants ...). 0 clients so far. He shows a sample on his phone or his MacBook in a shop, or sends a link. The sample has five seconds to make an owner say "I want that".

## What is wrong with today's samples (tools/web_public/agency/demos/: look at detailer, roofer, restaurant at 390 and at 1440 wide)
The ideas are clever (rub the paint clean, drag the storm away). But on a computer the picture is a small box in the middle with empty space around it, the same template shows through in every one (logo left, pill right, headline, two buttons), the 3D looks like a phone game, and after the first screen little happens. Only 4 of 17 are shown on the Agency page.

## The bar now
- **The first screen is a film still that you can touch.** Full width and full height on a phone AND on a computer: no box, no empty half. One big idea per trade that only this trade could have, and it moves with weight. Real light: rendered pictures or frame sequences (Blender: `pip install bpy`, Cycles on the CPU; keep renders small and few), WebGL, or free photos whose license allows this use (write source and license into credits.json). Never a flat clip-art look.
- **It is a whole site**, not a hero: the work (before and after), prices or how prices work, the area served, proof slots ("Your reviews go here", never invented ones), questions, one strong way to call or book that is always within thumb reach. Real sentences a shop owner would say. Scrolling tells one story from top to bottom.
- **Every site looks like a different studio made it**: its own type, color, layout, motion. If two samples could swap logos, one is wrong.
- **Fast:** first view under 1.5 MB, largest picture on screen in under 2.5 s on a normal phone, no layout jumps, works with reduced motion and without WebGL. No outside requests at all: fonts and scripts lie beside the page.
- Judge every screen at true pixels at 390x844, 402x874, 820x1180, 1440x900 and 1920x1080 before you call it good. Be hard: compare with the best studio sites you know, not with the old samples.

## Rules for everyone
- Sample businesses are invented, and a thin line at the top says "Sample site". Phone numbers 555-01xx. No invented reviews, ratings, awards or licenses. Medical and legal wording stays general.
- Nobody is ever contacted by us: no email, no text, no call, no form that sends, no sign-up, no money. The owner presses send himself. Do-not-contact lists always win.
- Real businesses: only what is public already in our lead files; their drafts carry "Draft made for <name>, not their official site", stay out of search (noindex) and out of any gallery. No personal data, no owner's name, no email address, no account, nothing about trading.
- Look of our OWN pages (Agency area, not the samples): docs in CLAUDE.md: no gold, no Greek theme, no purple backgrounds, light and dark button. Samples may use any color that fits the trade.
- Prices only from agency/pricebook.json.
- Do not edit: sw.js, tools/build_web_dashboard.py, jarvis/apps.js, the olympus.js APPS table, renaissance/rooms.js, tools/web_public/agency/demos/index.html and summary.json (lane `showcase` owns those two). What the lead must wire goes into your report file.
- Work alone (no helpers, no workflow), lean: read only what you need. Commit as Claude <noreply@anthropic.com>, push ONLY to your branch `night-1226-ag-<lane>`, never to pc, no pull request. First push within 40 minutes, then improve; stop after about 2 hours or when it is truly good.
- Run what you touched: tests/test_no_gold.py, tests/test_no_greek_theme.py (our own pages), your own check of links, errors and sideways scroll.
- Your report: research/design/agency-1226/<lane>.json {done, summary, files, sizes, checked, weak, wire, owner}. At the first good version and at the end ONE short message each to session session_0157vZy9yroQd2RyVxNCbDwo (send_message): what is ready, what is weak, the paths of two pictures (jpg, 1206x2622 phone and 2880x1800 computer, in research/design/agency-1226/shots/<lane>/).

## The lanes
| Lane | Job |
|---|---|
| `roof` | Two flagships: a storm-damage roofer (replaces the old storm sample) and a deck and outdoor-living builder |
| `auto` | Two flagships: a detailing and ceramic-coating studio (replaces the old car sample) and an auto repair shop |
| `home` | Two flagships: heating and cooling (winter night, summer heat: the whole house seen from inside) and an electrician or plumber, whichever gives the stronger picture |
| `body` | Two flagships: a med spa or dentist, and a barber shop |
| `engine` | Leads and drafts that never stop: see below |
| `brand` | Names, checked and drawn: see below |
| `film` | The Agency's own opening film, and a 20-second film that sells the agency: see below |
| `showcase` | The Agency page and the sample gallery: every sample shown, the best first, plus the whole Agency area gone through screen by screen |

**engine.** Today `tools/agency_bot.py` (docs/AGENCY_BOT.md, nightly 22:13 ET) finds and scores leads and writes drafts, capped at 30 waiting; the site factory (tools/web_public/agency/factory, agency/makers, agency/build_site.py) makes thin 8 KB pages. Make it a real machine: every night it (1) finds new leads in more towns within about 60 miles, keeps the freshest and best on top and says why each is worth a call, (2) picks the 5 best that have no site or a broken one, (3) builds each a real draft website good enough to send, in one of at least six new looks with the business's real name, trade, town, hours and services, (4) checks it by itself (phone and computer picture, speed, links, words) and throws away what fails, (5) puts it on the Agency page as "5 new websites ready", with the reason and the words to say. Nothing piles up without end: old undecided ones step back. Show it running once for real tonight. Same limits as docs/AGENCY_BOT.md: free sources only, polite, nothing sent, do-not-contact always wins, sizes capped (the public site must not grow by more than 10 MB a week; delete drafts older than 30 days that he skipped).

**brand.** The agency has no name; every paper says "Not ready to send" because of it. Work out 30 names that a roofer in Frederick remembers after one phone call: short, easy to say and spell, no Greek, no "LIT", no "digital solutions" words, no name of an existing web or marketing agency in Maryland or a well-known brand. Check each for a free .com (RDAP: https://rdap.verisign.com/com/v1/domain/<name>.com, 404 = no record), for businesses already using it (web search) and how it sounds on the phone. The lead's first ideas are in names.txt. Then the best 8: a real logo (drawn as SVG, works in one color at 24 px and on a truck), type, colors, business card, email footer, how the front page of agency/launch/ looks under that name. One page to pick from: research/design/agency-1226/brand/index.html (phone first, self-contained). Registering anything is the owner's step; say what it costs.

**film.** See research/design/home-1225/h-agency/street.mp4 (made, never shown) and renaissance/intros (what plays now when Agency opens). His taste: cinematic 3D, black, very fine crisp detail, smooth, no pulse on a beat, no shake, no words on the picture, no gold, quick (6 to 8 seconds), last picture melts into the Agency page's own first picture. Make (a) the new Agency opening film as a quick moving draft first (402x874, 12-24 pictures a second), then full size after the lead's word; (b) a 20-second film that shows what the agency does (a dark street of shops; one after another gets a site and its light goes on; the phone rings), for his MacBook and phone, with quiet sound made by yourself.

**showcase.** renaissance/agency.html and tools/web_public/agency/: the owner sees "like 4" samples. Every good sample gets a large living picture, the best first, by trade, two taps to hold it up to a shop owner full screen; the weak old ones leave the gallery (files stay). Then go through every screen of the Agency area as he would (HQ, Leads, Offers, Clients, Calls, Email, Social, Ads, Search, Reviews) on phone and computer: fix what is cramped, unclear, doubled or dead; make the next step to the first paying client obvious on the first screen. The new samples of the other lanes arrive on their branches: leave slots named by folder (demos/<name>/) that fill by themselves from demos/summary.json.
