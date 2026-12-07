# Olympus backlog: how it is kept

## Where it lives

| File | What | Edit by hand? |
|---|---|---|
| `research/backlog/BACKLOG.json` | **The source of truth**: every objective (ASC-001 ...) with its fields | yes (the only one) |
| `research/backlog/BACKLOG.md` | Generated view: counts by area x priority, the P0/P1 table, the touches_live list | no: `python research/backlog/render.py` |
| `research/backlog/QUEUE.md` | The PROPOSED top 20 with helper type and first step (re-written when the lead and owner re-prioritise) | yes, after review |
| `research/backlog/AUDIT.md` | The 2026-12-07 audit the backlog came from (dated; a new audit gets a new dated file) | no (historical) |
| `docs/ASCENSION.md` | The concept map: every `concept` used in the backlog must have a row there | yes |
| `research/backlog/check.py` | Validator (run it before every commit that touches the backlog) | - |

## Fields (one item)

`id` (ASC-NNN, never reused), `slug`, `title`, `area` (quant, trading-intel, ai, fin-infra, data, world, gfx, arch, automation, ux, security,
perf, testing, reliability, innovation), `concept` (a name from docs/ASCENSION.md), `purpose`, `expected_value` (concrete and how it is
measured), `dependencies` (ASC ids only), `external_deps` (free text, e.g. "day-olyperf landed"), `priority` (P0-P3) + `priority_reason`,
`effort` (S / M / L / XL), `requirements` (outline with files), `completion_criteria` (testable), `touches_live`, `needs_owner` +
`owner_ask`, `where` (cloud / site / pc / pc+cloud), `cloud_only`, `status`, and `done` once finished.

Priority meaning: **P0** = a principle is broken today (honesty, security, money truth) or the top business risk lacks a measurement;
**P1** = high value, do soon; **P2** = good, when capacity allows; **P3** = nice to have.

## How an item is picked

1. **Owner-approved priorities first.** The lead reviews QUEUE.md with the owner; approved items get `status: "approved"`.
2. **touches_live items only with the owner's explicit yes** (quote it in the item's `done.evidence` or the live-change record) and a
   red-team before landing; never on a live-money day during 01:50-16:00 ET; the PC takes code only through the update gate when flat.
3. **Strategy or trading-rule items** follow `.claude/skills/strategy-test` (pre-registered, costs in, both 2026 halves + 2021-25,
   untouched out-of-sample data); the item's result goes to `docs/TESTED_AND_REJECTED.md` when it fails.
4. Dependencies must be done (or explicitly folded into the same helper job, as QUEUE.md notes).
5. Usage rules (owner 2026-11-15): at most 2-3 helpers at once; cheaper models for mechanical items (the queue names a helper type).
6. Helpers never edit lead-only files (`sw.js`, `tools/build_web_dashboard.py`, `jarvis/apps.js`, the `olympus.js` APPS table,
   `gate-catalog.js` wiring); they write a LEAD_WIRES.md instead.

## How an item is marked done

Set, in BACKLOG.json:

```json
"status": "done",
"done": {"commit": "<sha on pc>", "date": "YYYY-MM-DD", "evidence": "<test name / report path / live URL that proves the completion_criteria>"}
```

Then `python research/backlog/render.py` and `python research/backlog/check.py --git` (fails when the commit does not exist).
`in_progress` while a helper works on it (add the branch name in `done.evidence` later); `dropped` with a one-line reason in
`priority_reason` when the owner or evidence says no. Never delete an item; ids are never reused.

## How a new item is added

1. **Dedupe first:** search `BACKLOG.json` (titles, slugs, purposes) and `docs/TESTED_AND_REJECTED.md` (+ `research/findings/LEDGER.md`).
   A rejected trading idea comes back only with a written **new angle** in `purpose` ("why this is not the 12-02 regime filter: ...").
2. Take the next free id (highest ASC number + 1); fill every field; `completion_criteria` must be checkable by a test, a file or a URL.
3. Use an existing concept, or add a row to `docs/ASCENSION.md` (real function, inputs, outputs, evidence, metric) in the same commit.
4. Mark `touches_live: true` for anything that changes strategies, sizing, account configs, execution, the update policy or a control
   path to the live bot; such items always have `needs_owner: true` with the exact yes/no in `owner_ask`.
5. `cloud_only: true` only when the item needs nothing from the owner, touches nothing live, and runs in the cloud or on the site files.
6. Run `python research/backlog/check.py` (>= 200 items, unique ids / slugs / titles, required fields, enums, dependencies exist and have
   no cycles, concepts defined) and `python research/backlog/render.py`; commit the JSON and the regenerated BACKLOG.md together.
