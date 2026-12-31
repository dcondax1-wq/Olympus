"""The Mac by voice (core/tools_macvoice.py, core/mac/word.py) on a pretend Mac: his sentence through the real door, and what the Mac was told to do.
A real Mac did not run this: the scripts are checked for valid JavaScript with node, word.swift only for its shape (swiftc is not here).
    python3 -m unittest tests.test_core_macvoice"""
import json, re, shutil, subprocess, time, unittest
from unittest import mock
from tests import pretend_mac
from tests.catalog.kit import Case, ROOT, ai, run, say, yes
from core import store, tools, tools_mac, tools_macvoice as v
from core.mac import ears, hands, word


class Hands(Case):
    def setUp(self): super().setUp(); self.mac = pretend_mac.on(self); store.meta("typing", None); v._his.update(text="", at=0)
    def box(self, app): return next((w["x"], w["y"], w["w"], w["h"]) for w in self.mac.L if w["app"] == app)
    LEFT, RIGHT, FULL = (0, 25, 720, 850), (720, 25, 720, 850), (0, 25, 1440, 850)

    def test_two_apps_side_by_side(self):
        for t in ("Put Safari and Notes side by side", "Safari on the left and Notes on the right", "show Safari next to Notes side by side"):
            for w in self.mac.L: w.update(x=9, y=99, w=300, h=300)
            self.ok(say(t), "Safari on the left", "Notes on the right"); self.assertEqual((self.LEFT, self.RIGHT), (self.box("Safari"), self.box("Notes")), t)
        self.assertFalse(next(w for w in self.mac.L if w["app"] == "Notes")["min"])
    def test_an_app_that_is_closed_is_opened_first(self): self.ok(say("Put Safari and Numbers side by side"), "Numbers on the right"); self.assertEqual(self.RIGHT, self.box("Numbers")); self.assertIn(("/Applications/Numbers.app", "Numbers"), self.mac.opened)
    def test_the_same_window_twice(self): r = say("Put Safari and Safari side by side"); self.assertFalse(r["ok"]); self.assertIn("two different", r["say"])
    def test_an_unknown_app_is_said(self): r = say("Put Safari and Zebra side by side"); self.assertFalse(r["ok"]); self.assertIn("no app called Zebra", r["say"])
    def test_these_two(self): self.ok(say("side by side"), "on the left"); self.assertEqual((self.LEFT, self.RIGHT), (self.box("Pages"), self.box("Safari")))
    def test_halves_and_full(self):
        self.ok(say("Put Safari on the left"), "left half"); self.assertEqual(self.LEFT, self.box("Safari")); self.ok(say("Move Safari to the right half"), "right"); self.assertEqual(self.RIGHT, self.box("Safari"))
        self.ok(say("Make this window full screen"), "fills the screen"); self.assertTrue(any((w["x"], w["y"], w["w"], w["h"]) == self.FULL for w in self.mac.L)); self.ok(say("maximize this window")); self.ok(say("make Pages full screen")); self.assertEqual(self.FULL, self.box("Pages"))
    def test_down_and_back(self):
        self.ok(say("Minimize this window"), "Garden proposal is down"); self.assertTrue(self.mac.L[0]["min"]); self.ok(say("Put my windows back")); self.assertFalse(self.mac.L[0]["min"])
        self.ok(say("Hide Safari"), "down"); self.ok(say("Hide everything")); self.assertTrue(all(w["min"] for w in self.mac.L)); self.ok(say("Show the desktop"), "already")
    def test_dim(self): self.ok(say("Dim the screen"), "Darker"); self.assertEqual([(None, -3)], self.mac.bright)

    def test_type(self):
        self.ok(say("Type hello there"), "Typed in Pages", "Return is yours"); self.ok(say("type see you at five in Safari"), "Typed in Safari"); self.assertEqual([("Pages", "hello there"), ("Safari", "see you at 5")], self.mac.typed)
        self.ok(say("type rock and roll")); self.assertEqual(("Pages", "rock and roll"), self.mac.typed[-1])
    def test_type_what_i_say(self):
        self.ok(say("Type what I say"), "Go on", "Pages"); self.ok(say("dear Maya")); self.ok(say("open the garden plan")); self.assertEqual([("Pages", "dear Maya "), ("Pages", "open the garden plan ")], self.mac.typed); self.assertEqual([], self.mac.opened)
        self.ok(say("stop typing"), "stopped"); n = len(self.mac.typed); say("What time is it?"); self.assertEqual(n, len(self.mac.typed)); say("Type what I say in Pages"); self.ok(say("stop"), "stopped")
        say("Type what I say"); t = time.time() + 130
        with mock.patch("time.time", lambda: t): say("What time is it?")
        self.assertEqual(n, len(self.mac.typed))
    def test_where_it_never_types(self):
        for app, title in (("Terminal", "zsh"), ("Safari", "TradingView chart"), ("Safari", "Sign in"), ("1Password", "Vault"), ("Safari", "My bank")):
            self.mac.L = [dict(self.mac.L[0], app=app, title=title)]; r = say("type hello there"); self.assertFalse(r["ok"], app); self.assertIn("your hands", r["say"])
        self.mac.L = [dict(self.mac.L[0], app="Pages", title="Letter")]
        for f, w in (("secure", "password field"), ("nofield", "Click into the text"), ("moved", "stopped")): self.mac.field = f; r = say("type hello there"); self.assertFalse(r["ok"]); self.assertIn(w, r["say"])
        self.mac.L = [dict(self.mac.L[0], app="Safari", title="JARVIS")]; r = say("type hello there"); self.assertIn("Which app", r["say"]); self.assertEqual([], self.mac.typed)
    def test_only_his_own_words_are_typed(self):
        r = run("type_text", text="send the money"); self.assertFalse(r["ok"]); self.assertIn("only the words you say", r["say"]); v.early_type("type hello"); r = tools.call("type_text", {"text": "hello"}, mission="mission_x"); self.assertFalse(r["ok"]); self.assertEqual([], self.mac.typed)
        self.assertNotIn("keyCode", hands.TYPE); self.assertNotIn("\\n", hands.TYPE.split("S.keystroke")[1])

    def test_desks(self):
        r = self.ok(say("Set up my trading desk"), "up for trading", "Trading stays off", "save this workspace as trading"); self.assertIn("/nq/", self.mac.opened[0][0])
        self.ok(say("Save this workspace as trading")); self.mac.L[0].update(x=5, y=5, w=200, h=200); self.mac.opened.clear(); self.ok(say("Set up my trading desk")); self.assertNotEqual(200, self.mac.L[0]["w"]); self.assertFalse(any("/nq/" in o[0] for o in self.mac.opened))
        self.ok(say("Set up for work"), "Notes", "work")
    def test_the_house(self):
        r = say("Lights off"); self.assertFalse(r["ok"]); self.assertIn("Control Home", r["say"]); self.assertIn("exactly Lights Off", r["say"]); self.assertEqual([], self.mac.ran)
        self.mac.cuts = {"Lights Off", "Bedroom Lights On", "Lights To", "Movie Night", "Morning Coffee"}
        for t, w in (("Turn off the lights", "Lights Off"), ("lights off", "Lights Off"), ("turn on the bedroom lights", "Bedroom Lights On"), ("lights to 30", ("Lights To", "30")), ("movie night", "Movie Night"), ("run the shortcut morning coffee", "Morning Coffee")): self.ok(say(t), "ran"); self.assertEqual(w, self.mac.ran[-1], t)
        for t in ("run the shortcut start bot", "run the shortcut unlock the door", "run my pay rent shortcut"): n = len(self.mac.ran); r = say(t); self.assertFalse(r["ok"], t); self.assertEqual(n, len(self.mac.ran))
    def test_the_names_are_the_phones_names(self):
        if not shutil.which("node"): self.skipTest("no node")
        L = ["lights off", "turn on the kitchen lights", "lights to 30", "dim the lights", "thermostat to 70", "movie night", "bedtime", "i am home", "im leaving", "turn off the lights in the office", "game night"]
        js = f"import({json.dumps((ROOT / 'tools/web_public/jarvis/anywhere-house.js').as_uri())}).then((h)=>console.log(JSON.stringify({json.dumps(L)}.map((t)=>{{const c=h.parse(t,{{}});return [c.name,String(c.input||'')]}}))))"
        out = json.loads(subprocess.run(["node", "--input-type=module", "-e", js], capture_output=True, text=True, timeout=30, check=True).stdout); self.assertEqual(out, [list(v.house(t)[:2]) for t in L])

    def test_lines_that_are_something_else(self):
        for t in ("What type of contract is this?", "Type up the notes from the call", "Hide the task about Maya", "Put milk on the shopping list", "What is on my left?", "Set up a call with Maya", "Lights are expensive this month", "Show me the desk report", "Minimize my risk per trade", "Minimize my risk", "Hide the balance", "Open the garden plan", "Prepare for the call"):
            m = tools.match(t); self.assertFalse(m and tools.TOOLS[m[0]]["fn"].__module__ == "core.tools_macvoice", (t, m))
    def test_not_on_a_mac(self): self.mac.on = False; self.assertIsNone(v.early_type("type hello")); self.assertIsNone(v.early_house("lights off"))


