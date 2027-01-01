"""python3 -m unittest tests.test_p0101_machands_jobs   (core/tools_machands.py by his plain sentences on a PRETEND Mac: no real one ran this, nobody is rung)"""
import json, pathlib, re, subprocess, time, unittest, urllib.parse
from unittest import mock
from core import brain, context, server, store, tools, tools_machands as H
from core.mac import hands
from tests import test_n0101_mac_jobs as N
tools.load()
STEPS = {"script": "S", "keys": {"call": "ctrl+'", "mute": "cmd+shift+m", "answer": "cmd+enter"}, "buttons": {"call": ["Start Voice Call"], "hangup": ["Disconnect"]}, "wait": {"rings": 1}, "says": {"rings": "Ringing {name} on Discord.", "pressed": "I pressed call in your chat with {name}, but I cannot see that it rings. Look at Discord.", "over": "Hung up.", "who": "The chat that opened is with {title}, not {name}. I rang nobody. Is {title} the right one?", "busy": "Discord is already in a call. Say hang up first.", "nobutton": "I could not find that button in Discord. Press it there.", "front": "Something else jumped in front of Discord, so I pressed nothing. Say it again.", "failed": "Discord did not do that. Nobody was rung."}}
MORE = {"Discord": "/Applications/Discord.app", "FaceTime": "/System/Applications/FaceTime.app", "Messages": "/System/Applications/Messages.app", "Music": "/System/Applications/Music.app", "Google Chrome": "/Applications/Google Chrome.app", "NinjaTrader": "/Applications/NinjaTrader.app"}


class Mac(N.Mac):
    """a pretend Discord inside: `shows` = whose chat opens"""
    def __init__(self): super().__init__(); self.A.update(MORE); self.asks, self.keys, self.went, self.sound, self.book, self.kept, self.clip = [], [], [], set(), [], [], ""; self.shows, self.broken, self.moved = None, "", False
    def top(self): w = next((w for w in self.L if w["front"]), self.L[0]); return {"app": w["app"], "title": w["title"]}
    def press(self, app, *L, front=False): self.keys += L; return "moved" if self.moved else "ok"
    def reach(self, url):
        if not any(re.fullmatch(r, url) for r in hands.LINKS.values()): raise tools.Refused("no link", "denied")
        self.went.append(url); return True
    def sounding(self, app): return app in self.sound
    def discord(self, script, g):
        self.asks.append(g); j = g["job"]; self.P.append(dict(pid=990, cpu=1.0, mb=300, since=9, name="Discord", path="/Applications/Discord.app/Contents/MacOS/Discord")); plain = lambda s: re.sub(r"[^a-z0-9]", "", s.lower())
        if self.broken: return {"ok": False, "why": self.broken}
        if j in ("mute", "deafen", "answer", "decline"): return {"ok": True, "state": "pressed"}
        if j == "hangup": self.sound.discard("Discord"); return {"ok": True, "state": "over"}
        t = self.shows if self.shows is not None else g["expect"][0]
        if j == "open": return {"ok": True, "state": "open", "title": t}
        if plain(t) not in map(plain, g["expect"]) and not g["anyway"]: return {"ok": False, "why": "who", "title": t}
        self.sound.add("Discord"); return {"ok": True, "state": "rings", "title": t}
    def people(self, n, wait=40): self.looked = getattr(self, 'looked', 0) + 1; return [p for p in self.book if n.lower() in (p["name"] + p["nick"]).lower()]
    def note(self, h): self.kept.append(("note", h)); return "x"
    def remind(self, t, at=None, day=False): self.kept.append(("remind", t, at, day)); return "Reminders"
    def event(self, t, a, b, day=False): self.kept.append(("event", t, a, b, day)); return "Home"
    def copy(self, t): self.clip = t
    def dark(self, on): self.kept.append(("dark", on))
    def shot(self, to, box=None): self.kept.append(("shot", str(to), box)); pathlib.Path(to).write_bytes(b"png")


class Base(N.Base):
    def setUp(self): super().setUp(); self.mac = Mac(); q = mock.patch.object(hands, "H", self.mac); q.start(); self.addCleanup(q.stop); s = mock.patch.object(H, "steps", lambda: STEPS); s.start(); self.addCleanup(s.stop); b = mock.patch.object(brain, "ask", side_effect=tools.Refused("No brain in this test.")); b.start(); self.addCleanup(b.stop)
    def did(self, t): m = tools.match(t); return m and m[0]


