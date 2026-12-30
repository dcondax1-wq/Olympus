Part 6) Connectors, Organization, Cleaning. # Olympus • Organize my Mac, unify every dashboard and connect my accounts

Claude, take ownership of organizing my work across Olympus Desk, my MacBook, my business accounts and my AI agents. I want to open Olympus and know what matters today, find any project quickly and let the agents handle routine work. Build the infrastructure and start doing the organization. Keep my involvement to sign-ins, necessary decisions and a short review of proposed changes.

This is a standalone assignment. It complements the existing JARVIS, FRIDAY, EDITH and GPT connector work. Inspect their actual implementation before building new services. Preserve current work and use the same records, navigation and permissions across projects.

## How to run this assignment

Use two builders in parallel if the current Claude environment supports it. The main session owns Agent A and integration. Start one worker for Agent B with separate file ownership or a clean worktree based on the current project. If other work is underway, coordinate with those owners and avoid competing changes.

- **Agent A — Olympus and Mac organization.** Inventory the dashboards, unify navigation and data, build the daily workspace, create a reversible Mac cleanup workflow and test the existing desktop features.
- **Agent B — Accounts and integrations.** Inventory provider access, connect available tools, implement the connection status screen and test the calendar, inbox, file and social workflows. Own credential handling and provider adapters.
- **Together** agree on record IDs, project and account boundaries, source links, event times, task ownership, permissions and test fixtures. Use one task list. Bring me one consolidated list of sign-ins and decisions. Keep working on independent items while waiting for account access.

Plan for an 8–10 hour development window. Use elapsed time as a guide, move ahead when ready and leave a runnable checkpoint if interrupted. If a provider is unavailable, complete the local workflow, test it with labeled fixtures and show the exact next setup step.

## 1. Inventory what I already have

Find the editable Olympus Desk source, hosted dashboard project, background services, bots, agency project, agent prompts and active development branches. Check existing project instructions and builds. Locate the correct source before changing anything. If only the installed app is available, create a development copy and identify which source is missing.

Build a single private inventory that answers these questions.

- Which dashboards, apps, accounts, projects, databases, folders and automations are in use?
- Where is each authoritative record? Who owns it? Which other views display it?
- Which integrations work in this Claude session and which work in Olympus itself?
- Which data is stale, duplicated, disconnected, missing or simulated?
- What is the next action, and can the system perform it independently?

Log only useful metadata. Avoid copying private content into the inventory. Give each connection and project a stable ID. Link to the actual source or settings page. Record the last verified time and the test performed.

### Existing Olympus Desk reference

The installed app has web assets at `/Applications/Olympus Desk.app/Contents/Resources/web`. Inspect `app.js`, `core.js`, `index.html` and `style.css` for current behavior. The observed hosted base is `https://dcondax1-wq.github.io/renaissance/`. Confirm actual development and production routes before editing.

Desk uses a WebKit message handler named `desk`, local state, a room selector and native viewer positioning. Inspect `ROOMS`, `goRoom()`, `followRoom()`, `sendRect()` and wake handling. Its browser fallback includes sample calendar and Spotify data. Verify the real native path before reporting either integration as connected.

Preserve the menu, vinyl player, tonearm timer, weather, calendar, battery, notes, tasks, media controls and room viewer. Work in source or a development copy. Keep credentials, account records and personal data out of public pages and static assets. Protect privileged Mac actions behind a trusted local service.

## 2. Organize every dashboard

Inventory every route, including hidden pages, aliases and older dashboards. Give each page a clear purpose, owner, primary actions and source of truth. Fix dead links, duplicate controls, inconsistent names, outdated navigation, stale data and conflicting totals. Preserve incoming links and saved room selections. Migrate records with a backup and a reversible mapping.

Use these nine observed rooms as the starting map. Extend it to any additional pages you discover.

| Room | Existing route | What belongs there |
|---|---|---|
| Home | home.html | Today, meetings, top priorities, agent status, active projects, important alerts and pending decisions. Link to the underlying records. |
| Trading | trading.html | Bot health, decisions, incidents, feed status, orders, positions, risk and replay. Separate simulated, paper and live records. |
| Data | data.html | Source inventory, freshness, imports, quality checks, missing records, reports and experiment history. |
| JARVIS | more.html | The current JARVIS screen, command input, missions, memory, tools, activity and the daily briefing. |
| Planner | planner.html | Unified schedule, tasks, deadlines, recurring work, focus blocks and follow-ups. |
| Money | money.html | Cash, invoices, collected revenue, expenses, AI costs, realized trading results and net worth from verified records. |
| Prop accounts | mffu.html | Account-specific status, limits, evaluation progress, payout records and reconciliation. |
| Agency | agency.html | EDITH, leads, client timelines, calls, email drafts, websites, campaigns, approvals and delivery. |
| Personal | personal.html | Personal projects, routines, private notes, goals and personal calendar. Keep business access distinct. |