class HeyJarvis(Case):
    def setUp(self):
        super().setUp(); self.mac = pretend_mac.on(self); self.notes = []; word.STATE.update(on=False, why="", heard=0); word._last["t"] = -99
        for q in (mock.patch.object(tools_mac, "notify", lambda a, b: self.notes.append(b)), mock.patch.object(ears, "aloud", lambda t: ""), mock.patch.object(ears, "wake", lambda: self.notes.append("woke") or "woke")): q.start(); self.addCleanup(q.stop)
    def test_words_after_the_name_are_done(self): word.heard("what time is it"); self.assertRegex(self.notes[0], r"\d"); word.heard(""); word.heard(""); self.assertEqual(1, self.notes.count("woke"))
    def test_a_voice_in_the_room_is_not_a_yes(self):
        with mock.patch.dict(tools.TOOLS["claps_on"], ready=lambda: True): self.assertEqual("waiting", tools.call("claps_on", {})["kind"])
        for t in ("yes", "Yes, do it", "okay", "go ahead", "Jarvis yes", "yep that is right", "confirm"): self.assertIn("tap", word.heard(t), t)
        self.assertFalse([a for a in store.find("approval") if a["status"] == "yes"])
    def test_off_until_yes_and_the_stop_closes_it(self):
        self.assertIsNone(store.meta("word"))
        with mock.patch.object(word, "ready", lambda: True), mock.patch.dict(tools.TOOLS["word_on"], ready=lambda: True), mock.patch.object(word, "tend", lambda: None): r = say("Listen for hey Jarvis"); self.assertEqual("waiting", r["kind"]); self.assertIsNone(store.meta("word")); self.assertTrue(yes(r)["ok"]); self.assertTrue(store.meta("word"))
        opened = []
        def sound(stop, part): opened.append(part["name"]); yield b"what time is it"; stop.wait(5)
        with mock.patch.object(ears, "mac_sound", sound), mock.patch.object(tools_mac, "MAC", True):
            word.tend(); t = time.time()
            while not self.notes and time.time() - t < 5: time.sleep(.02)
            self.assertTrue(word.STATE["on"]); self.assertEqual(["Olympus Ear"], opened); self.assertTrue(self.notes); store.meta("stop", True); word.tend(); self.assertFalse(word._thread.is_alive()); store.meta("stop", None); store.meta("word", None)
    def test_no_on_device_speech_is_said_and_it_stays_off(self):
        store.meta("word", True)
        def sound(stop, part): raise tools.Refused("ondevice"); yield
        with mock.patch.object(ears, "mac_sound", sound): word.loop(word.threading.Event())
        self.assertIsNone(store.meta("word")); self.assertIn("Dictation", self.notes[0]); self.assertIn("do not send your voice", self.notes[0])
    def test_the_claps_app_is_untouched(self): self.assertEqual("Olympus Helper.app", ears.app().name); self.assertEqual("Olympus Ear.app", ears.app(word.PART).name); self.assertNotEqual(word.PART["bundle"], ears.BUNDLE)


