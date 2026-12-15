# Project ASCENDANCY: the owner's directive (received 2026-12-15 ~22:35 ET 12-14)

> Saved verbatim. The paste ended mid-section 12; sections 12 (rest) to the end are still to come from the owner.
> Lanes: wave1215 cloud sessions (STATE.md). Home Screen + Forge intro are LOCKED (do not redesign).

OLYMPUS — PROJECT ASCENDANCY

Complete Operational, Intelligence, Trading and Visual Engineering Directive

This is a major development initiative for Olympus.

The Home Screen and Forge introduction are now approved and complete.

DO NOT redesign or replace either.

The objective is to elevate everything else within Olympus to the highest achievable standard.

I want substantial improvements in reliability, intelligence, profitability research, graphical quality, user experience, automation, data collection and system coordination.

Do not spend the entire assignment making minor cosmetic changes.

Do not merely produce a report describing what could be built.

Implement, test, investigate and document as much meaningful work as the available environment permits.

Preserve existing production functionality.

⸻

1. PROJECT PRIORITIES

Priority 0 — Trading infrastructure reliability and execution correctness.

Priority 1 — Recovering valid trading opportunities currently lost through infrastructure problems.

Priority 2 — LIT and ATLAS research and execution improvements.

Priority 3 — Kalshi strategy research and infrastructure.

Priority 4 — Complete Olympus dashboard refinement.

Priority 5 — Advanced graphical effects and navigation transitions.

Priority 6 — Data Port intelligence environments.

Priority 7 — Mercury website agency development.

Priority 8 — Continuous learning, research coordination and automation.

Priority 9 — Security, testing and long-term maintenance.

Do not sacrifice trading reliability for cosmetic improvements.

Use isolated development branches and appropriate feature flags.

⸻

2. ESTABLISH THE CURRENT TRUTH

Before changing anything, audit the entire current Olympus environment.

Inventory:

* Every dashboard route.
* Every trading bot.
* Every strategy and strategy member.
* Every active account.
* Every deployed software version.
* Every data source.
* Every database.
* Every scheduled task.
* Every Windows service.
* Every cloud worker.
* Every research experiment.
* Every API integration.
* Every unfinished feature.
* Every existing automated test.
* Every known infrastructure failure.

Create a permanent system inventory.

Do not assume the repository version matches the Windows PC version.

Do not assume a feature functions because frontend code exists.

Distinguish:

* Implemented.
* Tested.
* Deployed.
* Operational.
* Blocked.
* Unverified.
* Requires authorization.

Investigate the missing Rapid account.

Verify account information against an authorized source.

The December 14 brief provides a dated operational snapshot, not guaranteed current balances or conditions.

⸻

3. PRESERVE APPROVED VISUALS

The following are locked:

* Olympus Home Screen.
* Forge introduction.
* Existing approved mountain branding.
* Existing approved Planner direction.
* Existing knowledge graph aesthetic.

Do not redesign these without explicit approval.

Use them as the foundation for the broader application.

The overall application should feel like one sophisticated private operating system.

Different departments can have different personalities while sharing consistent interaction patterns, navigation, spacing, typography and component quality.

⸻

4. PROJECT ARGUS — TRADING RELIABILITY

Our largest current problem is operational reliability.

December 14 findings include:

* Approximately seven combined weekly signals in the 2026 backtest.
* Approximately 1.8 weekly live signals since October 19.
* Repeated NinjaTrader data-feed stalls.
* Python process restarts.
* Multi-hour reporting outages.
* Late signal detection.
* Network adapter power-management warnings.
* NinjaTrader working directories potentially affected by OneDrive.
* Contract rollover contamination.
* Excessive entry latency.
* Delayed software deployment.
* Failed or misleading self-healing alerts.

Treat these as serious engineering problems.

Create a separate reliability engineering subsystem named ARGUS.

Its objective is not merely restarting programs.

Its objective is preserving safe execution, identifying failures, recovering safely and producing verifiable evidence.

Independent watchdog

Create a watchdog that does not depend on the main Python trading process.

Monitor:

* Python process availability.
* Main loop heartbeat.
* NinjaTrader process availability.
* Broker connection.
* Market-data connection.
* Last tick received.
* Last completed bar.
* Data-file modification timestamps.
* Signal evaluation latency.
* Order acknowledgment latency.
* Position synchronization.
* Protective order status.
* CPU usage.
* Available memory.
* Disk space.
* Network availability.
* Clock synchronization.
* Deployment version.
* Reporting availability.