class Discord(Base):
    def test_first_call_asks_once_then_rings(self):
        r = self.no(self.say("call Nova_7 on discord"), "chat with Nova_7 is open", "only open the chat"); self.assertFalse(r["ok"]); self.assertEqual(["open"], [a["job"] for a in self.mac.asks])
        r = self.ok(self.say("press it for me"), "Ringing Nova_7 on Discord"); self.assertEqual("call", self.mac.asks[-1]["job"]); self.assertEqual("ctrl+'", self.mac.asks[-1]["keys"]["call"])
        self.ok(self.say("hang up"), "Hung up"); self.assertEqual("hangup", self.mac.asks[-1]["job"]); n = len(self.mac.asks); self.ok(self.say("call nova_7 on discord"), "Ringing"); self.assertEqual(n + 1, len(self.mac.asks))
    def test_only_open(self):
        self.say("call Nova_7 on discord"); self.ok(self.say("only open the chat"), "Press the phone"); self.ok(self.say("call K1 TRX9 on discord"), "Press the phone"); self.assertEqual({"open"}, {a["job"] for a in self.mac.asks})
        self.ok(self.say("press call for me in discord"), "Kept"); self.ok(self.say("call K1 TRX9 on discord"), "Ringing K1 TRX9")
    def test_somebody_else_opens(self):
        store.meta("discord.press", "me"); self.mac.shows = "K1 TRX9"; r = self.no(self.say("call Nova_7 on discord"), "K1 TRX9", "rang nobody"); self.assertFalse(r["ok"]); self.assertNotIn("Discord", self.mac.sound)
        self.ok(self.say("no")); self.assertNotIn("Discord", self.mac.sound)
        self.say("call Nova_7 on discord"); self.ok(self.say("yes"), "Ringing Nova_7"); self.assertEqual(["K1 TRX9"], self.mac.asks[-1]["expect"]); self.ok(self.say("call nova 7 on discord"), "Ringing")          # the name he said yes to is kept
    def test_stops(self):
        store.meta("discord.press", "me")
        for why, w in (("busy", "hang up first"), ("front", "pressed nothing"), ("permission", "allow yourself to control my Mac")): self.mac.broken = why; self.no(self.say("call Nova_7 on discord"), w)
        self.assertNotIn("Discord", self.mac.sound)
    def test_one_call_at_a_time(self):
        store.meta("discord.press", "me"); self.no(self.say("call Nova_7 and K1 TRX9 on discord"), "One call at a time"); self.assertEqual([], self.mac.asks); self.ok(self.say("nova_7"), "Ringing Nova_7"); self.ok(self.say("give K1 TRX9 a call on discord") if not self.mac.sound.clear() else {}, "Ringing K1 TRX9")
    def test_link_number(self):
        store.meta("discord.press", "me"); r = server.post("run", {"tool": "mac_discord", "args": {"do": "call", "who": "Nova_7", "id": "100200300400500600"}}); self.ok(r, "Ringing"); self.assertEqual("discord://-/channels/@me/100200300400500600", self.mac.asks[-1]["url"]); self.assertEqual("", self.mac.asks[-1]["find"])
        self.ok(self.say("call Nova_7 on discord")); self.assertTrue(self.mac.asks[-1]["url"].endswith("600"))          # kept with the name
        self.ok(self.say("call him back")); self.ok(self.say("call nova_7"))
        for bad in ({"id": "12"}, {"id": "1" * 18 + "&x"}, {"handle": "a b;c"}, {"who": "a{ENTER}"}): n = len(self.mac.asks); self.assertFalse(server.post("run", {"tool": "mac_discord", "args": {"do": "call", "who": "Nova_7", **bad}})["ok"], bad); self.assertEqual(n, len(self.mac.asks))
    def test_message_is_copied_never_sent(self):
        self.ok(self.say("message Nova_7 on discord that I'm late"), "copied", "Return to send"); self.assertEqual("I'm late", self.mac.clip); self.assertEqual([], self.mac.keys); self.assertEqual(["open"], [a["job"] for a in self.mac.asks])
    def test_keys(self): self.ok(self.say("mute me on discord"), "pressed mute"); self.ok(self.say("answer the call"), "pressed answer"); self.mac.P = [p for p in self.mac.P if p["name"] != "Discord"]; self.assertNotEqual("mac_discord", self.did("answer the call")); self.ok(self.say("the discord call key is command and left bracket"), "Command and ["); store.meta("discord.press", "me"); self.say("call Nova_7 on discord"); self.assertEqual("cmd+[", self.mac.asks[-1]["keys"]["call"])
    def test_without_the_steps(self):
        with mock.patch.object(H, "steps", lambda: None): self.ok(server.post("run", {"tool": "mac_discord", "args": {"do": "call", "who": "Nova_7", "id": "100200300400500600"}}), "Press the phone"); self.assertEqual(["discord://-/channels/@me/100200300400500600"], self.mac.went); self.assertEqual([], self.mac.asks)
    def test_steps_come_from_this_disk(self):
        with mock.patch.object(H, "STEPS", self.put("s.json", json.dumps({"v": 1, "says": {}, "discord": {"mac": {"script": "X", "keys": {}, "buttons": {}}}}))), mock.patch.object(server, "page", side_effect=AssertionError): self.assertEqual("X", REAL()["script"])
        for bad in ("", "[]", '{"v": 2}', '{"v": 1, "discord": {"mac": {"script": "X"}}}'):
            with mock.patch.object(H, "STEPS", self.put("s.json", bad)): self.assertIsNone(REAL())
    def test_a_page_asks_and_he_answers(self):
        r = server.post("run", {"tool": "mac_discord", "args": {"do": "call", "who": "Nova_7", "handle": "nova_7"}}); self.assertEqual("which", r["kind"]); self.assertEqual(["Press it for me", "Only open the chat"], [c["title"] for c in r["choices"]]); self.ok(self.say("press it for me"), "Ringing Nova_7")
        self.mac.sound.clear(); self.mac.shows = "K1 TRX9"; r = server.post("run", {"tool": "mac_do", "args": {"text": "call Zed on discord"}}); self.assertEqual("which", r["kind"]); self.ok(self.say("yes"), "Ringing Zed"); self.assertEqual(["K1 TRX9"], self.mac.asks[-1]["expect"])
