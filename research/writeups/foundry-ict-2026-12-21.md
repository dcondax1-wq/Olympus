# Foundry ICT lane (2026-12-21): 10 public ICT / smart-money models, 5m and 1m, no tuning

What: Silver Bullet, ICT 2022 model, Judas swing, Power of Three/AMD, London killzone reversal, SMT NQ-ES, CISD, Turtle Soup
(Raschke 20-day and ICT PDH/PDL), NY AM reversal. Rules from the public sources, one parameter set each, written before any run
(research/foundry/ict/PREREG.md, commit 7bd18bf6). 60 variants. $250 risk, costs in.

Result: 0 survivors. Every 1-minute version already fails a 2026 window, so the 2021-25 1-minute data cannot rescue one.
Closest: Power of Three on 5m, green every year 2021-26 (~$265/month at $250 risk, placebo p 0.015 / 0.005, ES 2025 +$5.1k),
but only 1.0-1.8 trades a week and a deflated Sharpe of 0.50 after 60 tries; its 1m and ES versions lose Jul-Oct 2026.
SMT, ICT 2022, Judas lose everywhere. Details and every number: research/foundry/ict/RESULT.md, results.json.

Re-run on the PC's 1m 2021-25: `python -X utf8 tools/nt_hist_1m.py build && python -X utf8 research/foundry/ict/run.py --only1m && python -X utf8 research/foundry/ict/report.py`
