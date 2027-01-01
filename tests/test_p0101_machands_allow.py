"""python3 -m unittest tests.test_p0101_machands_allow   ("allow yourself to control my Mac": core/mac/allow.py, core/tools_macallow.py, jarvis/mac/allow.html, on a PRETEND Mac: no real one ran this)"""
import ctypes, os, pathlib, re, subprocess, sys, tempfile, unittest
from unittest import mock
os.environ.setdefault("OLYMPUS_HOME", tempfile.mkdtemp())
from core import server, store, tools, tools_macallow as A, tools_mac
from core.mac import allow, hands
from tests.test_n0101_mac_jobs import Base
tools.load()
PAGE = pathlib.Path(__file__).resolve().parents[1] / "tools/web_public/jarvis/mac/allow.html"
ASKS = ("can you control my mac", "let jarvis control my mac", "Let JARVIS control my MacBook.", "allow yourself to control my mac", "give yourself access to my mac", "give you permission to control my mac", "i give you permission to control my mac", "allow accessibility", "turn on accessibility for jarvis", "enable accessibility access on my mac",
        "why can't you move my windows", "why can’t you control my mac?", "hey jarvis, can you control my mac please", "are you able to move windows", "how do i let you control my mac", "give jarvis accessibility permission", "i want you to control my laptop")
LOOKS = ("check your permissions", "check your permissions on my mac", "what are you allowed to do on my mac", "what are your permissions", "do you have access to my mac", "are you allowed to control my mac?")
NOT = ("control my spending", "allow notifications", "can you control my lights", "control my mac and my phone", "can you move my windows", "move my windows", "give me access to my mac", "give sara access to my mac", "allow sara to control my mac", "allow myself a day off", "turn on accessibility for the website", "check your mail", "check my permissions slip", "what are you allowed to do", "why can't you find my file",
       "why can't you control my spending", "let jarvis know i am late", "let you go", "turn on do not disturb", "can you control the market", "write a note: allow yourself to control my mac", "allow accessibility audits for the client site")


class Allow(Base):
    keys, screen, mac_os = False, None, ()
    def setUp(self):
        super().setUp(); self.did = []
        for p in (mock.patch.object(allow, "state", lambda: {"keys": self.keys, "screen": self.screen, "program": "python3.13"}), mock.patch.object(allow, "ask", lambda: self.did.append("ask")), mock.patch.object(allow, "pane", lambda w: self.did.append(w) or True), mock.patch.object(allow, "version", lambda: self.mac_os)): p.start(); self.addCleanup(p.stop)
    def plain(self, r): self.assertTrue(r["ok"], r); self.assertNotRegex(r["say"], "[\u2013\u2014!]|\\bsir\\b"); self.assertLessEqual(len(re.findall(r"[.?](?:\s|$)", r["say"])), 2, r["say"]); return r["say"]

    def test_sentences(self):
        for s in ASKS: self.assertEqual(("mac_allow", {}), tools.match(s), s)
        for s in LOOKS: self.assertEqual(("mac_allow_state", {}), tools.match(s), s)
        for s in NOT: self.assertIsNone(A.early_allow(s), s); self.assertNotIn((tools.match(s) or ("",))[0], ("mac_allow", "mac_allow_state"), s)
    def test_not_allowed(self):
        r = self.say("can you control my mac"); say = self.plain(r); self.assertEqual(["ask", "keys"], self.did); self.assertEqual([(f"{tools_mac.BASE}/jarvis/mac/allow.html", "")], self.mac.opened); self.assertIn("switch on python3.13", say); self.assertIn("Accessibility", say); self.assertIn("yours alone", say)
        self.assertNotRegex(say, r"(?i)\bI (?:have |will |can |'ll )?(?:switch|turn|allow|change)"); self.assertIs(False, r["keys"])
    def test_allowed(self):
        self.keys = True; say = self.plain(self.say("let jarvis control my mac")); self.assertEqual([], self.did); self.assertEqual([], self.mac.opened); self.assertEqual("I can press keys, type for you and move windows on this Mac.", say); self.assertEqual(say, self.plain(self.say("check your permissions")))
    def test_unknown(self):
        self.keys = None; say = self.plain(self.say("allow accessibility")); self.assertEqual(["ask", "keys"], self.did); self.assertIn("does not tell me", say); self.assertIsNone(tools.call("mac_allow_state")["keys"]); self.assertIn("does not tell me", self.plain(self.say("check your permissions")))
    def test_settings_does_not_open(self):
        with mock.patch.object(allow, "pane", lambda w: False): self.assertIn("Open System Settings, Privacy & Security", self.plain(self.say("allow accessibility")))
    def test_the_state_only_looks(self):
        r = server.post("run", {"tool": "mac_allow_state", "args": {}, "agent": "jarvis"}); self.plain(r); self.assertEqual((False, None, "python3.13", "Accessibility"), (r["keys"], r["screen"], r["program"], r["list"])); self.assertEqual(([], []), (self.did, self.mac.opened)); self.assertEqual("read", tools.TOOLS["mac_allow_state"]["level"])
    def test_the_button_opens_no_second_page(self): self.plain(server.post("run", {"tool": "mac_allow", "args": {"page": False}, "agent": "jarvis"})); self.assertEqual((["ask", "keys"], []), (self.did, self.mac.opened))
    def test_a_mission_cannot(self):
        r = tools.call("mac_allow", {}, mission=store.put("mission", {"title": "x", "status": "running"})["id"]); self.assertEqual((False, "denied"), (r["ok"], r["kind"])); self.assertEqual(([], []), (self.did, self.mac.opened))
    def test_the_newest_macos(self):
        for v, name in (((15, 8), "Accessibility"), ((26, 2), "Accessibility"), ((27, 0), "Device Control and Data Access"), ((27, 3), "System & App Protection Override"), ((28, 0), "System & App Protection Override")): self.mac_os = v; self.assertEqual(name, allow.place()); self.assertIn(name, self.plain(self.say("allow accessibility")))
        self.assertIn("with the plus", self.say("allow accessibility")["say"]); self.keys = True; self.assertIn("in the apps you picked", self.plain(self.say("allow accessibility")))
    def test_away_from_the_mac(self):
        self.mac.on = False; r = self.say("can you control my mac"); self.assertEqual("not_ready", r["kind"]); self.assertIn("works on your Mac", r["say"]); self.assertEqual(([], []), (self.did, self.mac.opened))