REAL = H.steps



class People(Base):
    def setUp(self): super().setUp(); self.mac.book = [dict(name="Mom", nick="", phones=[["mobile", "(555) 010-2345"]], mails=["m@example.com"]), dict(name="Sam Poe", nick="", phones=[["_$!<Mobile>!$_", "555-010-1111"], ["_$!<Work>!$_", "555-010-2222"]], mails=[]), dict(name="Sam Roe", nick="", phones=[["iPhone", "+44 7700 900123"]], mails=[])]
    def test_facetime(self):
        self.ok(self.say("facetime mom"), "Press Call"); self.assertEqual("facetime://+15550102345", self.mac.went[-1]); self.ok(self.say("facetime audio mom")); self.assertEqual("facetime-audio://+15550102345", self.mac.went[-1]); self.ok(self.say("call mom on facetime")); self.ok(self.say("call mom from my mac"), "iPhone"); self.assertEqual("tel://+15550102345", self.mac.went[-1])
    def test_call_mom(self): self.ok(self.say("call mom"), "Press Call"); self.assertEqual("tel://+15550102345", self.mac.went[-1]); self.ok(self.say("send mom a text saying I'm late")); self.assertTrue(self.mac.went[-1].endswith("I%27m%20late")); n = len(self.mac.went); self.say("call the roofer"); self.say("call Zed"); self.assertEqual(n, len(self.mac.went))
    def test_two_sams(self): r = self.no(self.say("facetime sam"), "Sam Poe", "Sam Roe"); self.assertFalse(r["ok"]); self.ok(self.say("sam roe"), "Sam Roe"); self.assertEqual("facetime://+447700900123", self.mac.went[-1])
    def test_nobody(self): self.assertFalse(self.no(self.say("facetime Zed"), "no number for Zed")["ok"]); self.assertEqual([], self.mac.went)
    def test_message_ready(self): self.ok(self.say("text mom I'm running late & sorry"), "Press Return to send"); self.assertEqual("sms:+15550102345&body=I%27m%20running%20late%20%26%20sorry", self.mac.went[-1]); self.ok(self.say("text Zed I'm late"), "pick who"); self.assertEqual("sms:&body=I%27m%20late", self.mac.went[-1])
    def test_no_odd_links(self):
        for u in ("file:///etc/passwd", "https://example.com", "tel://1;x", "sms:+15550102345&body=a b", "discord://-/channels/1/2", "javascript:1", "facetime://+15550102345\n"): self.assertFalse(any(re.fullmatch(r, u) for r in hands.LINKS.values()), u)


