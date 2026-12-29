# PC data dock (branch `pc-data`)

> **Nothing has arrived (checked 2026-12-26 with `git ls-remote`): branch `pc-data` does not exist on `dcondax1-wq/Olympus`.** So the commands
> below find no day. Why is not proven from here (no push sign-in on the PC is the likely cause; `python -X utf8 -m engine.pc_dock status` on the PC
> says). The repo is public today: whether trades should go to a branch there at all is a question for the lead (`docs/DATA_PIPE.md` says no).

Why: on 2026-12-02 the cloud could not see why the ATLAS funded trade went wrong; it only had the public status post.
Now the PC sends the whole day to the cloud every evening.

| What | Where |
|---|---|
| When | after 17:02 ET on a weekday when every account is flat; from 17:30 ET (CME shut) even when a record still looks open, so a stuck-record day is still sent (manifest `not_flat_at_pack`); catch-up any time outside 01:50-16:00 ET |
| Who runs it | the 5-minute ops task (`engine/ops_checks.tick` -> `engine/pc_dock.maybe_run`), one low-priority child |
| Where it goes | branch `pc-data` of the backup repo the PC updates from (remote `olympus`); one orphan commit, last 30 days |
| What a day holds | trades, orders + fills, NinjaTrader order states, the OIF order log, NinjaTrader's own log (orders / executions), the bot's risk log, filtered server log, Brain / held-back decisions, risk monitors + records still open, 1m / 5m bars |
| Privacy | every account = its lane (lit / atlas / b25k_2 / rapid / blitz; unknown = acct_xxxx), no balances, paths, e-mails, user or computer names, never the phrase; a last check withholds any file that still leaks |
| Public repo | **Nothing is sent while the repo is public** (2026-12-26): asked before every push, no clear answer = no push. The days stay in `logs/pc_dock/days/` (30 days) and go up by themselves after the repo is made private. If the repo is ever made public again, delete branch `pc-data` first |
| Size | each file <= 1.5 MB, a day < 5 MB (noisiest files dropped first, the manifest says what) |

Cloud: `python tools/pc_data.py` (list), `python tools/pc_data.py --day 2026-12-02` (the day), `--file oif.log.gz`, `--grep stop`, `--out DIR`.
PC by hand: `python -X utf8 -m engine.pc_dock run` (now), `... status`. Off: `LE_PCDOCK=0`.
Push needs the PC's saved GitHub sign-in for the backup repo (the same one the auto-update uses); without it the day is still
packed locally in `logs/pc_dock/days/` and `status` shows the error. Tests: `python -X utf8 -m tests.test_pc_dock`.