class Apple(unittest.TestCase):
    def ran(self, version=(), code=0):
        L = []; p = mock.patch.object(allow.subprocess, "run", lambda c, **k: L.append(c) or mock.Mock(returncode=code)); p.start(); self.addCleanup(p.stop); q = mock.patch.object(allow, "version", lambda: version); q.start(); self.addCleanup(q.stop); return L
    @unittest.skipIf(sys.platform == "darwin", "this one is about the other computers")
    def test_elsewhere_nothing_is_known_and_nothing_opens(self):
        L = self.ran(); self.assertEqual((None, None), (allow.state()["keys"], allow.state()["screen"])); self.assertTrue(allow.state()["program"]); self.assertIsNone(allow.ask()); self.assertFalse(allow.pane("keys")); self.assertEqual([], L)
    def test_imports_where_there_is_no_ctypes(self):
        code = "import sys; sys.platform='emscripten'; sys.modules['ctypes']=None\nimport importlib.util, types\nfor n in ('core','core.mac','core.tools'): sys.modules[n]=types.ModuleType(n); sys.modules[n].__path__=[]\nsys.modules['core.tools'].Refused=Exception\ns=importlib.util.spec_from_file_location('core.mac.allow', sys.argv[1]); m=importlib.util.module_from_spec(s); s.loader.exec_module(m); d=m.state(); assert d['keys'] is None and d['screen'] is None and m.ask() is None and m.pane('keys') is False"
        r = subprocess.run([sys.executable, "-c", code, allow.__file__], capture_output=True, text=True, timeout=15); self.assertEqual(0, r.returncode, r.stderr)
    def test_a_fault_is_not_known_and_never_an_error(self):
        def broken(n): raise OSError("no such framework")
        for lib in (broken, lambda n: object()):
            with mock.patch.object(allow, "MAC", True), mock.patch.object(allow, "lib", lib): self.assertEqual((None, None), (allow.state()["keys"], allow.state()["screen"])); self.assertIsNone(allow.ask())
    def test_pane_opens_three_places_only(self):
        for v, start in (((26, 1), allow.LINK), ((27, 3), allow.LINK27)):
            L = self.ran(v)
            with mock.patch.object(allow, "MAC", True):
                for w, a in (("keys", "Privacy_Accessibility"), ("apps", "Privacy_Automation"), ("screen", "Privacy_ScreenCapture")): self.assertTrue(allow.pane(w)); self.assertEqual(["/usr/bin/open", start + a], L[-1])
                n = len(L)
                for w in ("", "disk", "https://example.com", "keys ", "Privacy_AllFiles"):
                    with self.assertRaises(tools.Refused): allow.pane(w)
                self.assertEqual(n, len(L))
    def test_settings_that_does_not_open(self):
        self.ran(code=1)
        with mock.patch.object(allow, "MAC", True): self.assertFalse(allow.pane("keys"))


class Page(unittest.TestCase):
    T = PAGE.read_text(encoding="utf-8")
    def test_words_and_look(self):
        seen = re.sub(r"(?s)<(style|script)\b.*?</\1>|<!--.*?-->|<[^>]+>", " ", self.T); self.assertNotRegex(seen, "[\u2013\u2014!]"); self.assertNotRegex(self.T, r"(?i)https?://|//[a-z0-9-]+\.[a-z]|\bgold\b|\u2014"); sizes = [float(x) for x in re.findall(r"font(?:-size)?:[^;}]*?(\d+(?:\.\d+)?)px", self.T)]; self.assertTrue(sizes); self.assertGreaterEqual(min(sizes), 17)
        for w in ("prefers-reduced-motion", ":focus-visible", "Done. I can press keys and move windows now.", "This page belongs to the Mac", "Only you can allow this"): self.assertIn(w, self.T)
    def test_it_asks_only_these_two(self):
        self.assertEqual({"mac_allow", "mac_allow_state"}, set(re.findall(r"run\('(\w+)'", self.T))); self.assertEqual(["/api/run"], re.findall(r"fetch\('([^']+)'", self.T)); self.assertEqual("/jarvis/mac/allow.html", A.PAGE)


del Base
if __name__ == "__main__": unittest.main()