Use separate heartbeats for each subsystem.

A healthy operating system does not prove the trading bot is healthy.

A running NinjaTrader process does not prove that market data is arriving.

An armed bot does not prove that an account is safe to trade.

⸻

5. RELIABILITY STATE MACHINE

Implement explicit operational states.

HEALTHY

DEGRADED

DATA STALE

CONNECTION LOST

RECONCILING

RECOVERY IN PROGRESS

POSITION UNKNOWN

PROTECTION UNVERIFIED

ENTRY BLOCKED

HUMAN INTERVENTION REQUIRED

Use controlled state transitions.

When market data becomes stale, block new entries.

When positions are unknown, block new entries and prevent blind recovery actions.

When reconnecting, reconcile actual positions and orders before rearming.

Never blindly restart NinjaTrader while an open position or protective order has an unknown state.

Determine which orders reside at the broker, exchange, provider server or local application.

Test actual provider behavior.

No automatic retry should be capable of creating duplicate positions.

If an operational failure cannot be safely resolved, escalate it.

⸻

6. WINDOWS HARDENING

Audit the Windows PC.

Provide exact changes, their purpose and a rollback plan.

Investigate:

* Disable sleep while plugged in.
* Prevent unintended hibernation during trading.
* Network adapter power-saving behavior.
* Ethernet versus Wi-Fi reliability.
* USB selective suspend where relevant.
* Windows Update restart scheduling.
* Active hours.
* BIOS power recovery options.
* System clock synchronization.
* Windows Event Viewer.
* Reliability Monitor.
* Scheduled Task execution history.
* Disk health.
* Storage capacity.
* Background CPU consumption.
* Memory pressure.
* Antivirus interference with application files.
* OneDrive synchronization conflicts.
* NinjaTrader document-directory location.
* Python process startup and recovery.

Do not disable important security protections globally.

Do not blindly disable Windows updates.

Do not perform disruptive network or operating-system changes while positions may be open.

Investigate moving NinjaTrader’s active working files outside OneDrive using supported procedures, with backups and configuration verification.

Validate every setting against the actual Windows and NinjaTrader installation.

Where supported, configure NinjaTrader connection-on-startup.

Understand interactive desktop, login and MFA requirements.

Do not bypass authentication.

⸻

7. SELF-HEALING AND SAFE RECOVERY

Build tiered recovery.

Tier 1:

Retry a failed lightweight operation.

Tier 2:

Reconnect a failed reporting or data-processing component.

Tier 3:

Restart an isolated non-execution worker.

Tier 4:

Reconcile broker state and perform an authorized safe restart of the trading process.

Tier 5:

Escalate unresolved or unsafe conditions.

Every recovery attempt should create an incident record.

Record:

* What failed.
* When it failed.
* How detected.
* What recovery was attempted.
* Whether recovery succeeded.
* Whether data was lost.
* Whether an opportunity was missed.
* Whether positions were affected.
* Whether human intervention was required.
* Relevant logs.

Do not report recovery as successful merely because a process started.

Recovery is successful only after verifying the relevant subsystem.

Use restart budgets and cooldowns to prevent endless restart loops.

⸻

8. PROJECT CHRONOS — ELIMINATE BAR-FEED FAILURES

Audit the NinjaTrader-to-Python data architecture.

Investigate whether the current polling loop is causing delayed signal detection.

The brief reports:

* Expected checks around +2 and +32 seconds.
* Actual checks sometimes 49–215 seconds late.
* 59 too-late holds on December 10.
* 11 too-late holds on December 14.

A hold is not automatically a missed valid trade.

Reconstruct each event.

Identify:

* Bar completion timestamp.
* Time NinjaTrader received the relevant data.
* Time the indicator exported it.
* Time Python received it.
* Time strategy calculation began.
* Time strategy calculation completed.
* Time order preparation completed.
* Time the order was submitted.
* Time the order was acknowledged.
* Time the order filled.

Create a complete latency waterfall.

Where practical, replace slow polling with an event-driven delivery system.

Evaluate:

* NinjaScript event-driven exports.
* Local named pipes.
* Local sockets.
* Lightweight local message queues.
* Append-only event files.
* Sequence numbers.
* Atomic file publication.
* Independent ingestion workers.

Choose the simplest reliable method supported by the existing architecture.

Do not introduce unnecessary distributed-system complexity.

Performance targets

These are engineering targets, not claimed current measurements.

