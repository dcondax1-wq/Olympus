Part 5) Marketing. # Part 1 — EDITH overnight build for two Claude agents

Claude, read this entire prompt. Use Part 1 for the work order and Part 2 for the product specification. Start the two agents in parallel and deliver one integrated build. Implement working software in the editable Olympus project. The time budget is 8–10 elapsed hours with two active builders, or roughly 16–20 agent-hours including integration and testing. Start both workstreams immediately. Continue through the backlog whenever a task finishes early.

The owner should be able to return in the morning, open EDITH and see researched prospects, personalized emails, a private website preview, a working call log and the next scheduled run. The most important test is whether the system can repeat that work without the owner rebuilding the queue by hand.

## Team setup

Use exactly two working agents. The main Claude session is Agent A and also owns integration. Launch one concurrent Claude Code worker as Agent B with its own working tree or separate non-overlapping project paths. Use the supported parallel mechanism available in the current session. If the environment supports only separate sessions, use the two assignments below as their starting instructions. Record which workers actually started and their task ownership.

Inspect the source, local instructions, branch and uncommitted changes. Preserve current work. Establish a common starting revision that includes the relevant in-progress code. If an isolated checkout lacks recent changes, reconcile the starting point before building against it. Use a safe local development copy if needed. Keep shared changes reviewable. Agent A owns the root dependencies, storage migrations, runtime configuration and integration. Agent B owns the agency workspace, client previews, website generation and browser checks. Agree on file ownership before editing. Avoid broad formatting changes and unrelated changes to the installed application.

Maintain a small shared task list with owner, status, dependencies, evidence and next step. Use the existing tracker where available. Exchange interface decisions and test fixtures early. When blocked, move to an independent item and log the blocker. Keep the main session active while the other agent works. Review and integrate in small increments.

## Agent A — lead research, email and automatic operation

Own the path from discovery through the next scheduled action. Build the real data path, run the first prospect search, prepare outreach and make subsequent runs reliable.

- Inspect authorized agency records and configured providers. Implement an editable agency profile and source settings. Reuse existing tools, actual price information and approved services. If preferences are absent, use the provisional local-service research hypothesis in the brief.
- Build lead discovery, evidence capture, deduplication, qualification and a rejection log. Distinguish verified buyer requests from prospects with an observable need. Store the source, timestamp, reason for fit and verified business contact route.
- Research up to five qualified opportunities using permitted sources. Prepare a different offer and email for each based on specific evidence. Give Agent B the strongest fit early enough to build a private preview. If research access is blocked, supply a clearly marked fictional example and continue building.
- Implement the inbox and outbox interfaces, local drafts, threaded replies, follow-up timing, eligibility checks, suppression, review queue and delivery reconciliation. Connect authorized providers where available. Keep real sends disabled unless an existing explicit authorization covers the exact action. Use a local test mailbox for delivery tests.
- Build durable scheduled jobs, retry limits, missed-run recovery, duplicate protection, job history, pause and cancellation. Use a configurable test clock to exercise multiple days quickly. Verify the actual execution environment for closed-window and restart behavior. Report whether the next run is genuinely scheduled.
- Add the morning briefing, usage and cost tracking, and one-click review of the decisions that need the owner. Check the live GPT connector when authorized and keep the local workflow usable without it.

## Agent B — website studio, calls and client delivery

Own the experience from the EDITH button to a finished website preview and a tested customer inquiry. Build the actual screens and interactions using the existing project conventions.

- Wire EDITH into the current Agency room. Build a usable list of priorities, a lead detail view with evidence, email previews, a review queue and a searchable call log. Keep the current Olympus navigation intact.
- Build quick call entry, contact matching, outcomes, commitments, next steps, editable summaries and follow-up tasks. Use the Cedar & Co. call as a test. Make a website section traceable to its original note.
- Implement an editable website brief, reusable page sections, brand settings, image handling, mobile and desktop previews, version history and rollback. Build a responsive Cedar & Co. page with a working visit request form. Match the visual references using real components and editable copy.
- Build the strongest prospect's private preview from Agent A's evidence. Use approved or original visual assets. Show one specific improvement. Link it to the lead and draft email. Keep the example small enough to reuse. If real research arrives late, use a second fictional business to validate the workflow.
- Build the agency's own homepage with an inquiry form and a clearly labeled sample project. Connect form submissions to the shared lead store. Make the workflow testable from the visitor's first click to the follow-up task.
- Produce a project scope, preview approval, revision requests, delivery checklist and invoice draft. Verify desktop and mobile layouts, keyboard access, link behavior, validation and isolation between clients.

