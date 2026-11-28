---
title: NQ order flow lane A: the Monday previous-day fix
family: lit
date: 2026-11-27
status: finding - bug fixed, lane A still unproven paper
summary: WATCH (paper only). After fixing the Monday bug (7 of 9 Mondays had no prior-day high/low), lane A's first-of-day book over 43 trading days at 1 micro is +$2,931 (51% won, max DD $542), down from +$3,223 before the fix; the later-in-day trades lose (-$561). For you: the honest lane A number is the lower one; it is still positive but unproven until the forward paper gate (30 trades) says so.
---

# NQ order flow lane A: the Monday previous-day fix

Paper research only. Full write-up: research/orderflow/monfix/RESULT.md. The previous day is now the last file with regular-session bars; Sunday Globex files only extend the overnight range. Re-run: python -X utf8 research/orderflow/monfix/run.py.