class Small(Base):
    def test_notes(self): self.ok(self.say("add to apple notes: call the <b>roof</b> guy"), "in Notes"); self.assertEqual(("note", "<div>Call the &lt;b&gt;roof&lt;/b&gt; guy</div>"), self.mac.kept[-1]); self.ok(self.say("make a note on my mac that the gate code changed"), "in Notes")
    def test_reminder(self):
        self.ok(self.say("remind me on my mac to pay the rent tomorrow at 5pm"), "Pay the rent", "5:00 PM"); k = self.mac.kept[-1]; self.assertEqual("Pay the rent", k[1]); self.assertEqual(17, time.localtime(k[2]).tm_hour); self.assertFalse(k[3])
        self.ok(self.say("add milk to apple reminders"), "without a time"); self.assertEqual(("remind", "Milk", None, False), self.mac.kept[-1])
    def test_event(self): self.ok(self.say("add dentist to my calendar on my mac tomorrow at 3pm"), "Dentist", "calendar"); k = self.mac.kept[-1]; self.assertEqual((3600, False), (k[3] - k[2], k[4])); self.no(self.say("add dentist to apple calendar"), "When is")
    def test_shot(self):
        r = self.ok(self.say("take a screenshot"), "desktop"); self.assertTrue([p for p in self.tree() if p.startswith("Desktop/Screenshot ")]); self.assertIsNone(self.mac.kept[-1][2]); self.ok(self.say("take a screenshot of this window")); self.assertEqual((100, 100, 900, 700), tuple(self.mac.kept[-1][2])); self.assertEqual("screen_look", self.did("what's on my screen") or "screen_look")
    def test_shot_with_the_folder_closed(self): store.meta("folders", []); r = self.say("take a screenshot"); self.assertTrue(r.get("approval"), r); self.assertEqual([], self.mac.kept); self.yes(r); self.assertEqual("shot", self.mac.kept[-1][0])
    def test_slow(self):
        self.mac.P += [dict(pid=77, cpu=180.0, mb=5000, since=9, name="Google Chrome Helper", path="/Applications/Google Chrome.app/Contents/Frameworks/x"), dict(pid=78, cpu=40.0, mb=900, since=9, name="Google Chrome", path="/Applications/Google Chrome.app/Contents/MacOS/Google Chrome")]
        for s in ("what is slowing my mac", "what's slowing down my mac", "why is my mac so slow", "my macbook is so slow"): r = self.ok(self.say(s), "Google Chrome works hard", "close Google Chrome"); self.assertEqual(220, r["items"][0]["cpu"])
    def test_clipboard(self):
        self.ok(self.say("copy: 12 Oak Street"), "Copied"); self.assertEqual("12 Oak Street", self.mac.clip); self.mac.paste = {"text": "12 Oak Street"}; r = self.ok(self.say("what's on my clipboard"), "on the screen"); self.assertNotIn("Oak", r["say"]); self.assertEqual("12 Oak Street", r["visual"]["data"]["items"][0]["t"])
        for s in ("hunter2Passw0rd99", "api_key = 1", "ghp_Ab3dEf6hIj9kLm"): self.mac.paste = {"text": s}; r = self.say("what's on my clipboard"); self.assertNotIn(s, json.dumps(r))
    def test_web(self):
        self.ok(self.say("search youtube for lofi beats"), "YouTube"); self.assertEqual("https://www.youtube.com/results?search_query=lofi%20beats", self.mac.opened[-1][0]); self.ok(self.say("search youtube for lofi & beats on my mac")); self.assertTrue(self.mac.opened[-1][0].endswith("lofi%20%26%20beats")); self.ok(self.say("google roof prices on my mac"), "Google")
    def test_tabs(self):
        self.mac.launch(self.mac.A["Safari"]); self.ok(self.say("new tab")); self.assertEqual(["new tab"], self.mac.keys); self.ok(self.say("close this tab")); self.ok(self.say("scroll down on my mac")); next(w for w in self.mac.L if w["app"] == "Safari")["title"] = "Olympus"; self.assertFalse(self.no(self.say("close this tab"), "is me")["ok"])
    def test_apps(self):
        self.ok(self.say("open spotify on my mac")); self.assertEqual("Spotify", self.mac.opened[-1][1]); self.ok(self.say("focus spotify")); self.ok(self.say("open spotify and notes"), "Spotify", "Notes"); self.ok(self.say("switch to notes")); self.ok(self.say("which app is in front"), "Notes")
    def test_at_once(self):
        for s, w in (("open spotify", "Spotify"), ("launch chrome", "Google Chrome"), ("open discord", "Discord"), ("switch to notes", "Notes"), ("open the notes app", "Notes")): self.assertEqual("mac_app", self.did(s), s); self.ok(self.say(s)); self.assertEqual(w, self.mac.opened[-1][1])
        for s in ("open my tasks", "show me my notes", "show me my calendar"): self.assertNotEqual("mac_app", self.did(s), s)          # his own pages of that name come first
        self.ok(self.say("open youtube")); self.assertIn("youtube.com", self.mac.opened[-1][0]); self.ok(self.say("turn on dark mode on my mac"), "dark"); self.assertEqual(("dark", True), self.mac.kept[-1])
    def test_no_plan_of_an_ai(self):
        from core import planner
        for n, t in tools.TOOLS.items():
            if n.startswith("mac_") and t["level"] != "read" and "core.tools_mac" in t["fn"].__module__ and t["fn"].__module__ not in ("core.tools_mac", "core.tools_macjobs", "core.tools_macvoice"): self.assertIn(n, planner.NEVER)
    def test_several_at_once(self):
        store.meta("discord.press", "me"); self.assertEqual({"parts": ["call Sam on discord", "pause the music", "take a screenshot"]}, tools.match("call Sam on discord, pause the music and take a screenshot")[1])
        self.ok(self.say("take a screenshot and put it in downloads"), "Downloads"); self.ok(self.say("volume 30 and take a screenshot"), "30")
        r = self.say("call Nova_7 and K1 TRX9 on discord and take a screenshot"); self.assertFalse(r["ok"]); self.assertIn("One call at a time", r["say"]); self.assertIn("take a screenshot", r["say"])          # the first one that stops ends it, and he hears what is left
        for s in ("find the lease and open it", "call Nova_7 on discord and buy 2 nq", "open spotify and remind me to call Maya", "text mom I'm late and take care"): self.assertNotEqual("mac_then", self.did(s), s)
        self.assertEqual("denied", tools.call("mac_then", {"parts": ["volume 30", "take a screenshot"]}, "jarvis", mission="m1")["kind"]); self.assertFalse(tools.call("mac_then", {"parts": ["volume 30", "buy 2 nq"]}, "jarvis")["ok"])
    def test_the_other_computer(self):
        for s in ("discord call Nova_7 on my pc", "video call mom on my pc", "call mom on my pc", "open spotify on my pc", "switch to notes on the pc"): self.assertFalse(str(self.did(s)).startswith("mac_"), s)
        self.assertEqual("mac_reach", self.did("text mom saying the file is on my pc"))
    def test_tail(self):
        self.ok(self.say("volume 40 on my mac")); self.assertEqual(40, self.mac.vol["level"]); self.ok(self.say("pause the music on this computer"))
    def test_trading_stays_closed(self):
        for s in ("open ninjatrader", "open ninjatrader on my mac", "focus ninjatrader", "open notes and ninjatrader", "switch to ninjatrader"): n = len(self.mac.opened); r = self.say(s); self.assertNotIn("NinjaTrader", json.dumps(self.mac.opened[n:]), s)
    def test_never_in_a_mission(self):
        for n, t in tools.TOOLS.items():
            if t["fn"].__module__ != "core.tools_machands" or t["level"] == "read": continue
            a = {"do": "call", "who": "Nova_7", "way": "facetime", "text": "x", "what": "x tomorrow", "where": "google", "words": "x", "apps": ["Notes"], "key": "[", "press": "me"}; a = {k: v for k, v in a.items() if k in t["params"]}
            if n == "mac_tab": a["do"] = "new tab"
            if n == "mac_shot": a = {}
            r = tools.call(n, a, "jarvis", mission="m1", step="s1"); self.assertFalse(r["ok"], (n, r)) if n != "mac_apps" else self.assertEqual([], self.mac.went)
        self.assertEqual(([], [], [], []), (self.mac.asks, self.mac.went, self.mac.keys, self.mac.kept))