## Agree on the shared data before building

Reuse existing schemas wherever possible. Agree on the fields and operations for company, contact, lead, evidence, call, task, draft, campaign permission, website version, project, inquiry and scheduled run. Each record needs a stable ID, client or project scope, timestamp and source. Distinguish sample, test and real data. Define which fields can be updated and how revisions are linked.

Agent A provides the storage and service interface. Agent B builds against that interface using a small shared fixture until the real service is ready. Both agents use the same Cedar & Co. data. Set the expected outcome in advance. One logged call creates one task and one proposed change. One submitted form creates one inquiry. One approved draft remains linked to its evidence and preview. Repeated imports preserve edits.

## Overnight schedule

Use the times as planning targets. Move ahead whenever the work is ready. At each checkpoint run the completed flow and record the actual result. If the environment has a shorter session limit, leave a precise resume point with the next command and open tasks.

| Elapsed time | Agent A | Agent B | Integration checkpoint |
|---|---|---|---|
| 0–30 min | Audit data, providers and runtime. Define shared operations. | Audit Agency UI and routes. Set up preview and browser checks. | Two builders active, shared fixture and file ownership agreed. |
| 30 min–2 hr | Build lead storage, evidence, source adapters, dedupe and first research pass. | Build agency workspace, calls, contact matching and client timeline. | Open a saved lead and log a call. Reload and verify both. |
| 2–4 hr | Rank leads, write emails, implement review and suppression. Give B the best prospect. | Build Cedar & Co. site, editable sections, visit form, mobile preview and version tracking. | One complete lead-to-draft path and one call-to-site path. |
| 4–6 hr | Build the scheduler, thread handling, follow-up checks and recovery. | Build the prospect preview, agency site, inquiry intake and client revision workflow. | A website inquiry enters the pipeline once and receives a linked draft. |
| 6–7 hr | Run real research where available. Check every source and reconcile the queue. | Connect visual evidence to outreach. Run browser checks across two clients. | One real or clearly labeled simulated run with an email and visual. |
| 7–8 hr | Exercise timeouts, duplicate jobs, restarts, missed runs and opt-outs. | Test mobile, accessibility, forms, rollback and client isolation. | Reconcile the integrated build. Save a runnable checkpoint and preliminary report. |
| 8–10 hr | Improve the weakest operational area and run the next prioritized tasks. | Improve the weakest delivery area and complete the next prioritized tasks. | Run final tests, capture evidence and hand over a working build. |

Keep enough time for integration. A working checkpoint at hour eight is the minimum target. Use additional time for the highest-value unfinished work and a second full test cycle. If fewer hours are available, preserve the best verified build and exact resume instructions.

## Additional work if the first path finishes early

Pull from this queue in priority order. Complete each feature with a working example and a check. Continue independent work while waiting on a provider. Advance to the next item once the useful work is complete.

### Agent A backlog

1. Add a second discovery adapter for a permitted source, including pagination, stale results and duplicate business names. Compare the quality of the two sources.
2. Import existing lead records with a dry-run preview, a field mapping screen and a merge report. Preserve prior notes and suppression rules.
3. Build a lead recheck that detects a changed website, outdated evidence, an expired buyer request or a new reply. Invalidate stale drafts and explain why.
4. Add an editable outreach policy with campaign scope, expiration, contact frequency, budget and a global pause. Test that a scope change invalidates an old approval.
5. Build a reply triage view for interest, objections, referrals, scheduling and opt-outs. Prepare calendar options and a call brief for interested leads.
6. Add a daily comparison of source quality, qualified replies, meetings, proposals and collected revenue. Include a drill-down to source records and clear labels for sparse data.
7. Add a local event replay utility for the last failed run. Verify recovery from a crash after an ambiguous provider response, a simultaneous second worker and a missed trigger during sleep.
8. Build an export of leads, messages, evidence and tasks. Verify that a restore preserves IDs and prevents duplicate outreach.

