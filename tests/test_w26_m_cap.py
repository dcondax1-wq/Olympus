"""Wave 12-26, captain m-cap: every memelab package test in one go (no network)."""
import os
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

if __name__ == "__main__":
    s = unittest.defaultTestLoader.discover(os.path.join(ROOT, "memelab", "tests"), top_level_dir=ROOT)
    sys.exit(0 if unittest.TextTestRunner().run(s).wasSuccessful() else 1)