class Again(Base):
    """the second look, an hour later"""
    def setUp(self): super().setUp(); self.mac.book = [dict(name=n, nick="", phones=[["mobile", p]], mails=[]) for n, p in (("Mom", "5550102345"), ("Dad", "5550102346"), ("Christopher Hale", "5550102347"), ("Sam Poe", "5550102348"))]
    def words(self, s): self.mac.went.clear(); self.ok(self.say(s)); self.assertEqual(1, len(self.mac.went), s); return urllib.parse.unquote(self.mac.went[0]).split("body=")[1]
    def test_a_message_is_never_cut(self):
        for s in ("read the contract and call me back", "please pick up milk and call dad", "let's eat pizza and watch a movie", "I got the job and I love you", "finish and then call me back", "open the file and take a screenshot", "I love you and open spotify"): self.assertEqual(s, self.words("text sam " + s), s)
        self.say("call Nova_7 on discord"); self.say("only open the chat"); self.say("message Nova_7 on discord that I'm on and call me back"); self.assertEqual("I'm on and call me back", self.mac.clip)
        self.assertEqual("I'm late", self.words("text mom I'm late and then open spotify"))          # "then" and something only this Mac does
    def test_whole_names(self):
        for s, n, w in (("text christopher hale I'm here", "2347", "I'm here"), ("text sam poe running late", "2348", "running late"), ("text sam will you come", "2348", "will you come?"), ("text mom mom's here", "2345", "mom's here"), ("text sam poe", "2348", None)):
            if w: self.assertEqual(w, self.words(s), s); self.assertIn(n, self.mac.went[0])
    def test_marks(self):
        for a, b in (("do it tomorrow", ""), ("have the kids ready at 5", ""), ("how long it took", ""), ("what a day", ""), ("will do", ""), ("how long will it take", "?"), ("are you home", "?"), ("have you eaten", "?"), ("what time is dinner", "?"), ("when is it", "?")): self.assertEqual(a + b, self.words("text dad " + a), a)
        self.no(self.say("text mom"), "What should it say to mom"); self.assertEqual("are you home?", self.words("are you home?"))
    def test_on_my_mac(self):
        for s in ("I'm on my mac", "I work on my mac", "I lost it on my laptop", "there is a virus on my mac", "the photos are on my mac"): self.assertEqual(s, self.words("text sam " + s), s)
        self.assertEqual("I'm late", self.words("text sam I'm late on my mac"))
    def test_every_day(self):
        r = self.ok(self.say("remind me on my mac to take my pills every day at 9am"), "every morning at 9:00 AM"); self.assertEqual(1, len(store.find("schedule", limit=9))); r = self.ok(tools.call("mac_remind", {"what": "stretch every day at 10am"}, "jarvis"), "every"); self.assertIn("not Apple Reminders", r["say"]); self.assertEqual(2, len(store.find("schedule", limit=9))); self.assertFalse([k for k in self.mac.kept if k[0] == "remind"]); self.assertEqual([], store.find("task", limit=9))
    def test_dad_is_dad(self):
        for n, p in (("Dad Joke Apparel", "5550108001"), ("Mom's Kitchen", "5550108002"), ("Lee Family Bakery", "5550108003")): store.put("contact", {"title": n, "name": n, "phone": p})
        for w, n in (("dad", "2346"), ("mom", "2345")): self.words(f"text {w} I'm late"); self.assertIn(n, self.mac.went[0]); self.ok(self.say(f"call {w}"), "iPhone"); self.assertIn(n, self.mac.went[-1])
        self.mac.went.clear(); self.no(self.say("facetime lee"), "Lee Family Bakery"); self.assertEqual([], self.mac.went)
        store.put("contact", {"title": "Sam Poe", "name": "Sam Poe", "phone": "(555) 010-2348"}); self.words("text sam I'm here"); self.assertIn("2348", self.mac.went[0])          # in both books, one person
        store.put("contact", {"title": "Sam Hill", "name": "Sam Hill", "phone": "5550108005"}); self.mac.went.clear(); self.no(self.say("facetime sam"), "Sam"); self.assertEqual([], self.mac.went)
    def test_both_questions(self):
        self.no(self.say("call her"), "Who"); self.ok(self.say("mom"), "iPhone"); self.assertIn("2345", self.mac.went[-1])
        r = self.ok(self.say("facetime mom and open notes"), "FaceTime is ready for Mom"); self.assertIn("Notes", r["say"])
    def test_long_rows_are_quick(self):
        t = time.time(); tools.match(" and ".join(["open spotify"] * 15) + " and buy 2 nq"); tools.match(" and ".join(["open spotify"] * 8) + " and buy 2 nq"); self.assertLess(time.time() - t, 5)