### Agent B backlog

1. Add a second website style for a different industry. Compare both at phone, tablet and desktop widths. Support saving a selected direction per client.
2. Build a quick audit tool that produces an annotated page review, a prioritized fix and a private preview linked to the proposal.
3. Build a reusable section library with visual thumbnails, asset attribution, alt text, responsive crops and a “where used” view.
4. Add a call briefing screen, a missed-call queue and a recurring-question report. Turn a repeated question into a proposed FAQ and show the source notes.
5. Build a private revision review with comments tied to a specific page version, before-and-after screenshots and scope-change estimates.
6. Produce a campaign kit from a verified offer with a landing page, two email variants, three social drafts and appropriately sized visual assets. Verify consistency when the offer changes.
7. Add a client handoff export with the site, editable content, approved assets, setup notes and a test report. Verify that it can be opened independently.
8. Build a monthly maintenance report covering form checks, broken links, outdated offers and suggested improvements. Link every issue to its page.

### Joint backlog

- Run a simulated buyer journey from first inquiry to conversation, scoped proposal, accepted project, revision, delivery and payment record. Verify financial totals and separation of sample data.
- Test the actual workflow on two distinct industries and a shared business phone number. Check ambiguous matches, dates across time zones, duplicate webhooks and incomplete records.
- Review each other's changes. Trace a prospect email to its source and a page section to the call. Fix inconsistent facts, missing permissions and confusing error states.
- Measure how many manual actions the owner needs for the first and second runs. Remove unnecessary repeated entry. Keep the controls for consequential actions.
- Document the next integration with a small working adapter or test harness. Prepare a resumable task list with file paths, current results and the first failing check.

## Verification and morning handoff

Run the project’s existing checks and the new workflow tests. Demonstrate these cases in the integrated build.

- One prospect appears twice from different sources. One lead and one active draft remain.
- An opt-out arrives while a follow-up is queued. The follow-up stops.
- A delivery response is uncertain. The system records the uncertainty and avoids a second send.
- A call changes a website fact. The preview and draft show what changed, and the prior approved version remains accessible.
- A test visitor submits a form twice. One inquiry appears with a linked task and source.
- A restart restores the active job and draft edits. A missed schedule catches up once. The status screen accurately reports the runtime.
- A second client cannot access the first client's data or preview. Unverified claims and sample revenue remain isolated.

Deliver the source, runnable preview, setup and rollback commands, screenshots, test results and a single morning report. Include the actual elapsed time, work completed by each agent, real prospects with evidence, drafts and previews, current scheduler status, costs when known, remaining defects and the one decision that unlocks the most work. Report results from actual runs separately from fixtures. Include a concise continuation note if the session ends early.

Keep the project local during development. Use the agency brief's authorization boundaries for external actions, publishing and spending. Preserve the owner's settings. If all useful work is complete, finish with verified results.

# Part 2 — Automated marketing agency and website studio

Claude, build the agency inside Olympus. I want to open EDITH, tell it what a client needs, and get a working website, a marketing plan and the next client action ready for review. I want to spend my time making decisions. Handle the research, follow-up preparation, writing, visual design, development, testing, revisions and reporting.

This brief supersedes the earlier agency instructions. Prioritize automated lead discovery, research, outreach preparation and client delivery. Make the workflow run on a schedule and show me only decisions that require my input.

## Start with the existing project

Inspect the current branch, work in progress, build instructions, data model, connected tools and existing agency features. Reuse what works. The installed Olympus Desk maps Agency to `agency.html`, JARVIS to `more.html`, Planner to `planner.html`, Data to `data.html` and Money to `money.html`. Verify current routes in source. Use the existing room navigation, shared agent tools, task store and GPT connector when available.

The top EDITH control should open the live agency workspace in development. Keep the rest of Olympus working. Build in the editable source or a local development copy. If the original project is unavailable, deliver a runnable local agency workspace with clear integration points. Preserve existing client records and drafts. Migrate data safely and document how to roll back.

## First priority — run the agency while I’m away

