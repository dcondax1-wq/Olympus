#!/usr/bin/env python3
"""THE AGENCY BOT in one command (night-1217-agency): find local businesses that need a website, check their sites, score them,
write outreach drafts for the best few and keep the pipeline. Safe to schedule every night. It never sends an email or a text,
never calls anyone and never spends money: every draft waits for the owner's OK (docs/AGENCY_BOT.md).

    python tools/agency_bot.py                  the nightly run (= python -m agency.bot run)
    python tools/agency_bot.py --no-network     offline: the lead files in the repo only
    python tools/agency_bot.py sheet            your private drafts + phones (data/agency_bot/today.html) for the leads the Agency tab shows
    python tools/agency_bot.py status           the pipeline and the next steps
    python tools/agency_bot.py mark <id> sent   record what you did (approved, sent, replied, call, won, lost, skipped, dnc)

(Not tools/agency/run.py on purpose: a tools/agency/ folder would shadow the agency package for every script that puts tools/ on
sys.path.)
"""
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from agency.bot import main  # noqa: E402

if __name__ == "__main__":
    sys.exit(main())
