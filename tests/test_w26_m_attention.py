"""Wave 12-26, lane m-attention: does attention come before price? Runs the package's own tests (no network)."""
import os
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

if __name__ == "__main__":
    s = unittest.defaultTestLoader.loadTestsFromName("memelab.tests.test_attention")
    sys.exit(0 if unittest.TextTestRunner().run(s).wasSuccessful() else 1)
