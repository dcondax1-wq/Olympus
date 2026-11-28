---
title: NQ order flow lane A: full-year out-of-sample check (did not run)
family: lit
date: 2026-11-28
status: pending - no new tick days reached the cloud
summary: WATCH (not run). The year of new tick days never reached the cloud (the PC answered neither ask), so lane A has no out-of-sample score yet; the in-sample rerun is +$2,931 at 1 micro over 43 days, and under the $50-a-trade cap only 16 of 39 trades fit, which passes no Builder eval. For you: nothing to decide; lane A stays paper, and any eval use would need a bigger cap after the forward gate.
---

# NQ order flow lane A: full-year out-of-sample check (did not run)

Full write-up: research/orderflow/oos/RESULT.md. Re-run when days arrive: python -X utf8 tools/of_backfill.py --wait 25 then python -X utf8 research/orderflow/oos/run.py. The dashboard keeps saying 'pending' on purpose (result.json is not written).
