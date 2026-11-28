---
tags:
  - zeus/research
  - family/money
  - verdict/finding
type: "research"
date: "2026-11-27"
status: "finding - fix on branch day-moneyaudit-bot, red team next; nothing live changed"
source: "research/writeups/money-audit-2026-11-27.md"
aliases:
  - "Missed-money audit"
---

# Missed-money audit

> [!info] Verdict: finding
> finding - fix on branch day-moneyaudit-bot, red team next; nothing live changed

**Full title:** Missed-money audit: every bot lane on every account, Oct 19 - Nov 27 2026

## Summary

WATCH (bugs found and fixed on a branch, landing pending). Since Oct 19 the bots left -$2,316 on the table (mostly ATLAS 25K Oct 27 -$1,657, and -$302 each on ATLAS funded and the 25K #2 on Nov 27), while the misses also dodged +$1,997 of losers. For you: the Nov 27 miss was a torn-state hold that never cleared; the fix and a missed-trade alarm are on branch day-moneyaudit-bot (red team next), so until it lands on the PC a restart can repeat it.

## Links

- Family: [[Family money]]
- Day: [[Day 2026-11-27]]
- Source: `research/writeups/money-audit-2026-11-27.md`
- Back to [[ZEUS Home]]
