# Day plan pre-session refresh (e5-presession 2026-12-02)

Decision: run it in the CLOUD, not on the PC. The PC already posts signed 5m chart bars hourly (01:50-16:10 ET, the whole overnight);
the plan only needs OHLC. So the trading PC gets no new process, schedule or CPU load: it cannot touch the live loop.

Schedule (weekdays, ET):
- 02:12  `python -X utf8 tools/hubs/presession.py --cut london` then `python tools/gh_publish.py`
- 09:27  `python -X utf8 tools/hubs/presession.py --cut ny` then `python tools/gh_publish.py`

Limits: chart posts are hourly, so the NY plan may only see bars to ~08:30-09:10. When the bars do not reach the cut, dayplan.json
says so in `fresh.note` and the headline starts "Not refreshed for ... yet". Bars on another contract than data/NQ_rolls.json's
anchor are left out (after the Dec 10 roll, record the roll first). Test: `python -X utf8 -m tests.test_hubs_presession`.
