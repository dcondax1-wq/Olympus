"""Deep Field, the engine: hypotheses -> experiments -> Strategy DNA -> The Skeptic -> memory. Paper research only."""
import os
import sys

NAME = "Deep Field"                       # what people read
PKG = __name__.split(".")[0]              # what the folders are called: the package, its docs and its page folder share this name
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
_R = os.path.join(ROOT, "research")
if _R not in sys.path:
    sys.path.insert(0, _R)          # the repo root has research.py, so the kit is imported as `kit`

MEMORY = os.environ.get("DEEPFIELD_MEMORY") or os.path.join(ROOT, PKG, "memory")
OUT = os.environ.get("DEEPFIELD_OUT") or os.path.join(ROOT, "tools", "web_public", PKG, "data")

# The three stretches of history. SEARCH is where ideas are found and evolved, CONFIRM is where they are checked once,
# HOLDOUT is sealed: one look a family line (Memory.open_look refuses a second), only after The Skeptic has let it through, every look logged.
SEARCH = ("2021-10-18", "2024-12-31")
CONFIRM = ("2025-01-01", "2026-06-30")
HOLDOUT = ("2026-07-01", "2099-12-31")

FORWARD = "2026-12-26"      # rules that held in the sealed months are frozen and watched on new sessions from here on
