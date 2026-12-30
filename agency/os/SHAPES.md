# EDITH: the shared shapes (Agent A + Agent B)

Everything is a record in `core/store.py`. Fields below are what is inside `data`; `id, key, scope, client, source, by, made, at, rev` come from the store.
`scope` real / sample / test. `client` is `""` for the agency's own pipeline (leads, evidence, outreach) and the company's `slug` for anything a client may see (call, site, page, task, project, recap draft).
Dates a person reads: ISO with offset. **Bold** = who writes it.

| kind | key | data | who |
|---|---|---|---|
| company | web domain, else phone (10 digits), else `name\|town` | name, slug, trade, town, state, address, site, phone, stage: prospect\|client | **A** (B may add) |
| contact | email, else phone + name | name, role, email, phone, company (id), stop: "" or why he must not be written to | **A, B** |
| lead | same key as its company | name, company, contact, type: request\|prospect\|inquiry, stage (below), trade, town, need, why, score, route {how, value, url}, offer {title, scope, accept, hours, price, monthly, price_note}, sources [url], checked, next, due, reason (when rejected) | **A** |
| evidence | `<lead id>:<code>` | lead, code, fact (one plain sentence), quote, url, checked, how: page\|map\|call\|form\|search | **A**; B for calls |
| draft (mine have `step` and `lead`; other lanes store drafts too) | `<lead id>:first`, `:second`, `:last`, `recap:<call id>`, `reply:<message id>` | lead, step, to, subject, text, evidence [ids], preview (site id or ""), status (below), why [reasons], due, blanks [what the owner still has to decide], stamp | **A**; B writes recap |
| message | the mail's own Message-ID | lead, draft, way: in\|out, from, to, subject, text, reply_to, sort, when | **A** |
| suppression | email address, web domain or phone | what, why, since. Never dropped, never undone by an import | **A** |
| inquiry | form id sent by the page (one per filled form) | name, email, phone, message, page, site, lead, task | **B**, then `leads.from_inquiry(id)` makes or joins the lead |
| call | `<company slug>:<start time>` | company, contact, lead, start, tz, minutes, way: in\|out\|missed, outcome, note (never changed), said [quotes], facts, promises [{who, what, due}], next, due | **B** |
| task | `<record id>:<what>` | the shared task: title, status, due, next, why, room "Agency" | both |
| site, page, asset, project, invoice | B's own | see B | **B** |
| profile | `agency` | name, your_name, email, phone, postal_address, trades, town, lat, lon, miles, excluded, sources, batch, looks. What he set wins | **A** |
| campaign | `outreach` | who, expires, per_day, follow_ups, paused. Any change ends every earlier yes | **A** |
| run | `agency_day:<YYYY-MM-DD>` (`:2` when asked again) | day, status: running\|done\|failed\|paused, steps {name: result}, counts, missed, cost | **A** |

Lead stages: `new` -> `ready` (checked, offer + draft written) -> `contacted` -> `talking` -> `proposal` -> `won` / `lost`; `rejected` (with `reason`), `stopped` (opt-out).
Draft statuses: `blocked` (why says what is missing) - `ready` (waits for the owner) - `approved` (his yes to exactly this text, `stamp`) - `sending` - `delivered` - `unsure` (held, never sent again by itself) - `stale` (the facts changed) - `stopped`.
Nothing in this app sends: `sending`, `delivered`, `unsure` exist only for scope test / sample with the local test mailbox.

Links (`store.link(a, b, rel)`): lead-company `for`, evidence-lead `proves`, draft-lead `for`, draft-evidence `uses`, site-lead `preview`, call-lead `about`, page-call `because`, task-anything `next`.

## What each can call
A gives (all `scope=` aware): `leads.save(biz, facts, scope)` -> lead - `leads.from_inquiry(id)` -> lead - `leads.detail(lead_id)` -> {lead, company, contact, evidence, drafts, messages} - `leads.board(scope)` -> ranked list -
`leads.suppressed(email=, site=, phone=)` -> why or "" - `mail.write(lead_id, step)` -> draft - `mail.queue(scope)` -> what waits for him - `run.briefing(scope)` - `leads.sample()` loads `sample.json`.
B gives: site id for `draft.preview` = `store.link(site_id, lead_id, "preview")`; A picks it up on the next `mail.write`.

`sample.json`: Cedar & Co. / Maya Chen, all scope "sample". `ref` stands for the id; a value `"@ref"` is replaced by the real id when loaded.