### Make the system feel like one workspace

- Use the existing top JARVIS, FRIDAY and EDITH controls. JARVIS must open its real in-progress screen. FRIDAY opens trading operations and EDITH opens agency work. Preserve each conversation and unfinished draft when switching.
- Add global search across approved sources. Search by person, business, project, file, task, event, mission or incident. Return the source, date and a direct link. Respect the current account and project scope.
- Add a single inbox for action items. Every item has a next step, owner, due time, source and status. A task seen in Home, Planner and Agency should be the same task. Completing it anywhere updates all three.
- Maintain one project record with linked files, meetings, decisions, client threads, drafts and financial records. Let me open the entire project from a single result.
- Give me a simple way to distinguish personal and business work. Keep source accounts visible when choosing a sender, calendar, social identity or file destination.
- Give each agent the same approved tools. Specialize their default views. Let me hand off a mission with the original brief, evidence, progress and next action.
- Preserve the current black-and-silver design. Use existing typography and controls. Fix inconsistent spacing, unreadable states, clipped controls and keyboard navigation where they interfere with use.

## 3. Clean up my MacBook

Start with a read-only inventory of the folders I authorize. Prioritize Desktop, Downloads, Documents, project folders and user-selected cloud folders. Measure size, file count, recent activity, duplicates, loose screenshots, installers, old exports and unfinished projects. Identify which items are synced, shared, referenced by code or in active use.

### Build a practical organization system

Use existing folders where they make sense. Propose a simple structure for active projects, agency clients, trading research, personal documents, reference material, incoming files and archives. Keep each client's contracts, assets, website source, deliverables and reports linked to its project. Preserve the original locations of active repositories and linked assets.

Create a searchable project index with a short description, owner, working folder, source repository, important links, most recent deliverable and next step. Use Finder tags, aliases or project links for items that need to appear in multiple places. Avoid making extra copies.

Generate a cleanup preview showing each proposed move, reason, original location, destination, size and potential impact. Group changes into a few clear batches. For duplicates, verify content equality and preserve distinct versions. Identify the preferred copy based on active references and provenance. Show likely storage savings separately from files merely being reorganized.

Protect active repositories, hidden configuration, app libraries, cloud placeholders, shared files, linked media, backups, credentials and system folders. Leave uncertain items in place. Avoid downloading cloud-only content just to inventory it. Review startup items and large applications by purpose and resource usage. Keep application removal and system changes for a separate owner decision.

Implement a reversible cleanup runner. First test it on a temporary folder with duplicate names, active files, missing files, nested folders and a simulated interruption. Record a manifest of every change and provide an undo command. Recheck the source and destination before moving anything. Skip conflicts and preserve timestamps and metadata where possible. Never overwrite an existing file.

Apply only batches covered by my explicit approval. Ask once for the complete proposed batch. Use a recoverable archive for uncertain items. Keep deletion, emptying Trash, uninstalling applications and changing system settings outside the approved move batch.

### Keep it organized

Create a recurring review for incoming files and screenshots. Suggest destinations from project context. Flag old exports, duplicate downloads and files with no project link. Start in preview mode. Allow an approved rule to move only explicitly scoped file types within selected folders. Give me a weekly summary with a restore option.

## 4. Connect the accounts I actually use

Create a private Connections screen accessible from JARVIS. For each provider show the account identity, workspace, granted capabilities, last successful check, last sync, next sync, pending permissions, errors, reconnect action and disconnect control. Show whether each tool is available to Claude, Olympus or both.

Use existing authorized connections first. Check supported native integrations, official APIs and compatible MCP tools. Verify current provider requirements from official documentation. Use the smallest access scope that supports the chosen workflow. Store tokens in the appropriate secure local store or private backend. Never request passwords in chat, extract browser sessions, print tokens or copy secret files into the project.

Status should reflect evidence. Use available, needs sign-in, authorized, verified, limited, expired, disconnected, error or sample. A successful sign-in alone is insufficient. Run a harmless read against the selected account and verify the result. For write features use a local test or approved sandbox before requesting real access.

### Priority 1 — Daily essentials