I want to give EDITH an outcome and come back to finished work. Claude should build the automation and use it to do the first real research run. Use JARVIS for scheduling and the owner briefing. Use the GPT connector for independent review where available. Keep one shared record per lead, client and project.

Start with this assignment. “Find businesses we can genuinely help, research the best ones, prepare personalized emails and build a relevant website preview for the strongest fit. Follow up on existing opportunities and tell me what needs a decision.”

### Start with one setup pass

Read existing agency materials, approved offers, service areas, portfolio examples, lead records, calendars and connected accounts. Reuse existing preferences. Save an editable agency profile with services, target markets, pricing boundaries, examples we can show, excluded industries, contact preferences and available capacity.

Infer sensible research defaults from the agency materials. If the agency has no defined niche, test the hypothesis that local service businesses with a verifiable website issue could benefit from a website or lead-form improvement. Record that as a hypothesis. Keep sourcing configurable by industry, geography, service, budget and buying signals. Ask me for missing decisions together in a short setup summary. Keep working on independent tasks.

### Run the full lead workflow

1. **Find leads automatically.** Start with new inquiries, referrals and existing relationships in authorized records. Look for current buyer requests, funded projects and businesses with a specific observable need. Use permitted public business sources, search tools and approved APIs. Record the original URL, date checked, business name, location, source type, contact route and evidence. Respect source terms. Use public business contact information or authorized records. Never guess an address or generate personal contact data.
2. **Research the business.** Check its actual website and public business information. Identify what it sells, whom it serves, the customer journey, existing calls to action and a concrete issue we can solve. Capture a screenshot or an exact page reference where useful. Verify claims before using them. Distinguish a buyer asking for work from a prospect with a possible need. Avoid submitting forms or creating accounts on prospect sites during research.
3. **Qualify and rank.** Check fit with our services, evidence of demand, urgency, payment terms, delivery effort, contact eligibility and existing relationship. Explain the ranking in plain language. Give priority to verified buyer requests and funded work. Exclude competitions, unpaid tests, prize work and commission-only offers. Save a reason for each rejection. Deduplicate by company, domain, contact and existing conversation. Check suppression records before preparing outreach.
4. **Create the offer.** Pick the smallest useful deliverable supported by the research. Examples include a better booking page, a clearer service area, a quote form or a campaign landing page. Prepare a short scope, estimated effort, price rationale, acceptance criteria and one relevant visual. Use approved pricing when available. Flag estimates when prices are undecided.
5. **Write the email.** Draft a specific subject, a brief opening tied to a verified observation, one practical suggestion and one easy next step. Identify our agency accurately. Use a suitable business contact and approved sender identity. Keep the supporting evidence linked internally. Include a plain-text version and a preview. Follow the applicable outreach rules for the recipient, sender and channel. Skip questionable contacts. Avoid invented familiarity, unsubstantiated results and generic bulk copy.
6. **Build a useful preview.** For the best fit, create a private, editable page concept or a short annotated audit. Use our own assets or approved imagery. Show the proposed improvement on mobile. Link it to the lead, evidence and email. Keep unpaid prospect work bounded to a reusable example. Reserve full client delivery for an accepted scope with verified payment terms.
7. **Check the work.** Have GPT review a sanitized draft against the evidence and offer if the connector is available. Claude verifies corrections and revises the draft. Check the recipient, links, unsupported claims, pricing, identity, duplicate contact and whether a reply has already arrived. Save the final version and the exact reason it is ready or blocked.
8. **Prepare the next action.** Queue eligible emails and proposed follow-ups with dates. Check the inbox and CRM before each scheduled action. Stop pending outreach when someone replies, opts out, bounces, asks to pause or becomes a client. Treat uncertain delivery as a reconciliation task. Never send a second copy simply because a provider timed out.

### Email and follow-up automation

Build an inbox and outbox adapter for the actual provider available. Use approved read access for relevant business threads. Support draft creation, reply threading, scheduled follow-up, delivery status, bounce handling, suppression and a searchable history. Keep drafts local until the provider is configured. Let me preview the exact recipients, subject, message, links, attachments and proposed timing.