* Healthy local bar delivery: p95 under 500 ms from exporter emission to Python reception.
* Strategy evaluation: p95 under 100 ms on representative workloads where achievable.
* Measure the complete path to broker acknowledgment separately.
* No silently dropped events.
* Every missed sequence identifiable.
* Every stale-data event recorded.
* No duplicate signal processing.

Measure actual latency distributions.

Do not advertise unrealistic execution guarantees.

⸻

9. PROJECT HERMES — EXECUTION ENGINE

The current execution delay reportedly averages approximately 2.7 seconds, with approximately two seconds attributed to a built-in wait.

Investigate exactly why the wait exists.

Do not simply remove it.

Determine whether it protects against:

* Incomplete files.
* Duplicate orders.
* Unconfirmed state.
* Position synchronization failures.
* Bracket-order races.
* Data publication timing.
* Other known bugs.

Build a safer event-driven alternative if possible.

Test fast entry using simulation before any production activation.

Order lifecycle

Every order must have:

* Unique signal ID.
* Unique order ID.
* Strategy ID.
* Account ID.
* Instrument and contract.
* Intended entry.
* Actual entry.
* Intended quantity.
* Actual quantity.
* Stop.
* Target.
* Submission timestamp.
* Acknowledgment timestamp.
* Fill timestamps.
* Current state.
* Error history.

Implement explicit order states.

INTENDED

RESERVED

SUBMITTED

ACKNOWLEDGED

PARTIALLY FILLED

FILLED

PROTECTED

CANCELLED

REJECTED

UNKNOWN

RECONCILED

Use durable intent records.

Use unique OIF filenames and order identifiers.

Publish complete OIF files atomically where supported and verified.

Consume actual NinjaTrader outgoing order and position update files.

Never interpret disappearance of an incoming order file as confirmation that a trade filled.

Test:

* Duplicate delivery.
* Partial fills.
* Rejected entries.
* Rejected protective orders.
* Delayed acknowledgments.
* Disconnects during submission.
* Process restart after submission.
* Stop modification failure.
* Target modification failure.
* OCO behavior.
* Recovery with an existing position.

Verify provider-specific protective-order behavior.

⸻

10. EXECUTION QUALITY LAB

Create a dedicated execution analysis system.

Measure:

* Signal-to-order delay.
* Order-to-acknowledgment delay.
* Acknowledgment-to-fill delay.
* Intended versus actual entry.
* Entry slippage.
* Exit slippage.
* Stop slippage.
* Commission.
* Partial fills.
* Rejections.
* Missed opportunities.

Show distributions rather than averages alone.

Report p50, p90, p95 and extreme outcomes.

The brief reports:

* ATLAS entry deterioration of approximately 10–16 ticks.
* LIT entry deterioration of approximately four ticks.

Investigate the dollar consequences.

At MNQ’s $0.50 per tick:

10–16 ticks equals $5–$8 per micro.

At 20 micros, that equals $100–$160 of entry deterioration before considering other effects.

Do not assume every trade uses 20 micros.

Use actual historical quantities to calculate the real impact.

Create a counterfactual analysis showing:

* Backtest execution.
* Observed live execution.
* Faster simulated execution.
* Conservative stressed execution.

Do not assume the theoretical fastest fill would have been obtainable.

⸻

11. ATLAS LATE-ENTRY PROBLEM

Investigate the current 45-second signal age limit.

Do not indiscriminately increase it to recover more trades.

Compare:

* Existing 45-second cutoff.
* Proposed 75-second cutoff.
* Original signal timing with a repaired data pipeline.
* Late entry with adverse-price protection.

Register these as separate experiments.

Preserve the structural stop.

Calculate position size using the actual executable entry, not the original theoretical entry.

If the entry moves too far from its intended price, the signal must be allowed to expire.

Test a predeclared candidate adverse-price limit of the smaller of:

* 2 NQ points.
* 0.10 times the original stop distance.

This is a research candidate, not an approved live rule.

Recalculate remaining reward-to-risk before entry.

Compare results after realistic slippage.

The objective is to recover valid signals, not chase expired signals.

⸻

12. CONTRACT ROLLOVER ENGINE

The December-to-March rollover reportedly introduced approximately 277 points of price discontinuity into the history.

This can invalidate:

* Previous-day levels.
* Previous-week levels.
* Daily bias.
* Session ranges.
* Liquidity sweeps.
* Targets.
* ATR calculations.
* Higher-timeframe features.

Build a formal contract management subsystem.

Every market record must identify:

* Instrument.
* Actual futures contract

[... cut off here in the owner's paste ...]