- **Apple Calendar and Google Calendar** — Read selected calendars, show today's agenda, find availability, detect conflicts and prepare focus blocks. Handle recurring events, all-day events, time zones and cancellations. Check whether Google events already appear through the native Mac calendar. Use calendar IDs and event identifiers to avoid double-counting.
- **Gmail** — Connect the correct personal and agency mailboxes separately. Search approved threads, identify action items, link conversations to projects, prepare replies and track follow-ups. Preserve threading and existing labels. Use local drafts where provider draft access is unavailable. Show sender identity before any send.
- **Google Drive, Docs, Sheets and Slides** — Find authorized project files, link them to Olympus, retrieve the latest version and prepare documents, reports and proposals. Preserve sharing settings. Use stable file IDs and direct links. Keep each client's folder isolated.
- **Google Contacts and authorized contact lists** — Match business contacts, identify possible duplicates and link calls and email. Preview any merge. Keep personal address books separate.
- **Apple Reminders, Notes, Finder, iCloud Drive and local files** — Reuse actual supported access. Integrate with existing tasks and notes where useful. Link the source item and avoid duplicate copies. Preserve the owner's chosen storage location.

### Priority 2 — Agency and communication

- **Social profiles** — Inventory the accounts I use on Instagram, Facebook Pages, LinkedIn, X, TikTok and YouTube. Distinguish personal identities, business pages and client accounts. Verify supported capabilities per profile. Where authorized, retrieve post history and analytics, prepare platform-specific drafts, build a content calendar and queue approved assets. Keep published posts, drafts and scheduled items distinct. Use an export workflow when a provider lacks direct publishing access.
- **Calls and meetings** — Connect the actual phone or business calling provider, meeting calendar and video meeting tools where available. Track missed calls, outcomes, notes, agreed actions and follow-ups. Support manual call logging. Keep recording and transcription subject to applicable consent requirements and explicit configuration.
- **CRM and client work** — Connect existing lead records, forms, booking tools, project trackers and client folders. Match contacts and link each conversation to one opportunity. Preserve opt-outs and prior commitments.
- **Creative and web tools** — Inventory design libraries, approved brand assets, website hosting, domains, CMS, repositories, analytics and search reporting. Link website versions to clients and track certificate, domain and renewal dates. Work on private previews and approved project environments.
- **Marketing tools** — Connect authorized analytics, advertising and email marketing accounts. Read campaign performance and costs. Build a calendar and drafts. Keep ad spend, public posting and outbound campaigns within explicit authorizations.

### Priority 3 — Operations and future connections

- **Finance** — Inventory authorized invoicing, accounting, payment, subscription and bank data sources. Begin with read-only reports or approved exports. Track collected payments, outstanding invoices and recurring expenses. Keep estimated, pending and settled amounts distinct. Reconcile duplicate imports.
- **Trading** — Inventory the market data, broker, futures, prop account and Kalshi connections that actually exist. Use read-only status and reconciliation. Identify stale feeds, missing records and risk alerts. Preserve the existing FRIDAY controls and live settings.
- **Engineering and AI** — Verify Git repositories, issue trackers, local development tools, Claude Code, GPT connector, model usage, storage and background jobs. Test a sanitized request through the real connector. Track actual availability and costs. Reuse current configurations.
- **Other providers** — Add a reusable adapter interface for future services. Cover connection, permission discovery, safe reads, optional actions, sync cursor, retries, export and revocation. Make adding a provider independent of dashboard redesign.

Track connection dependencies in one setup checklist. For each missing item provide the exact account, provider, required capability, official setup location and minimal owner action. Group sign-ins logically. Skip unused services and paid upgrades unless a real workflow requires them.

## 5. Make daily operations automatic

Build scheduled and event-driven workflows with stable event IDs, retries, checkpoints, restart recovery and a visible pause control. Reuse JARVIS scheduling if present. Verify whether jobs run with the window closed. Report sleep and missed-run behavior accurately. Catch up once when the Mac wakes. Expose last success, next run and error details.

### Morning briefing

Combine today's appointments, urgent email, tasks, pending approvals, new leads, client deadlines, website issues, trading health and upcoming bills. Rank by urgency and impact. Link each item to the underlying record. Prepare the work before asking me to decide.

### Client request

A new inquiry or authorized email creates or updates the client record. EDITH links the thread, prepares a reply, finds available meeting times, creates a follow-up and attaches the relevant proposal or website draft. JARVIS shows the task once in Planner and Home. After a meeting, turn approved notes into actions and a recap.

### Content workflow

An approved offer generates a content plan, tailored drafts, resized graphics and a suggested schedule for each connected channel. Check claims against approved client facts. Flag any broken links or outdated offers. Keep publishing subject to the approved channel and campaign scope.

