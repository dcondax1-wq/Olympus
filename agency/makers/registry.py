"""THE LIST OF SERVICES deliver makes. Titles, order, steps and packages: tools/web_public/agency/ops/services.json.

One line per service: id -> (its own command, or None; our maker). When agency/<module>.py understands --intake, deliver runs that command
(`python -m agency.<module> --intake FILE --out DIR`) and uses our maker only when the module is missing or fails, and says so in the table.
Ads, email and local search use the specialists' builders through agency/makers/specialists.py (Node), with our own page as the cover.
To plug in another lane's tool: put its module name in the first place. Nothing else changes.
"""
from __future__ import annotations

import json
import os

from agency import HERE, ROOT
from agency.makers import papers, specialists, talk, web

FILE = os.path.join(ROOT, "tools", "web_public", "agency", "ops", "services.json")
MAKERS = {
    "proposal": ("proposal", papers.proposal),
    "website": ("build_site", web.website),
    "care": (None, papers.care),
    "seo": (None, specialists.seo),
    "google": (None, web.google),
    "reviews": ("reviews", talk.reviews),
    "calls": (None, talk.calls),
    "social": ("social", talk.social),
    "ads": (None, specialists.ads),
    "email": (None, specialists.email),
    "brand": (None, web.brand),
    "portal": (None, papers.portal),
}
# files another tool makes for the owner: they never stay in a client folder
OWNER_FILES = ("followups.txt", "sales.json", "check.json", "site.json", "report.json", "before_launch.txt")
OWNER_WORDS = ("notes", "followup", "internal", "owner")


def load_services() -> list:
    with open(FILE, encoding="utf-8") as f:
        return json.load(f)["services"]


def module_ready(name) -> bool:
    """True when agency/<name>.py (or its package) knows --intake: read from the source, so a missing or old module costs nothing."""
    for p in (os.path.join(HERE, f"{name}.py"), os.path.join(HERE, str(name), "__main__.py")) if name else ():
        try:
            with open(p, encoding="utf-8") as f:
                if '"--intake"' in f.read().replace("'", '"'):
                    return True
        except OSError:
            continue
    return False
