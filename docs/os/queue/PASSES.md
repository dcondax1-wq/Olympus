# The 20 work passes (owner 2026-12-29 night)

**P01 · Baseline** — Find the actual entry point and run the normal case on the current build. Save the observed result and identify the first missing behavior. Record the exact route, code location, version and replay instructions.

**P02 · Input contract** — Define accepted inputs, defaults and validation for this request. Implement a typed boundary using the project conventions. Submit a missing required value and confirm a clear correction with no partial operation.

**P03 · Context binding** — Resolve the exact project, account, selected record and previous conversation needed for this operation. Use two similarly named records in separate workspaces. Verify the operation stays in the chosen scope.

**P04 · Execution path** — Implement the smallest working path through the real service, native adapter or local handler. Reuse existing logic. Run the specified input through its normal entry point. Inspect the actual result or changed state.

**P05 · User interaction** — Connect the request to the normal JARVIS surface, with selection, execution and an actionable result. Start from Home, perform the request, navigate away and reopen the result from its source link.

**P06 · Targeted regression** — Make the original difficult case a repeatable test. Fix the cause of any failure and preserve the positive case. Run the supplied edge case and then the successful case. Save the test output and relevant difference.

**P07 · Source evidence** — Attach stable references to the records and versions that produced the result. Explain the evidence in a compact view. Change the underlying source and verify that the existing result retains the original evidence and shows its age.

**P08 · Permission and privacy** — Enforce the relevant scope at the action boundary. Mask restricted details in previews, logs and exports. Revoke a relevant permission before execution. Confirm that the restricted operation is blocked and unrelated work continues.

**P09 · Interrupt and revise** — Provide cancellation or an equivalent way to exit gracefully. Preserve completed work and accept changed inputs where supported. Interrupt the action before completion and verify that a late response cannot overwrite the new state.

**P10 · Persistence** — Save the smallest necessary state and link it to the correct mission and artifact version. Close and reopen the application. Compare the visible result, selected source and saved state before and after.

**P11 · Retry and deduplication** — Use a stable key for repeated events. Make read operations safe to repeat and reconcile uncertain writes before retrying. Deliver the same request twice. Compare the resulting records and confirm that one intended change occurred.

**P12 · Concurrent work** — Test two workers against the same resource. Resolve ownership, revisions and stale writes using existing concurrency primitives. Interleave two updates. Verify no lost edit, duplicate effect or silent overwrite.

**P13 · Missing dependency** — Handle an unavailable integration, unsupported feature or missing input. Preserve the useful local portion of the workflow. Remove one dependency in a test environment. Verify the real blocker and a specific recovery action are visible.

**P14 · Cross-agent use** — Expose the capability through the shared registry where useful. Carry the original scope and output into a second agent’s task. Hand off the result with a restricted input. Verify source links persist and access does not expand.

**P15 · Visual behavior** — Bind progress, completion and failure feedback to actual events. Use a compact layout and a clear action for the result. Delay one operation and simulate a failure. Check that each visible state matches the recorded event.

**P16 · Accessibility** — Provide an equivalent keyboard or text path, focus management and a reduced-motion alternative for the associated surface. Complete the action with a keyboard. Check the accessible status and the route back to the initiating control.

**P17 · Scale and cost** — Measure latency, memory, provider usage and workload size where relevant. Improve the largest demonstrated bottleneck. Compare a small input with a larger representative workload. Record observed metrics and the limiting factor.

**P18 · Recovery and reversal** — Offer a restore path for reversible changes. For irreversible operations preserve exact outcome and reconciliation details. Simulate failure after the first completed step. Recover without losing prior work or repeating a committed action.

**P19 · End-to-end scenario** — Place this capability in a realistic mission with a dependency before it and a useful next action. Check the integrated result. Run from a fresh session with a different project. Follow the final result to the original input and verify the linked outcome.

**P20 · Release proof** — Run the applicable regression suite and document actual capabilities, setup, limitations and the next improvement. Reproduce from a clean development checkout or documented local setup. Save the command, result and evidence path.