Give me a single place to authorize an exact batch of messages. Also support an optional standing authorization for a defined campaign if I explicitly enable it and the provider and applicable rules permit it. Include sender, eligible audience, approved offer and template boundaries, send windows, frequency, maximum contacts, follow-up count, expiration, cost ceiling and a pause control. Recheck the scope before every action. Route exceptions to me once. Default to drafting and internal preparation until authorization exists. This development brief does not grant permission to send.

Classify incoming replies into interested, question, objection, scheduling, referral, wrong contact, decline, unsubscribe or needs review. Link the conversation to the right opportunity. Answer routine questions in a draft using verified facts. Prepare available meeting times from the calendar, create a discovery brief and propose a recap. Honor opt-outs immediately. Escalate commitments, unusual pricing requests and sensitive issues. Keep uncertain classifications out of automated delivery.

### Run the client work too

After a lead becomes a client, turn the accepted scope and verified payment status into a project. Create the milestones, gather missing assets in one request, build the site and campaign materials, test them, prepare a private preview and summarize changes. Convert feedback into linked revision tasks. Verify scope and quality before delivery. Prepare the handoff, invoice draft and maintenance plan. Track client approvals and outstanding payments. Use the same automation for the call log, website studio, marketing and reporting described below.

### Make daily operation reliable

- Implement a persistent queue with scheduled runs, event triggers, checkpoints, retry limits, cancellation and restart recovery. Use stable IDs for each lead, message, task and run. Make the workflow safe to resume after an interruption. Provide a manual “Run now” control.
- Reuse the existing JARVIS scheduler if available. Verify that the chosen runtime actually runs when the UI closes. Show the next run, last successful run and missed runs. Account for Mac sleep and catch up once on wake. If always-on execution requires hosting, provide a deployment option and estimate costs before enabling it.
- Keep the research, drafting, website generation and internal quality checks running independently when email, GPT or another provider is unavailable. Use authorized tools and a configurable budget. Stop billable work at the approved limit. Show actual usage and unknown costs accurately.
- Start with one daily research run and an optional inbox check when connected. Use a small first batch of up to five qualified prospects to verify quality. Do not fill the quota with weak leads. Make frequency and volume editable.
- Track qualified replies, meetings, proposals, paid projects, collected revenue, delivery cost and owner time per client. Review which sources and offers bring useful results. Test changes on small comparable groups and preserve the evidence behind recommendations. Keep campaign permissions and budgets fixed unless I change them.

### My daily briefing

Give me one concise report through JARVIS with links to completed work. Show leads found, verified buyer requests, researched prospects, rejected leads and reasons, emails ready, messages actually sent, replies, previews, upcoming commitments, costs and collected payments. Highlight the few decisions that unblock the most work. Group related items so I can review them together. If everything is running normally, let the workflow continue without an interruption.

### Prove it tonight

Run a real, read-only prospect research pass using permitted available sources. Return up to five qualified leads with evidence, a tailored email for each and a private visual for the strongest fit. If none qualify, explain why and preserve the research. If search is unavailable, run the same workflow with labeled fixtures and identify the missing connection. Keep real and simulated records separate.

Demonstrate a second run after restart. Verify that it preserves drafts and avoids duplicate leads, messages and follow-ups. Simulate a reply, opt-out, provider timeout and a missed schedule. Show that the correct work resumes, suppression takes effect and uncertain sends stay on hold. Report exactly which tools ran, what remains blocked, and which single owner decision would unlock the next step.

## What I want to see when I open EDITH

Start with a short, actionable list. Show the next call, missed calls needing a response, proposals awaiting a reply, client decisions blocking work, sites ready for review, upcoming renewals and overdue payments. Every item should open the underlying record with the next action available. Let me ask “What can you finish today without me?” and have EDITH complete supported internal work and return a concise list of exceptions.

Provide a searchable client timeline, a call log, a sales pipeline, a website studio, project delivery, campaigns and a financial view. Design these as connected views of the same records. A client should have one history across calls, notes, decisions, contracts, website versions, campaigns, tasks and payments.

Use the existing Olympus black-and-silver visual language for the internal workspace. Match the current controls and typography. Give the client sites their own visual identities. The illustrated example below uses a fictional garden studio. Use it to test the workflow and preserve the ability to build for any industry.

### Visual references

Use the following two visual references. Use the split call list and detail view as a functional reference for the agency. The Cedar & Co. mockup illustrates the website change requested in the call. Recreate the page with editable components and separate assets. The images are concept screenshots.