class Review(Base):
    """what a second pair of eyes found on January 1"""
    def setUp(self): super().setUp(); self.mac.book = [dict(name="Christopher Hale", nick="", phones=[["mobile", "(555) 010-1111"]], mails=[]), dict(name="Joanna Lee", nick="", phones=[["mobile", "(555) 010-2222"]], mails=[]), dict(name="Mom", nick="", phones=[["mobile", "(555) 010-2345"]], mails=[])]
    def sent(self): return urllib.parse.unquote(self.mac.went[-1])
    def test_the_clipboard_is_never_said_or_passed_on(self):
        for s in ("Tr0ub4dor&3", "correct-horse-battery-staple", "4111 1111 1111 1111", "ab1" * 200):
            self.mac.paste = {"text": s}; r = self.say("what's on my clipboard"); self.assertNotIn(s, r["say"]); seen = []
            with mock.patch.object(brain, "ask", side_effect=lambda *a, **k: seen.append(repr((a, k))) or (_ for _ in ()).throw(tools.Refused("no"))): self.say("and what does that remind you of in general")
            self.assertFalse([x for x in [*seen, json.dumps(store.logs(200), default=str), json.dumps([c for c in store.find("chat", limit=50)], default=str), json.dumps(context.talk(), default=str)] if s in x], s)
    def test_no_name_is_an_option(self):
        r = tools.call("mac_reach", {"way": "phone", "who": "-erun=()=>{}"}, "jarvis"); self.assertFalse(r["ok"]); self.assertEqual([], self.mac.went)
        with mock.patch.object(hands.subprocess, "run") as run: run.return_value = mock.Mock(returncode=0, stdout="[]", stderr=""); hands.Mac().people("-erun=1"); self.assertEqual(" -erun=1", run.call_args[0][0][-1])
    def test_missions(self):
        for n in ("mac_front", "mac_slow", "mac_reach", "mac_discord", "mac_shot"): self.assertEqual("denied", tools.call(n, {"mac_reach": {"way": "phone", "who": "Mom"}, "mac_discord": {"do": "call", "who": "Sam"}}.get(n, {}), "jarvis", mission="m1").get("kind"), n)
        self.assertTrue(tools.call("mac_app", {"app": "Spotify"}, "jarvis", mission="m1")["ok"])          # "every morning at 8 open spotify"
    def test_who(self):
        self.no(self.say("call her"), ""); self.assertEqual([], self.mac.went); self.no(self.say("text him I'm late"), "Who"); self.say("never mind"); self.assertEqual([], self.mac.went)
        self.no(self.say("call ann"), "Do you mean Joanna Lee"); self.assertEqual([], self.mac.went); self.ok(self.say("yes"), "Joanna Lee"); self.assertIn("5550102222", self.mac.went[-1]); n = len(self.mac.went)
        self.no(self.say("call chris"), "Christopher Hale"); self.say("no"); self.assertEqual(n, len(self.mac.went))
        store.put("contact", {"title": "Bob Ross", "name": "Bob Ross", "phone": "(555) 010-9999", "note": "friend of mom and dad"}); self.ok(self.say("text mom I'm late"), "Mom"); self.assertIn("5550102345", self.mac.went[-1])
    def test_his_own_words(self):
        for s, w in (("text mom the photos are on my mac", "the photos are on my mac"), ("text mom I'm leaving now", "I'm leaving now"), ("text mom are you home?", "are you home?"), ("text mom what time is dinner", "what time is dinner?"), ("text mom what a day", "what a day"), ("text mom 10 minutes away", "10 minutes away"), ("text Mom OK see you soon", "OK see you soon"), ("text Mom Running late", "Running late"), ("text mom I'm late on my mac", "I'm late")): self.ok(self.say(s), "Mom"); self.assertTrue(self.sent().endswith("body=" + w), (s, self.sent())); self.assertIn("5550102345", self.sent())
        self.ok(self.say("text 555 010 7777 that the page is ready")); self.assertIn("5550107777", self.sent()); self.assertNotEqual("mac_note", self.did("make a note that the invoice is on my laptop")); self.mac.clip = "old"; self.say("copy that to my clipboard"); self.assertEqual("old", self.mac.clip)
    def test_mixed(self):
        self.assertEqual({"parts": ["text mom I'm late", "open spotify"]}, tools.match("text mom I'm late, then open spotify")[1])
        r = self.ok(self.say("take a screenshot and open spotify"), "picture"); self.assertIn("Spotify", r["say"]); self.ok(self.say("text mom I'm late and bring milk")); self.assertTrue(self.sent().endswith("I'm late and bring milk")); r = self.say("open spotify and start a timer for 10 minutes"); self.assertTrue(r["ok"], r)
    def test_when(self):
        self.no(self.say("add dentist to apple calendar"), "When is Dentist"); self.ok(self.say("tomorrow at 3pm"), "Dentist is in your calendar"); self.assertEqual("Dentist", self.mac.kept[-1][1]); n = len(self.mac.kept)
        for s in ("remind me on my mac to take my pills every day at 9am", "add gym to apple calendar every monday at 7am"): self.say(s); self.say("never mind"); self.assertEqual(n, len(self.mac.kept), s)
    def test_a_question_does_not_swallow_an_order(self):
        for want, age in (("name", 5), ("words", 7200)): context.keep(ask={"tool": "weather", "args": {}, "slot": "town", "choices": [], "want": want, "say": "For which town?", "at": time.time() - age}); self.assertEqual("mac_discord", self.did("call nova on discord"), want); context.keep(ask=None)
    def test_contacts_are_asked_once(self): self.mac.looked = 0; self.ok(self.say("call mom"), "Press Call"); self.assertLessEqual(self.mac.looked, 1)
    def test_contacts_closed(self):
        with mock.patch.object(self.mac, "people", side_effect=tools.Refused("macOS has not let me look at Contacts yet.", "not_ready")): self.no(self.say("call mom"), "Contacts")
    def test_half_a_word(self):
        self.mac.A.update({"Visual Studio Code": "/Applications/Visual Studio Code.app", "Numbers": "/Applications/Numbers.app", "Preview": "/System/Applications/Preview.app", "Time Machine": "/System/Applications/Time Machine.app"})
        for s in ("show me the preview", "focus on code", "show me the numbers", "show me the time"): self.assertNotEqual("mac_app", self.did(s), s)
        for s in ("switch to spotify", "show me spotify", "focus on spotify", "bring up the numbers app"): self.assertEqual("mac_app", self.did(s), s)
    def test_call_words(self):
        with mock.patch.object(H, "client_call", lambda: True): self.assertEqual("call_end", self.did("end the call"))
        self.ok(self.say("call mom")); self.mac.P.append(dict(pid=77, cpu=1.0, mb=90, since=9, name="FaceTime", path="/System/Applications/FaceTime.app/Contents/MacOS/FaceTime")); self.ok(self.say("hang up"), "Hung up")
        self.assertEqual(("mac_discord_press", {"press": "me"}), tools.match("press call for me")); self.assertEqual({"where": "wikipedia", "words": "hamilton"}, tools.match("look up hamilton on wikipedia")[1])


