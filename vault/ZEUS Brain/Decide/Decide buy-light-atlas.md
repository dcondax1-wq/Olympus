---
tags:
  - zeus/decide
  - decide/open
type: "decide"
id: "buy-light-atlas"
status: "open"
added: "2026-12-26"
recommend: "yes"
---

# Decide: The 'stop buying evals' light: let it look at ATLAS's paper trades instead of LIT's?

> [!question] OPEN · no $ estimate
> Answer it on the Decide card (Business app): YES / NO / LATER.

|  |  |
|---|---|
| Status | open |
| Added | 2026-12-26 |
| Claude recommends | yes |
| Changes | YES = Claude changes one light (engine/buy_gate.py). No eval is bought: that stays your own click. |

## Why

LIT stays off, so a light that waits for LIT can stay red for ever. ATLAS is the only strategy that would trade.

## Impact

$0: only a light on a page. It buys nothing and changes no trade.

## Risk

None for the accounts. A green light is not proof that a new eval pays.

## Why Claude recommends that

Claude's pick: yes. The light should watch the strategy that trades.

## Links

- Strategy: [[Zlarior (LIT)]]
- Strategy: [[ATLAS]]
- Account: [[Account ATLAS]]
- [[ZEUS Decisions]] · [[ZEUS Home]]
