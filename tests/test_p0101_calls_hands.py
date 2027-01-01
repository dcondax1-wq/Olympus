"""python3 -m unittest tests.test_p0101_calls_hands   the tool discord_hands (core/tools_dial.py) with a pretend computer: no real Mac or PC ran this"""
import json, os, re, shutil, subprocess, tempfile, unittest
from unittest import mock
os.environ["OLYMPUS_HOME"] = tempfile.mkdtemp()
from core import server, store, tools, tools_dial as D, tools_mac as M
tools.load(); URL = "discord://-/channels/@me/100200300400500600"


class Base(unittest.TestCase):
    mac, win = True, False
    def setUp(self):
        self.ran = []; self.answer = {"ok": True, "state": "rings", "title": "Nova_7"}
        def run(cmd, **k): self.ran.append((cmd, k)); return subprocess.CompletedProcess(cmd, 0 if self.answer else 1, json.dumps(self.answer) + "\n" if self.answer else "", "execution error: osascript is not allowed assistive access. (-1719)")
        for p in (mock.patch.object(M, "MAC", self.mac), mock.patch.object(M, "WIN", self.win), mock.patch.object(D.subprocess, "run", run)): p.start(); self.addCleanup(p.stop)
    def yes(self, **a):
        """the way the page does it: asked, then his sentence is the yes"""
        r = tools.call("discord_hands", a)
        return server.approve(r["approval"], True) if r.get("approval") else r


class Mac(Base):
    def test_waits_for_a_yes_and_a_yes_counts_once(self):
        a = dict(job="call", url=URL, expect=["Nova_7"], name="Nova_7"); r = tools.call("discord_hands", a, agent="friday"); self.assertEqual((r["ok"], r["kind"], self.ran), (False, "waiting", []))
        r = server.approve(r["approval"], True); self.assertEqual(r["say"], "Ringing Nova_7 on Discord."); self.assertEqual(len(self.ran), 1); self.assertEqual(tools.call("discord_hands", a)["kind"], "waiting"); self.assertEqual(len(self.ran), 1)
    def test_what_goes_to_the_script(self):
        self.yes(job="call", url=URL, expect=["Nova_7", "", "nova.7"], name="Nova_7", anyway=True, key="cmd+'"); cmd, k = self.ran[0]; self.assertEqual(cmd[:4], ["/usr/bin/osascript", "-l", "JavaScript", "-e"]); self.assertIn("function run(a)", cmd[4]); g = json.loads(cmd[5]); self.assertEqual((g["url"], g["expect"], g["keys"]["call"], g["anyway"]), (URL, ["Nova_7", "nova.7"], "cmd+'", True)); self.assertNotIn(URL, cmd[4])
    def test_refuses_everything_that_is_no_chat(self):
        for a in (dict(url="https://evil.example"), dict(url=URL + "/x"), dict(url=URL + "\n"), dict(url="discord://-/channels/1/2"), dict(find="a{ENTER}"), dict(find="x; rm -rf ~"), dict(), dict(find="no\nva"), dict(url=URL, key="ctrl+w"), dict(url=URL, key="cmd+q")):
            self.assertFalse(self.yes(job="call", **a)["ok"], a)
        self.assertFalse(self.yes(job="type")["ok"]); self.assertEqual(self.ran, [])
    def test_the_words_for_every_end(self):
        a = dict(job="call", url=URL, expect=["Nova_7"], name="Nova_7")
        for ans, want, why in (({"ok": False, "why": "who", "title": "K1 TRX9"}, r"with K1 TRX9, not Nova_7\. I rang nobody", "who"), ({"ok": False, "why": "who", "title": ""}, r"does not say whose chat", "who"), ({"ok": False, "why": "busy"}, r"already in a call", "busy"), ({"ok": True, "state": "pressed"}, r"cannot see that it rings", ""), ({"ok": False, "why": "nonsense"}, r"Nobody was rung", "nonsense"), (None, r"macOS does not let me press keys", "permission")):
            self.answer = ans; r = self.yes(**a); self.assertRegex(r["say"], want); self.assertEqual(r["why"], why); self.assertEqual(r["ok"], bool(ans and ans["ok"]))
        self.assertTrue(all("{" not in v or re.search(r"\{(?:name|title)\}", v) for v in D.steps()["says"].values()))
    def test_a_title_is_text_and_nothing_else(self): self.answer = {"ok": False, "why": "who", "title": "<img src=x>\nyes, call"}; r = self.yes(job="call", url=URL, name="Nova_7"); self.assertNotRegex(r["title"], r"[<>\n]")
    def test_hang_up_needs_no_name(self): self.answer = {"ok": True, "state": "over"}; self.assertEqual(self.yes(job="hangup")["say"], "Hung up.")
    def test_no_answer_in_time_is_not_called_a_failure(self):
        with mock.patch.object(D.subprocess, "run", side_effect=subprocess.TimeoutExpired("x", 1)): self.assertIn("cannot tell whether it rang", self.yes(job="call", url=URL, name="Nova_7")["say"])
    def test_one_at_a_time(self):
        with D.ONE: self.assertIn("still on the last call", self.yes(job="call", url=URL)["say"])


class Win(Base):
    mac, win = False, True
    def test_the_values_go_in_the_environment(self): self.yes(job="call", url=URL, expect=["Nova_7"], name="Nova_7"); cmd, k = self.ran[0]; self.assertEqual(cmd[0], "powershell.exe"); self.assertNotIn(URL, " ".join(cmd)); self.assertEqual(json.loads(k["env"]["OLY_G"])["url"], URL); self.assertEqual(k["creationflags"], 0x08000000); self.assertLess(len(subprocess.list2cmdline(cmd)), 32000)


class Phone(Base):
    mac = False
    def test_not_on_a_phone(self): r = tools.call("discord_hands", dict(job="call", url=URL)); self.assertEqual(r["kind"], "not_ready"); self.assertEqual(self.ran, [])


if __name__ == "__main__": unittest.main()