class Scripts(unittest.TestCase):
    """the fixed scripts for osascript, each run once in node against a small stand-in for the Mac: no typo reaches his machine. What macOS really does with them, only a Mac can show"""
    def js(self, script, *args, **w):
        h = """const [src, args, w] = JSON.parse(require('fs').readFileSync(0, 'utf8')), log = []; let n = 0;
const list = (L) => Object.assign(() => L, L, { whose: (q) => list(L.filter((x) => q._or ? q._or.some((o) => Object.entries(o).every(([k, v]) => String(x[k]() || '').includes(v._contains))) : Object.entries(q).every(([k, v]) => x[k]() === v))), push: (x) => log.push(['push', x.o]) });
const P = (w.procs || []).map((name) => { const o = { name: () => name, windows: list([{ name: () => w.title }]) }; Object.defineProperty(o, 'frontmost', { get: () => () => (w.steal && n >= w.steal ? 'Mail' : w.front) === name, set: () => { w.front = name; } }); return o; }); P.byName = (x) => P.find((p) => p.name() === x);
const mk = (o) => ({ o, name: () => 'x' }), S = { applicationProcesses: Object.assign(list(P), { byName: P.byName }), keystroke: (k, o) => { n++; log.push([k, o ? o.using : 0]); }, keyCode: (k, o) => { n++; log.push([k, o ? o.using : 0]); }, appearancePreferences: {}, people: list((w.people || []).map((p) => ({ name: () => p[0], nickname: () => p[1], phones: () => [{ label: () => 'mobile', value: () => p[2] }], emails: () => [] }))),
  defaultAccount: { defaultFolder: { notes: list([]) } }, defaultList: { reminders: list([]), name: () => 'Reminders' }, calendars: list([{ writable: () => false, name: () => 'Holidays', events: list([]) }, { writable: () => true, name: () => 'Home', events: list([]) }]), Note: mk, Reminder: mk, Event: mk };
const out = new Function('Application', 'ObjC', '$', 'delay', src + ';return run;')(() => S, { import() {}, unwrap: (x) => x }, {}, () => {})(args); console.log(JSON.stringify([JSON.parse(out), log, S.appearancePreferences]));"""
        r = subprocess.run(["node", "-e", h], input=json.dumps([script, list(map(str, args)), w]), capture_output=True, text=True, timeout=20); self.assertEqual(0, r.returncode, r.stderr[-400:]); return json.loads(r.stdout)
    def test_keys_only_in_the_right_app(self):
        M = hands.Mac(); got = {}
        def keep(script, *a, wait=20): got.update(s=script, a=a); return "ok"
        with mock.patch.object(hands.Mac, "_js", staticmethod(keep)): M.press("Spotify", "switch", .5, "all", ("type", "drake"), 1, "play", front=True)
        r, log, _ = self.js(got["s"], *got["a"], procs=["Spotify", "Mail"], front="Mail", title="x"); self.assertEqual(("ok", [["k", ["command down"]], ["a", ["command down"]], ["drake", 0], [36, ["shift down"]]]), (r, log))
        r, log, _ = self.js(got["s"], *got["a"], procs=["Spotify", "Mail"], front="Mail", title="x", steal=2); self.assertEqual(("moved", 2), (r, len(log)))          # Mail jumped in front: not one key more
    def test_top_and_people(self): self.assertEqual({"app": "Discord", "title": "@Nova_7 - Discord"}, self.js(hands.TOP, procs=["Discord"], front="Discord", title="@Nova_7 - Discord")[0]); self.assertEqual([{"name": "Mom", "nick": "", "phones": [["mobile", "555"]], "mails": []}], self.js(hands.PEOPLE, "Mom", people=[["Mom", "", "555"], ["Sam", "", "1"]])[0])
    def test_keeps(self):
        self.assertEqual({"body": "<div>Hi</div>"}, self.js(hands.NOTE, "<div>Hi</div>")[1][0][1]); r, log, _ = self.js(hands.REMIND, json.dumps({"title": "Rent", "at": 1800000000})); self.assertEqual(("Reminders", "Rent"), (r, log[0][1]["name"])); self.assertEqual(log[0][1]["dueDate"], log[0][1]["remindMeDate"])
        self.assertEqual({"name": "Milk"}, self.js(hands.REMIND, json.dumps({"title": "Milk", "at": None}))[1][0][1]); self.assertIn("alldayDueDate", self.js(hands.REMIND, json.dumps({"title": "Milk", "at": 1800000000, "day": True}))[1][0][1])
        r, log, _ = self.js(hands.EVENT, json.dumps({"title": "Gym", "at": 1800000000, "end": 1800003600})); self.assertEqual(("Home", "Gym", False), (r, log[0][1]["summary"], log[0][1]["alldayEvent"]))