Call log — Use a black-and-silver workspace with a searchable call list on the left. Show the client, outcome and next step in each row. The selected call opens on the right with the original note, linked website preview and a follow-up task button.

Cedar & Co. — Use a warm ivory background, dark green buttons, editorial serif headlines and a garden photograph. Place “A garden that feels like home.” and “Request a visit” beside the photograph. Show Portland, Beaverton and Lake Oswego near the headline and in a dedicated service area section.

## Client delivery test — one call to one working website

Use this fictional test case. Maya Chen at Cedar & Co. says “People keep calling to ask where we work.” She confirms Portland, Beaverton and Lake Oswego, requests a mobile preview tomorrow at 10 AM local time and wants customers to request a visit. The project has an approved scope covering a homepage and quote form. Treat these details as fixtures.

1. Log the call. Extract the request, confirmed facts, open questions and follow-up. Show the source of each item. Let me correct the extraction and save once.
2. Create a client brief and a task in Today. Draft a concise recap for Maya. Link the task and draft to the call.
3. Generate a real responsive homepage using the confirmed service areas. Show the areas near the top and make them accessible from navigation. Build a functioning visit request form with a local test destination.
4. Show the before and after on desktop and mobile. Let me click “Why did this change?” on the service area section and open the exact call note.
5. Change one city in the approved facts. Show every affected section, proposal and campaign draft. Update selected drafts together and keep approved versions intact.
6. Test the form, save the test lead, verify it appears once in the client timeline, and show how it would be assigned. Prepare a preview and a follow-up draft. On reload, restore the client, call, tasks, page version and test result.

Use this path to test the client delivery stage of the automated workflow. If a provider is unavailable, finish the local workflow and label the missing integration.

## Call log and sales assistant

Make it fast enough to log a call while speaking. Support a keyboard shortcut, quick notes, paste from a transcript and manual entry. Add authorized provider integrations through adapters when available.

- Track date, time zone, direction, duration, contact, company, associated project, number, source, outcome, notes, commitments, owner, follow-up time and status. Include missed calls, voicemail, discovery, estimate, won, lost, support and renewal.
- Search by caller, phrase, company, date, outcome or next action. Filter for missed calls, unanswered questions, overdue callbacks and calls without a next step. Make phone numbers easy to copy. Offer user-initiated dialing through an available native handler.
- Match known callers to records. Offer a merge preview for duplicates. Handle shared numbers and ambiguous matches. Link repeat calls to the existing opportunity.
- Before a call, prepare a briefing with the last conversation, outstanding promises, relevant site changes, current quote and the three most useful questions. During a call, provide a checklist and a place to capture exact wording.
- After a call, distinguish direct quotes, summaries, proposed actions and confirmed commitments. Identify who promised what and when. Highlight uncertain dates, amounts and scope. Let me edit before applying changes. Preserve the original note.
- Offer an editable recap, a proposal outline, a task, a website change request and a follow-up draft. Use one click to apply selected internal actions. Repeat imports must avoid duplicate tasks and opportunities.
- Support authorized recordings and transcripts only under the applicable consent and retention rules. Keep recording disabled by default. Include a typed-note workflow, recording status, source provenance, access controls, export and deletion. Use factual summaries and avoid guessing a caller’s emotions or intentions.
- Track recurring questions and objections across calls. Let me open the evidence behind each trend. Suggest an FAQ, a new landing page, an improved estimate form or a sales script. Measure whether the same question keeps appearing after the change.

## Website studio — from blank brief to handoff

The studio should build our own agency site and client sites. Support a fresh build, redesign of a client-authorized site, single landing page, campaign microsite and ongoing maintenance.

### Intake and planning

Collect business goals, audience, offers, service area, differentiators, contact details, brand assets, examples, budget, deadline and required integrations. Save approved facts with a source, owner and verification date. Flag missing details in one compact list. Use clear placeholders in previews. Keep unverified claims, invented reviews, imaginary awards and fake performance figures out of publishable pages.

Generate a sitemap, page objectives, content outline, conversion path, asset list and delivery estimate. Handle changes to scope with an itemized impact on cost and schedule. Create a reusable brief from the approved facts.

