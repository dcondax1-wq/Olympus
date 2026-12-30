Part 3) Agents. # Olympus Desk — Make the three agents at the top work

Claude, implement this in the current Olympus project. Start with the top controls and the existing JARVIS screen you’re building. I want one click to take me straight into the agent I chose. Keep working on the functionality and use the current desktop styling.

## Make the top controls work

Use the existing JARVIS, FRIDAY and EDITH controls at the top of my MacBook home screen. If any are missing, add them alongside the others. Keep all three accessible when switching screens. Show which agent is active and provide a simple way back to the previous room.

- **JARVIS** opens the actual JARVIS screen in progress immediately, inside Olympus Desk. Use the same component, route, conversation, memory and mission state as the existing JARVIS entry point. One click should show the working screen with its command input ready. Preserve unfinished work when I switch away and return.
- **FRIDAY** opens its own workspace with a command input, recent work, bot status and quick actions for markets. Let me ask it to do general work too.
- **EDITH** opens its own workspace with a command input, recent work, agency opportunities, drafts and follow-ups. Give it the same general capabilities.

Use the existing room viewer or the current in-app navigation system. Keep the desktop controls, music, timer and room selector working. Support keyboard activation and restore focus when returning. A disconnected service should leave the rest of the workspace usable.

## Connect to the real project

Find the editable source and inspect the current branch, including any work in progress. The installed reference at `/Applications/Olympus Desk.app/Contents/Resources/web/app.js` maps JARVIS to `more.html`, Trading to `trading.html` and Agency to `agency.html`. Verify the current route before wiring the button. Prefer the in-development JARVIS screen when the hosted version is behind.

The installed Desk uses `ROOMS`, `state.room`, `save()`, `rooms()`, `goRoom()`, `followRoom()` and `sendRect()`. Reuse or extract the existing room-selection handler. Keep the selector, saved state and native viewer synchronized. Check that the native view leaves the top controls clickable. If the editable project is missing, build a local integration preview using the available assets and identify the exact source needed to finish. Work in source or a development copy.

## Give every agent the full toolkit

JARVIS coordinates by default. FRIDAY specializes in markets and EDITH specializes in business. These specialties should influence their default views and suggestions. All three can use every tool I’ve authorized for the current project. I should be able to ask EDITH to start a timer, FRIDAY to write a proposal or JARVIS to inspect a bot.

Use one shared tool registry, one mission store and one permissions system. Every agent should discover available tools and call the same implementation. Keep separate conversations with shared project context. Allow me to continue a mission with another agent without repeating the brief. Carry over the goal, evidence, files, completed steps and remaining work. Record who did what. A handoff should preserve the original scope and avoid repeating completed actions.

Wire existing capabilities first. For each tool show whether it is ready, needs setup or uses sample data. Include a searchable list of actions and a few useful shortcuts based on the selected agent.

| Shared capability | What I should be able to ask any agent to do |
|---|---|
| Mac and Olympus | Open an app or room, search approved folders, read a file, create a document, organize a project and resume a work session. |
| Planning | Review my calendar, create tasks, add notes, start focus, plan tomorrow and prepare a daily brief. |
| Research | Compare sources, check dates, summarize findings with links and save a report. |
| Projects and coding | Inspect a project, diagnose a failed test, draft a fix, run approved checks and summarize changes. |
| AI collaboration | Use the existing Olympus connector to ask GPT for a second opinion, review a draft or check a plan. Show the actual connection status and usage when available. |
| Missions and memory | Create, schedule, pause, resume and cancel work. Search saved decisions, edit memories and retrieve past results. |
| Agency | Find paid work that permits AI assistance, verify payment terms, prepare a proposal, draft delivery materials and track follow-ups. |
| Markets and money | Inspect read-only futures and Kalshi bot health, explain alerts, compare recorded results and summarize revenue, expenses and invoices from available data. |

Keep Mac actions behind the trusted local bridge. Validate tool inputs and use the existing access controls. Keep credentials private. Require my explicit authorization for external messages, purchases, contracts, trades, deployments and destructive changes. Preserve existing spending limits. Label simulated data clearly.

## Build and prove this tonight

1. Wire the top JARVIS button to the current JARVIS screen first. Verify that the top button and existing room entry show the same session. Switch away mid-draft and return.
2. Add FRIDAY and EDITH using the shared workspace and tool registry. Connect real Desk navigation, tasks, notes and focus controls wherever available. Save agent history and mission state using the existing storage system.
3. Run this cross-agent mission from the top controls. Ask FRIDAY to inspect a sample stale futures quote and add one verification task. Ask EDITH to continue that mission, write a short internal update and start a focus session. Open JARVIS and ask what happened. It should show the original evidence, the task, the draft and the timer. Reload and verify the task appears once and the mission can continue.
4. Test a second mission from EDITH. Prepare an agency proposal, request GPT review through the connector if available and pass the result to JARVIS for a morning brief. Show any unavailable connection honestly and retain the draft.
5. Verify the three buttons, keyboard navigation, back behavior, room synchronization, restart persistence and existing desktop features in the actual development build. Report the exact JARVIS route used, changed files, tests run, working tools and remaining setup. Continue implementation through independent work if a dependency is missing.

My first acceptance test is clicking JARVIS at the top and seeing the screen you are already building. Implement that before expanding the feature list.