class Phone(Base):
    def test_from_the_phone_only_with_my_mac(self):
        self.mac.on = "This is a phone."
        for s, want in (("pause the music on my mac", "mac_do"), ("volume 40 on my mac", "mac_do"), ("lock my mac", "mac_lock"), ("take a screenshot on my mac", "mac_shot"), ("call Nova_7 on discord on my mac", "mac_discord"), ("facetime mom on my mac", "mac_reach"), ("call Nova_7 on discord", None), ("facetime mom", None), ("take a screenshot", None), ("hang up", None)):
            got = self.did(s); self.assertEqual(want, got if want or (got or "").startswith("mac_") else None, s)
    def test_mac_do_runs_mac_jobs_only(self):
        self.ok(server.post("run", {"tool": "mac_do", "args": {"text": "volume 30"}})); self.assertEqual(30, self.mac.vol["level"]); self.assertFalse(server.post("run", {"tool": "mac_do", "args": {"text": "remember that the gate is blue"}})["ok"]); self.assertFalse(server.post("run", {"tool": "mac_do", "args": {"text": "buy 2 mnq"}})["ok"])
        r = server.post("run", {"tool": "mac_do", "args": {"text": "tidy my downloads"}}); self.assertTrue(r.get("approval"), r); self.assertIn("Downloads/bank.csv", self.tree()); self.ok(self.yes(r)); self.assertNotIn("Downloads/bank.csv", self.tree())


if __name__ == "__main__": unittest.main()