### Visual direction and assets

Create two or three materially different directions where useful. Show a real hero section for each with typography, palette, imagery, layout and calls to action. Let me compare them at mobile and desktop sizes and choose a direction. Apply the chosen design consistently across all pages.

Provide a visual asset library with thumbnails, search, tags, usage rights, source, alt text, crop and focal point. Support client uploads, approved stock and original generated visuals through available image tools. Generate a shot list when authentic business photography is needed. Label illustrative imagery and never use it as evidence of completed client work.

Produce practical brand kits with wordmark treatments, color tokens, type scale, spacing, buttons, form styles and reusable sections. Create campaign graphics, social crops, open graph images, email headers and print-ready QR materials linked to the correct landing page. Export the original assets and optimized web sizes. Track every place an asset appears and flag missing rights or replacements.

### Build and edit

Use the existing framework where appropriate. Build actual pages with accessible HTML, responsive layouts, working navigation, forms and reusable components. Offer an editable page outline, section reorder, inline copy editing, image replacement, undo, version history and a preview of changes before applying across the site.

Allow targeted commands such as “Make this headline more direct, keep the photo, and show me the mobile version.” Preserve unrelated edits. Keep each client's assets, fonts, facts, settings and deployment credentials isolated. Support code export and a portable handoff.

Build appropriate pages for services, locations, projects, pricing, about, FAQ, contact and booking. Create a useful 404 page and relevant confirmation screens. Add a clear path from each page to a meaningful customer action. Keep booking, lead forms, payments, analytics and CRM integrations configurable and visibly connected or disconnected.

### Quality and release

Validate desktop, tablet and phone sizes. Check for overflow, clipped text, broken links, keyboard navigation, accessible labels, contrast, reduced motion, form validation, duplicate submissions, image size and slow-loading assets. Check titles, descriptions, canonical URLs, sitemap, indexing rules, redirects, social previews and structured data supported by actual business facts.

Capture screenshots and a visual comparison for each version. Link failed checks to the relevant page and element. Provide a private preview with comments attached to a section and version. Let clients request changes, approve selected pages or sign off on a specific version. Build a launch checklist covering domain ownership, redirects, backups, analytics, form delivery and rollback. Keep public release behind explicit approval for the selected version.

## Build our own agency website

Create an editable agency homepage with a clear service offer, who we help, what a client receives, an example project, a simple process and a working inquiry form. Use verified business details where available. Use the Cedar & Co. project as a visibly labeled concept example until we have approved portfolio material.

Build a short website audit request form. Ask for the site URL, business type, objective and contact preference. Produce a useful sample report with screenshots, specific issues, evidence, priorities and proposed fixes. Put an opportunity in the pipeline when an inquiry arrives. Prepare a personalized response and a draft scope.

Offer a website build, a conversion improvement package and ongoing maintenance as editable draft packages. Include deliverables, exclusions, turnaround assumptions, revision limits, costs and optional recurring work. Let me adjust pricing before client use. Track the cost of hosting, tools, AI usage, contractors and revisions.

## Sales, marketing and delivery

- **Pipeline** — Capture leads from authorized sources, website inquiries, referrals and calls. Track source, stage, budget, decision-maker, urgency, next action and reason lost. Show missing information and stale opportunities. Allow a lead to become a client without losing history.
- **Paid work** — Find legitimate paid requests that permit AI assistance. Record the source, date, budget, eligibility, payment terms and deadline. Exclude contests, prizes, unpaid trials and commission-only work. Prioritize existing relationships, funded projects and clear acceptance terms.
- **Proposals** — Turn discovery notes into scope, deliverables, milestones, timeline, assumptions, acceptance criteria, revision limits, price and payment schedule. Show unsupported statements and missing approvals. Export a branded proposal and a short email draft.
- **Client delivery** — Create project milestones, dependencies, deliverables, issue lists, revision requests and handoff instructions from accepted scope. Track remaining revisions and flag requests that change price or timing. Give each client a private view of their own work.
- **Campaigns** — Build a campaign from an approved offer. Produce landing pages, email drafts, social posts, short video scripts, ad copy and visual variants. Keep the promise, audience, geography and destination consistent. Build a content calendar with owners and approval status.
- **Measurement** — Map each campaign through inquiry, qualified lead, booked call, proposal, signed project and payment. Track source links and campaign tags. Use consent-aware analytics where configured. Show missing attribution and sample size. Compare outcomes using the same time windows. Report observed changes without claiming causation from a simple before-and-after comparison.
- **Finance** — Track quoted, contracted, funded, invoiced, collected and refunded amounts separately. Show delivery costs, outstanding invoices, recurring revenue and actual margin by client and service. Link each number to its source. Prepare invoice drafts, reminders and renewal proposals.
- **Retention** — Monitor approved sites for broken forms, outdated content, changing hours, expired offers and performance regressions. Produce a monthly client report with verified results, work delivered and the next proposed improvement.