### Project handoff

When I say “Get me ready for this project,” open the relevant workspace, collect recent files, summarize the last decisions, show outstanding tasks and prepare a focus session. Let me resume after restart without searching for context.

### Weekly organization

Review unused subscriptions, stale projects, unresolved alerts, failed syncs, duplicate records, upcoming renewals, large files and unanswered leads. Prepare a short list of proposed fixes. Track which actions saved time and which automations still require repeated intervention.

## 6. Owner controls and privacy

Automate approved internal organization, research, drafting, tests and reporting. Use a single action queue for decisions that require my identity or authority. Give me the exact account, recipients, content, file changes, cost and timing for the actions I am approving.

Keep account authorization distinct from permission to send, publish, invite, spend, move files or change production systems. Reuse explicit standing permissions only within their existing scope. Require a separate decision for destructive changes, account access expansion, public releases, live orders and financial transactions.

Keep private data local or in approved services. Prevent private records from appearing in public dashboards, logs, shared previews or another client's account. Provide a way to revoke a provider, stop its scheduled jobs and review retained data. Keep the last known result visible with its timestamp when a source disconnects.

## 7. Overnight plan

| Time | Agent A | Agent B | Shared outcome |
|---|---|---|---|
| 0–1 hr | Inspect projects, dashboards and Mac folder scope. | Identify providers, permissions and existing tools. | One inventory, agreed ownership and a short setup list. |
| 1–3 hr | Repair room navigation, shared tasks and project index. | Build status registry and test calendar, Gmail and Drive access. | One shared task visible across rooms with traceable sources. |
| 3–5 hr | Build cleanup preview, reversible runner and undo test. | Connect available daily tools and unify event and thread identities. | A verified calendar view and a reviewable cleanup proposal. |
| 5–7 hr | Build global search, Home briefing and linked project views. | Add social, agency, financial and trading read adapters where available. | One client workflow across inbox, calendar, files and Planner. |
| 7–8 hr | Verify all room routes, Mac features and state restoration. | Test expired credentials, duplicate imports, offline recovery and revocation. | Runnable local checkpoint and a preliminary report. |
| 8–10 hr | Resolve remaining dashboard defects and organize approved project records. | Expand the highest-priority available integrations and test scheduled runs. | Full verification, screenshots, setup actions and rollback instructions. |

If the core work finishes early, continue with file version comparisons, project handoff exports, calendar conflict detection, duplicate contact review, an account renewal calendar, provider health history, a social asset library, website monitoring, automatic briefing quality checks and backup restoration tests. Rank these by actual time saved.

## 8. Acceptance tests

1. Open all nine known rooms and every additional discovered route. Confirm navigation, saved state, keyboard access and the three agent entry points. Verify the existing calendar, timer, notes, tasks, music and media controls.
2. Display a calendar event visible through both native and Google sources exactly once. Update it in a test environment and verify the unified view. Check a recurring meeting spanning a time-zone change.
3. Import a test client request twice. Confirm one contact, one active thread, one next action and one draft. Open the linked project and supporting file. Finish the task in Planner and verify Home and Agency update.
4. Prepare a social campaign for a test account and verify that every draft targets the intended identity. Demonstrate a disconnected-provider export.
5. Run the cleanup workflow on fixtures. Simulate a collision and interruption, then undo and verify original paths and file contents. Show the real inventory and proposed batches when access permits.
6. Revoke a test connection and verify dependent jobs pause. Confirm independent tools still work. Restart and verify the job queue, unsaved drafts and account boundaries.
7. Check the public site build, exports and logs for leaked test secrets or private fixture data. Confirm a client preview cannot access a different client's records.
8. Show me exactly how to tell which services are live, which are limited, and which have only passed local tests.

## Deliver one morning report

Include the runnable build and exact launch command, a dashboard map, the private connection inventory, the Mac cleanup preview, completed changes, screenshots, test evidence, costs where known and a rollback path. Give me a concise list of the remaining sign-ins or approvals, ordered by how much work each unlocks.

Start now with the actual project inventory and two workstreams. Keep working through independent tasks. I want the first usable result to be a single view of my day and a clear path from every item to the work behind it.
Get started with work, have a routine and plan built, work efficiently, find ways to use less code but still get the same result. Ensure the hihgest quality, most professional build, clean and perfect. Have all of this done. Updated and a report at 6 am of whats done. Make sure the report is very clean and to the point, nothing to much, bulleted description of whats done. Goodluck
