"""python3 -m unittest tests.test_core_install   an installed copy = exactly what core/mac/fetch.py loads: does everything work there, without the rest of the repo and without a network?"""
import json, os, pathlib, shutil, subprocess, sys, tempfile, unittest, urllib.parse
from unittest import mock
from core.mac import check, fetch

ROOT = pathlib.Path(__file__).resolve().parent.parent
def repo():
    """what GitHub would have: tracked files, and new ones that are not ignored"""
    names = subprocess.run(["git", "-C", str(ROOT), "ls-files", "-co", "--exclude-standard", "--", *fetch.FOLDERS, "agency", "research/lit", "research/lab", "research/missedledger", "research/kalshi_cloud", "engine", "kalshilab/ledger", "data/board", "docs/omega", "tools/*.py", "tools/web_public/*.json", "tools/web_public/*.woff2", "*.json"], capture_output=True, text=True, check=True).stdout.splitlines()
    return {n: (ROOT / n).read_bytes() for n in names if (ROOT / n).is_file()}
def github(files, url):
    """the three things fetch.py asks GitHub for -> bytes, None when it is not there"""
    p = urllib.parse.unquote(urllib.parse.urlparse(url).path)
    if "/commits/" in p: return json.dumps({"sha": "a" * 40}).encode()
    if "/git/trees/" not in p: return files.get(p.split("/", 4)[4])
    d = p.split(":", 1)[1] + "/"; return json.dumps({"tree": [{"path": k[len(d):], "type": "blob", "mode": "100644", "sha": fetch.blob(v)} for k, v in files.items() if k.startswith(d)]}).encode()


RUN = """
import json, socket, sys
def no(*a, **k): raise OSError("no network in this test")
socket.create_connection = no; socket.socket.connect = no
from core import server, tools
tools.load(); out = {n: tools.call(n) for n in json.loads(sys.argv[1])}
print(json.dumps({"broken": tools.BROKEN, "bad": {n: r["say"] for n, r in out.items() if not r["ok"]}, "sim": tools.call("simulate", {"about": "simulate the 50K eval with 45% wins"})["ok"],
    "setup": {t["name"]: t["why"] for t in tools.listing("") if t.get("group") in ("Markets and money", "Agency") and t["state"] != "ready"}, "page": server.page("trading/trades.json")[0]}))
"""
class Installed(unittest.TestCase):
    def test_everything_works_from_what_is_installed(self):
        files = repo(); d = tempfile.TemporaryDirectory(ignore_cleanup_errors=True); self.addCleanup(d.cleanup); h = pathlib.Path(d.name)
        with mock.patch.object(fetch, "get", lambda url, tries=4: github(files, url)), mock.patch("builtins.print"): fetch.main(h)
        r = subprocess.run([sys.executable, "-W", "ignore", "-X", "utf8", "-c", RUN, json.dumps(list(check.REPORTS))], cwd=h / "app", env={**os.environ, "OLYMPUS_HOME": str(h), "PYTHONPATH": ""}, capture_output=True, text=True, encoding="utf-8", timeout=100); self.assertEqual("", r.stderr[-1500:] if r.returncode else ""); r = json.loads(r.stdout.splitlines()[-1])
        self.assertEqual(({}, {}, True, 200), (r["broken"], r["bad"], r["sim"], r["page"])); self.assertLessEqual(set(r["setup"]), {"friday_replay"}, r["setup"])
        (h / "app/tests").mkdir()                                       # EDITH's own tests, run inside the installed copy: her pages need fonts and price lists from all over the repo
        for n in ("edith", "studio"):
            shutil.copy(ROOT / f"tests/test_core_{n}.py", h / "app/tests"); r = subprocess.run([sys.executable, "-W", "ignore", "-X", "utf8", "-m", "unittest", f"tests.test_core_{n}"], cwd=h / "app", env={**os.environ, "OLYMPUS_HOME": str(h / n), "PYTHONPATH": ""}, capture_output=True, text=True, encoding="utf-8", timeout=100); self.assertEqual(0, r.returncode, r.stderr[-3000:])
    def test_every_name_in_a_list_is_a_real_file(self):
        for n in [*ROOT.glob("*/NEEDS.txt"), *ROOT.glob("agency/os/NEEDS.txt")]:
            for l in n.read_text().split("\n"):
                if (l := l.split("#")[0].strip()): self.assertTrue((ROOT / l).exists(), f"{n}: {l}")


if __name__ == "__main__": unittest.main()