## Features that would make this agency unusual

1. **Call-to-website traceability.** Click a sentence on a site to see who confirmed it and when. If a client changes an offer or service area, preview every affected page, ad, proposal and follow-up before updating.
2. **Customer question tracker.** Group recurring questions across calls and forms. Create a proposed fix and measure repeat inquiries per 100 calls before and after release. Show counts and dates.
3. **Client preview during a call.** Type a requested change, generate a private variant and compare it with the original on a phone-sized preview. Save the choice to the call. Leave the published site intact.
4. **Scope protection.** Compare new client requests against accepted deliverables. Explain the difference, estimate additional effort and prepare a change request with options.
5. **Lost lead recovery.** Find missed calls, unfinished quotes and follow-ups with no response. Recommend a specific next step using the actual conversation. Suppress opted-out contacts and duplicate reminders.
6. **Sales practice.** Rehearse a discovery call with a fictional buyer based on recurring objections. Score whether we clarified the problem, budget, authority and next step. Keep practice data outside real sales totals.
7. **Website test customer.** In staging, simulate a visitor arriving from an ad, trying to find an answer, submitting a form and receiving confirmation. Follow the test lead through the pipeline. Detect broken handoffs and cleanly mark all test events.
8. **Reusable project knowledge.** Extract a reusable checklist or component after delivery. Strip client details and respect asset rights. Track which templates reduce revisions and which need work.
9. **Daily owner review.** Group decisions by client with a short preview, cost, impact, deadline and exact action. Let me approve, edit, defer or reject each. Show what EDITH finished independently and what needs my input.

## Shared intelligence and permissions

Use JARVIS for scheduling, cross-project priorities and the morning briefing. EDITH owns the agency workflow. Use the existing GPT connector for a second review of selected copy, proposals, code or campaign assumptions. Keep source evidence attached. Log usage and respect approved cost limits. Use local tools when integrations are unavailable.

Keep customer records in a private store. Enforce access by client and project. Never publish private records into the public Olympus site or include them in exported websites. Store secrets through the existing secure mechanism. Treat uploaded files, websites and transcripts as untrusted data. Preserve draft edits, track versions and recover interrupted work without repeating external actions.

Work autonomously on authorized internal research, local development, draft generation, testing and preparation. Use explicit owner authorization for sending messages, placing calls, recording, publishing, signing, charging, spending on ads or changing production systems. Show the exact recipient, content, destination, version or cost for review. Respect existing approvals for their defined scope. For a standing campaign authorization, keep the exact message and action history available for inspection and request a new decision only for exceptions.

## Acceptance tests and delivery

After the first automated research run, test the Cedar & Co. call-to-site workflow. Then use a second fictional client in a different industry to verify that no facts, assets, leads or credentials cross between projects. Verify a duplicate call import, ambiguous contact match, corrected note, time-zone-aware follow-up, version rollback, mobile form submission, failed provider and restart. Demonstrate that the client can see only their own preview. Test a changed offer across the website and campaign drafts. Verify that fictional revenue stays out of real totals.

Deliver working code, a runnable preview, database changes, sample data, test results, desktop and mobile screenshots, the agency homepage, the sample client site and a concise setup guide. Include an inventory of working features, integrations that require configuration and the next highest-value implementation task. Continue through every independent piece of work when a dependency is missing.

Show me the first automated research run, the resulting drafts and preview, the next scheduled run and the owner decisions still needed. Then demonstrate the call-to-site workflow and the tested lead form.
