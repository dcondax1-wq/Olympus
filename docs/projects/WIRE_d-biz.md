# WIRE d-biz: business, planner, money and the simulator (hubs 27-56, 68)

**Pages:** none new. 31 hub modules open in `renaissance/hub.html?id=<registry id>` (d-core's shell, `night-1225-d-core`).

| Category | Hubs |
|---|---|
| 4 Agency | business-hq, clients, revenue, profitability, pipeline, lead-intelligence, campaigns, creative, content, retention, operations, competitors, business-opportunities, forecasting |
| 5 Planner and you | planner-intelligence, time, productivity, focus, goals, habits, workload, decisions, development, daily-review |
| 6 Money | money-hq, cash-flow, expenses, income, capital, financial-goals |
| 8 Across everything | future-simulator |

**Precache (sw.js, lead):** `renaissance/intel/hubs/<each id above>.js`, `renaissance/intel/hubs/_biz/{ui,data,schema,metrics}.js`, `renaissance/intel/hubs/_biz/biz.css`.
They import `plancore.js`, `fincore.js`, `agency/{agencycore,callcore}.js`, `agency/offers/offerscore.js`, `argo/argocore.js` (already on the site, unchanged).

**Optional line for ask / mind / the home:** `(await import('./hubs/_biz/metrics.js?v=1')).register(core)` adds 9 private figures (revenue.mrr, revenue.owed, clients.look, campaigns.spend, time.week, workload.over, decisions.due, money-hq.net, expenses.month). An empty phone gives `value: null` and `need`, never 0.

**Phone store:** one new key, `intel.biz.v1` (time log, decisions, habits, invoices, costs, client notes, deals, campaigns, creatives, posts, competitors, ideas, skills, reviews, balances). A store that cannot be read is copied to `intel.biz.v1.bad` first. Export and import sit at the foot of each hub that has entries; import merges, the newer one wins, nothing is removed. Every other store is read only.
**Backup:** add `intel.biz.v1` to the phone's cloud backup list if there is one, else only the export button protects it.

**Tests:** `python tests/test_d_biz.py` (helpers `d_biz_fixture.mjs`, `d_biz_data.mjs`, `d_biz_browser.cjs`): made-up data, every hub empty and filled, the forms, export and import, no outside request.

**Open issues**
- Ads, social and competitor numbers are typed by hand: no free private connection exists from a public page.
- `money/truth.json` is not in the repo or on the site today, so payouts read "no payout on file" until the publisher writes it.
- Money sits per month, so "in and out" cannot be split by day.
- Clients who pay monthly are counted as paid each month since they started (the Offers page keeps only the last payment day); Profitability says so.

**Two steps for the lead**
1. Run `python tools/intel_build.py` after merging: the Data page only shows a hub's live preview once `sources.json` lists its module (checked: previews then draw, empty and filled).
2. Fix three rows of the Data page in `registry.json` (d-core's file, not edited here), after calling `register(core)`:
   - Revenue shows "$5,000, agency goal a month", a goal that reads like income. Use `["revenue.mrr", "revenue.owed"]`.
   - Profitability shows all "Money in, this month" (job included), which is not client profit. Use `[]`.
   - Agency headquarters says "0 paying clients" from the public file even when the phone's Offers page has some. Put `revenue.mrr` first.