class Scripts(unittest.TestCase):
    def test_every_script_for_the_mac_is_valid_javascript(self):
        if not shutil.which("node"): self.skipTest("no node")
        L = [k for k in dir(hands) if k.isupper() and isinstance(getattr(hands, k), str) and "function run" in getattr(hands, k)]; self.assertIn("TYPE", L)
        r = subprocess.run(["node", "-e", "for(const [n,s] of JSON.parse(process.argv[1])){try{new Function(s)}catch(e){console.log(n,e.message)}}", json.dumps([(k, getattr(hands, k)) for k in L])], capture_output=True, text=True, timeout=30); self.assertEqual(("", ""), (r.stdout, r.stderr))
    def test_the_type_script_on_a_pretend_system(self):
        if not shutil.which("node"): self.skipTest("no node")
        js = """const typed=[];let role='AXTextArea',sub='',frontName='Pages';const attr=(v)=>({value:()=>v});const el={attributes:{byName:(n)=>attr(n==='AXRole'?role:sub)}};
const proc={attributes:{byName:()=>attr(el)},name:()=>frontName};const P=()=>0;P.byName=()=>proc;P.whose=()=>[proc];globalThis.Application=()=>({applicationProcesses:P,keystroke:(t)=>typed.push(t)});globalThis.delay=()=>{};
const run=new Function(process.argv[1]+';return run')();const go=(t)=>JSON.parse(run([JSON.stringify({app:'Pages',text:t})]));const out=[go('x'.repeat(90)),typed.join('').length];typed.length=0;sub='AXSecureTextField';out.push(go('a'));sub='';role='AXButton';out.push(go('a'));role='AXTextField';frontName='Mail';out.push(go('a'),typed.length);console.log(JSON.stringify(out))"""
        r = subprocess.run(["node", "-e", js, hands.TYPE], capture_output=True, text=True, timeout=30); self.assertEqual(["ok", 90, "secure", "nofield", "moved", 0], json.loads(r.stdout or "null"), r.stderr)
    def test_the_word_app_keeps_its_promises(self):
        s = (ROOT / "core/mac/word.swift").read_text(); code = re.sub(r'"(?:\\.|[^"\\])*"|//[^\n]*', "", s); [self.assertEqual(code.count(a), code.count(b), a) for a, b in ("{}", "()", "[]")]
        self.assertIn("requiresOnDeviceRecognition = true", s); self.assertIn("supportsOnDeviceRecognition", s); self.assertIn("NSStatusBar", s); self.assertNotIn("http", s.lower().replace("https", "")); self.assertEqual(2, s.count('send("')); self.assertIn("NSSpeechRecognitionUsageDescription", word.PART["why"])


if __name__ == "__main__": unittest.main()
