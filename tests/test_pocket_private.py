"""The phone's engine pack goes out with the public site: it holds no lead list, no notes of his, no private file, and it is as new as the code."""
import json, pathlib, subprocess, sys, unittest
ROOT = pathlib.Path(__file__).resolve().parent.parent; sys.path.insert(0, str(ROOT))
from tools import pocket_build as B, site_privacy as P
PACK = ROOT / "tools/web_public/jarvis/pocket/core.zip"; MADE_UP = ("core/adapters/samples/", "agency/os/sample.json", "agency/config.example.json")
PLAIN = {"beauty salon", "cutting edge", "first call", "hair studio", "nail salon", "performance", "starter site", "the agency"}      # plain words that are also somebody's name; agency/categories.py lists the big chains
class Pack(unittest.TestCase):
    def setUp(self): self.z = B.opened(PACK); self.names = [n for n in self.z.namelist() if not n.startswith("tzdata/")]
    def test_nothing_private(self):
        self.assertGreater(len(self.names), 100); self.assertEqual([], [n for n in self.names if not n.startswith(MADE_UP) and not n.endswith(".py") and P.private_file(n, self.z.read(n))]); self.assertEqual([], [n for n in self.names if "/leads/" in n or n.startswith("data/board/")])
    def test_no_lead_names(self):
        def walk(v):
            if isinstance(v, dict): yield from ([v["name"].lower()] if isinstance(v.get("name"), str) and len(v["name"]) > 9 else []); yield from (y for x in v.values() for y in walk(x))
            elif isinstance(v, list): yield from (y for x in v for y in walk(x))
        names = {n for f in (ROOT / "tools/web_public/agency/leads").rglob("*.json") for n in walk(json.loads(f.read_text("utf-8")))}; self.names_n = len(names)
        if not names: self.skipTest("the lead files are not in this checkout")
        t = b"\n".join(self.z.read(n) for n in self.names if not n.startswith(MADE_UP) and n != "agency/categories.py").decode("utf-8", "ignore").lower()
        self.assertEqual([], sorted(n for n in names - PLAIN if n in t))
    def test_no_order_code(self): self.assertEqual([], [n for n in self.names if n.startswith("engine/") and n.split("/")[-1] in ("ninjatrader.py", "live.py", "lit_live.py", "account_b.py")])
    def test_as_new_as_the_code(self): self.assertEqual(0, subprocess.run([sys.executable, "tools/pocket_build.py", "--check"], cwd=ROOT, capture_output=True).returncode)
if __name__ == "__main__": unittest.main()
