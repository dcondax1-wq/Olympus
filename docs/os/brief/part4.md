Part 4) Trading # Olympus • FRIDAY — Trading system repair and ongoing learning

Claude, use this brief in place of the earlier FRIDAY trading prompt. We’re actively repairing our trading system. Build shared infrastructure for every current and future bot, strategy and account. Start by finding where the system breaks and fixing the underlying causes. Preserve the work already underway.

FRIDAY should answer three questions across the entire operation. What happened? Where did it go wrong? Did the repair improve the outcome? A strategy is one component of that investigation.

## 1. Audit the whole operation

Inspect the editable source, current changes, open issues, logs, configuration and tests. Identify each running and planned bot, strategy version, instrument, venue, account, environment and data provider. Map the path from source data through signals, risk checks, orders, fills, positions, settlement and reporting. Include restarts and manual interventions. Verify what ATLAS refers to before changing any identifiers.

Trace at least one real incident if records exist. Find the earliest point where expected and observed behavior diverged. Check for shared causes across bots. Prioritize incorrect positions, duplicated orders, stale data, risk failures and inaccurate reporting. Record evidence, impact, root cause, repair and a regression test. If evidence is missing, identify the missing records and add instrumentation. Keep investigating independent issues.

## 2. Build a shared trading record

Reuse existing storage and interfaces. Give every bot the same event format with extensions for venue and strategy details. Capture timestamps for events and receipt, source, account, environment, bot, strategy version, instrument, session, decision ID and related order and fill IDs. Preserve raw evidence and make corrections traceable.

Record what each bot knew, what it intended, why it acted or skipped, which risk checks ran and what actually happened. Include rejected orders, partial fills, cancellations, fees, latency, position changes and settlement. Track manual actions separately. Keep hypothetical outcomes distinguishable from actual fills.

Make ingestion repeatable. Handle late, duplicated and missing events. Reconcile orders, positions and balances against available broker or venue records. Report discrepancies and unknowns explicitly. Preserve historical identifiers and isolate simulation, paper and live records.

## 3. Diagnose failures across layers

Build checks that work across strategies and show the affected bots and accounts.

- **Data** — Missing quotes, stale timestamps, clock drift, wrong instruments, gaps, inconsistent prices and session boundaries.
- **Decisions** — Unexpected signals, missing inputs, skipped opportunities, conflicting actions and strategy version changes.
- **Execution** — Delayed acknowledgments, duplicate submissions, partial fills, rejected orders, unexpected slippage and recovery after disconnects.
- **Risk and exposure** — Combined positions across bots, conflicting orders, shared account limits, missing position state and concentration in related markets.
- **Accounting** — Reconcile gross and net results, commissions, fees, settlement and open exposure. Check that shared fills are counted once.
- **Operations** — Detect stalled workers, missed schedules, failed restarts, disconnected feeds and discrepancies between the dashboard and underlying records.

Give FRIDAY a way to trace a result back through all these layers. Show the evidence supporting a diagnosis and any unresolved explanations.

## 4. Make the system learn from repairs

Maintain a searchable history of incidents, hypotheses, experiments, rejected changes and verified fixes. When an issue recurs, retrieve similar cases and rerun the relevant checks. Turn confirmed failures into reusable regression tests.

Allow FRIDAY to propose and run isolated experiments on any layer. Examples include detecting feed degradation sooner, improving fill estimates, identifying a recurring reconciliation error or evaluating a strategy change. Use deterministic checks for accounting and risk. Use statistical models where measurable outcomes and sufficient data exist.

For each experiment, record the affected components, baseline, hypothesis, success metric, failure condition, data cutoff, configuration and result. Compare the old and repaired versions on identical inputs. Replay the original incident and healthy sessions. Check for regressions in other bots. Report results by strategy, account and venue as well as across the system.

For predictive models, train on completed outcomes and evaluate on later unseen periods. Exclude overlapping outcomes between training and evaluation. Account for fees, slippage, uncertainty and changing conditions. Track performance on fresh data in shadow mode. Store candidate versions and reasons for rejection. Schedule repeat evaluations when new evidence arrives.

Keep the learning process independent of live orders and hard risk limits. Use the existing owner approval path for live changes. Preserve rollback options.

## 5. Support different markets through adapters

- **Futures** — Handle contract identity, tick value, multiplier, session times, contract rolls, fees and position reconciliation.
- **Kalshi** — Track event relationships, market rules, YES and NO prices, liquidity, fees, deadlines and settlement. Keep unresolved events pending. Evaluate probability calibration where forecasts exist.
- **Future markets** — Define the interface for additional venues and asset types. A new strategy should plug into the shared journal, replay, diagnostics, risk reporting and evaluation without a rewrite.

Reuse existing strategy logic. Keep signal formulas, model features and entry or exit rules inside their respective strategy modules. The shared system should accept multiple strategies, including rule-based bots and bots without predictive models.

## 6. Connect Olympus

Use the existing Trading and Data sections. FRIDAY should show overall health, affected bots, open incidents, evidence, repairs, regression results and the next investigation. Allow drill-down from the whole operation to an account, bot, strategy or individual decision. JARVIS should receive a concise morning report with links to the underlying records. Use the GPT connector for independent review when available. Calculate performance from recorded data.

## 7. Prove it works across strategies tonight

1. Trace and repair the highest-impact reproducible fault you can establish from available records. If real records are unavailable, use clearly labeled fixtures and document the evidence needed to diagnose the actual system.
2. Run two different strategies through the same journal and replay tools. Use existing strategies where available. Otherwise use distinct test fixtures. Demonstrate that one shared feed failure affects both and a strategy-specific defect affects only the relevant bot.
3. Test a shared account with overlapping exposure, a duplicate fill, a partial fill, a disconnect and a restart. Verify that the aggregate position and fees reconcile once. Check that a missing position blocks new entries in simulation.
4. Replay the failure before and after the repair. Show the original failure, the corrected result and a healthy case that still passes. Demonstrate that an ineffective change can be rejected.
5. Add a third strategy through the documented interface and show that the shared code still works without modification. Verify that a Kalshi event awaiting settlement remains pending.

Deliver working source, tests, a reproducible run command, the system map, the incident report and a prioritized repair backlog. State which findings came from real records, which came from fixtures and which components remain unverified. Continue fixing independently reproducible issues while missing integrations are being resolved.
