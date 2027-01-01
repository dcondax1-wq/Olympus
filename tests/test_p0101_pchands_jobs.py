"""What he says to the PC besides files (core/win/desk.py, dial.py, fresh.py), on pretend hands (test_p0101_pchands_kit.py). The same hands against the real calls of Windows: test_p0101_pchands_wine.py.
   python3 -X utf8 -m tests.test_p0101_pchands_jobs"""
import json, pathlib, re, unittest
from unittest import mock
from core import planner, server, store, tools, tools_mac as M, tools_win
from tests import test_n0101_pc_jobs as kit, test_p0101_pchands_kit as P
from core.win import desk, dial, fresh, hands          # noqa: E402

ME = {"agent": "jarvis", "mission": None, "step": None}


class Desk(kit.PC):
    def setUp(self):
        super().setUp(); from core import brain; q = mock.patch.object(brain, "claude_path", lambda: None); q.start(); self.addCleanup(q.stop); self.f = P.put(self, P.Fake(("chrome.exe", "JARVIS - Google Chrome"), ("Discord.exe", "Friends - Discord"), ("Spotify.exe", "Song A - K1"), ("notepad.exe", "letter.txt - Notepad"), ("NinjaTrader.exe", "Control Center"), ("pythonw.exe", "NQ Liquidity Engine")))
    def t(self, s): return self.talk(s)
    def asked(self, s): r = self.t(s); self.assertTrue(r.get("approval"), (s, r)); return r

    # ---- calls
    def test_first_call_opens_the_chat_and_asks_once(self):
        r = self.asked("call Nova_7 on discord"); self.assertIn("The chat with Nova_7 is open", r["say"]); self.assertIn("Discord warns", r["say"]); self.assertEqual(self.f.rang, [])
        self.assertTrue(self.yes(r)["rings"]); self.assertEqual(self.f.rang, ["Nova_7"]); self.f.in_call = False
        r = self.t("call K1 TRX9 on discord"); self.assertEqual((r["say"], self.f.rang), ("Calling K1 TRX9 on Discord.", ["Nova_7", "K1 TRX9"]))
    def test_his_no_opens_only_the_chat(self):
        self.t("only open the chats"); r = self.t("call Nova_7 on discord"); self.assertIn("Press the phone", r["say"]); self.assertEqual(self.f.rang, []); self.t("press call for me"); self.t("call Nova_7 on discord"); self.assertEqual(self.f.rang, ["Nova_7"])
    def test_another_name_in_the_title_is_one_question_and_then_known(self):
        store.meta("pc_call_press", True); go = lambda: tools.call("pc_call", {"who": "D1", "id": "https://discord.com/channels/@me/222222222222222222"}); r = go(); self.assertIn("Discord shows xX_dark_Xx. Is that D1?", r["say"]); self.assertEqual(self.f.rang, [])
        self.yes(r); self.f.in_call = False; self.assertTrue(go()["rings"]); self.assertEqual(self.f.rang, ["xX_dark_Xx"] * 2)
    def test_a_yes_after_he_moved_on_rings_nobody(self):
        store.meta("pc_call_press", True); r = tools.call("pc_call", {"who": "D1", "id": "222222222222222222"}); self.f.w("discord")["title"] = "Discord | @Nova_7"; r = server.approve(r["approval"], True); self.assertFalse(r["ok"]); self.assertEqual(self.f.rang, [])
    def test_nobody_by_that_name_rings_nobody(self):
        store.meta("pc_call_press", True); r = self.t("call Zed Nobody on discord"); self.assertFalse(r["ok"]); self.assertIn("did not find Zed Nobody", r["say"]); self.assertEqual(self.f.rang, [])
    def test_another_window_jumps_in_front(self):
        store.meta("pc_call_press", True); self.f.steal = ("NinjaTrader.exe", "Order"); r = self.t("call Nova_7 on discord"); self.assertFalse(r["ok"]); self.assertEqual((self.f.rang, self.f.text), ([], {})); self.assertFalse([x for x in self.f.did if "NinjaTrader.exe" in x])
    def test_in_a_call_already_and_hang_up(self):
        store.meta("pc_call_press", True); self.f.in_call = True; r = self.t("call Nova_7 on discord"); self.assertIn("hang up first", r["say"]); self.assertEqual(self.f.rang, []); self.assertEqual(self.t("hang up")["say"], "Hung up."); self.assertIn("no call", self.t("hang up")["say"])
    def test_the_key_does_nothing_then_the_button_once(self):
        store.meta("pc_call_press", True); self.f.key_works = False; self.assertTrue(self.t("call Nova_7 on discord")["rings"]); self.assertEqual(self.f.rang, ["Nova_7"]); self.f.in_call, self.f.offers = False, False; r = self.t("call Nova_7 on discord"); self.assertIn("Press the phone sign", r["say"]); self.assertEqual(len(self.f.rang), 1)
    def test_a_name_never_lands_in_the_open_chat(self):
        store.meta("pc_call_press", True); self.f.w("discord")["title"] = "Discord | @xX_dark_Xx"; self.f.cursor = "text"; r = self.t("call Nova_7 on discord"); self.assertIn("typed nothing", r["say"]); self.assertEqual((self.f.rang, self.f.text, [x for x in self.f.did if x[-1] == "enter"]), ([], {}, []))
        self.f.cursor = "?"; self.assertFalse(self.t("call Nova_7 on discord")["ok"]); self.assertEqual(self.f.text, {})
    def test_without_the_microphone_note_the_red_button_tells(self):
        store.meta("pc_call_press", True); self.f.note = False; self.assertTrue(self.t("call Nova_7 on discord")["rings"]); self.assertIn("hang up first", self.t("call K1 TRX9 on discord")["say"]); self.assertEqual(self.f.rang, ["Nova_7"])
    def test_a_half_written_message_is_not_sent_by_answering(self):
        self.f.cursor = "draft"; self.assertEqual(dial.hand({"job": "answer"})["why"], "draft"); self.assertFalse([x for x in self.f.did if x[0] == "key"]); self.f.cursor = ""; self.assertTrue(dial.hand({"job": "answer"})["ok"])
    def test_no_discord_here(self):
        self.f.L.remove(self.f.w("discord")); self.f.apps.discard("discord"); self.assertIn("not installed", self.t("call Nova_7 on discord")["say"])
    def test_whose_chat_the_title_names(self):
        for t, n in (("Discord | @Nova_7", "Nova_7"), ("(3) Discord | @K1 TRX9", "K1 TRX9"), ("@Nova_7 - Discord", "Nova_7"), ("• Discord | @Nova_7", "Nova_7"), ("Discord | #general | Some Server", ""), ("Friends - Discord", ""), ("Discord", ""), ("Discord Updater", "")): self.assertEqual(dial.who_(t), n, t)
    def test_the_question_of_the_calls_team(self):
        u = "discord://-/channels/@me/111111111111111111"; self.assertEqual(dial.hand({"job": "call", "url": u, "expect": ["Kay"]}), {"ok": False, "why": "who", "title": "Nova_7"}); self.assertEqual(self.f.rang, [])
        self.assertEqual(dial.hand({"job": "call", "url": u, "expect": ["nova 7"]}), {"ok": True, "state": "rings", "title": "Nova_7"}); self.assertEqual(dial.hand({"job": "video", "url": u, "expect": ["Nova_7"]})["why"], "busy"); self.assertEqual(dial.hand({"job": "hangup"})["state"], "over")
        self.assertEqual(dial.hand({"job": "call", "url": u, "expect": ["Kay"], "anyway": True})["why"], "who"); u2 = u.replace("1", "9"); self.f.w("discord")["title"] = "Discord"; self.assertEqual(dial.hand({"job": "call", "url": u2, "expect": ["Kay"]})["why"], "who"); self.assertEqual(dial.hand({"job": "call", "find": "x", "expect": ["x"], "anyway": True})["ok"], False)
        for bad in ({"job": "call"}, {"job": "x", "find": "Nova"}, {"job": "call", "url": "discord://x"}, {"job": "call", "url": u + "&calc"}, {"job": "call", "find": "a;b"}, {}): self.assertEqual(dial.hand(bad)["why"], "address", bad)
    def test_steps_from_the_calls_team_only_known_things(self):
        d = self.h / "steps.json"; d.write_text(json.dumps({"discord": {"win": {"keys": {"call": "alt+f4"}, "buttons": {"call": ["Delete Account;x", "Start Voice Call", "Ring"], "hangup": "x"}, "wait": {"chat": 99999, "rings": "soon", "still": True}, "script": "calc"}}}))
        with mock.patch.object(dial, "FILE", d): S = dial.steps()
        self.assertEqual((S["call"], S["start"], S["chat"], S["rings"], S["still"]), ("ctrl+'", ["Start Voice Call", "Ring"], 9, 4.0, .4)); self.assertNotIn("script", S)
        for t in ("{", "[]", '{"discord": 1}', '{"discord": {"win": [1]}}'):
            d.write_text(t)
            with mock.patch.object(dial, "FILE", d): self.assertEqual(dial.steps()["call"], "ctrl+'")
    def test_a_message_waits_for_his_enter(self):
        r = self.t("tell Nova_7 on discord that i am running late"); self.assertIn("Press Enter to send", r["say"]); self.assertEqual(self.f.text["Discord.exe"], "i am running late"); self.assertEqual(self.f.did[-1][2] if self.f.did[-1][0] == "key" else "", "enter")          # the last key was the one that opened the chat
    # ---- sound and music
    def test_sound(self):
        for s, v in (("set the volume to 30", [30, False]), ("turn it up", [42, False]), ("volume down", [30, False]), ("mute", [30, True]), ("unmute", [30, False]), ("volume 0", [0, False])): self.t(s); self.assertEqual(self.f.loud, v, s)
        self.f.loud = None; self.assertIn("no speaker", self.t("volume 20")["say"])
    def test_music(self):
        self.assertIn("Song A - K1", self.t("what song is this")["say"]); self.assertEqual(self.t("next song")["say"], "Song B - K1."); self.assertIn("It is playing", self.t("play my music")["say"]); self.assertEqual(self.t("pause the music")["say"], "Paused."); self.assertEqual([x for x in self.f.did if x[0] == "media"], [("media", "next"), ("media", "toggle")])
        self.f.songs = ("drake",); self.assertEqual(self.t("play drake on spotify")["say"], "Playing Drake - Some One."); self.assertIn(("link", "spotify:search:drake"), self.f.did); self.assertIn("Press play", self.t("play some odd band")["say"])
        self.f.apps.discard("spotify"); self.assertIn("YouTube Music", self.t("play drake")["say"]); self.assertTrue(self.b.shown[-1].startswith("https://music.youtube.com/search?q="))
    # ---- windows
    def test_side_by_side_and_back(self):
        r = self.t("put discord on the left and spotify on the right"); self.assertEqual(r["say"], "Discord left, Spotify right."); a, b = self.f.w("discord"), self.f.w("spotify"); self.assertEqual((a["x"], a["w"], b["x"], b["w"], a["h"]), (0, 960, 960, 960, 1040))
        self.t("put the windows back"); self.assertEqual((a["x"], a["w"], b["x"]), (60, 900, 60)); self.t("minimize everything"); self.assertEqual({w["exe"] for w in self.f.L if not w["min"]}, {"NinjaTrader.exe", "pythonw.exe"})
    def test_one_window(self):
        for s, k in (("switch to discord", ("x", 60)), ("maximize notepad", ("max", True)), ("minimize spotify", ("min", True)), ("put notepad on the right", ("x", 960))):
            r = self.t(s); self.assertTrue(r["ok"], (s, r)); w = self.f.w(s.split()[-1] if "right" not in s else "notepad"); self.assertEqual(w[k[0]], k[1], s)
        self.t("bring discord to the front"); self.assertEqual(self.f.front()["exe"], "Discord.exe"); self.assertIn("one screen", self.t("move notepad to the other screen")["say"]); self.f.two = True; self.t("move notepad to the other screen"); self.assertGreater(self.f.w("notepad")["x"], 1919)
        self.assertIn("Discord", self.t("what windows are open")["say"])
    def test_close_the_normal_way(self):
        self.assertEqual(self.t("close spotify")["say"], "Spotify is closed."); self.f.unsaved.add("notepad.exe"); self.assertIn("unsaved", self.t("close notepad")["say"]); self.assertIn("I live in Chrome", self.t("close chrome on my pc")["say"])
        self.f.add("explorer.exe", "Downloads"); self.f.add("explorer.exe", "Pictures"); r = self.asked("close file explorer"); self.assertIn("2 windows", r["say"]); self.yes(r); self.assertIsNone(self.f.w("explorer"))
    def test_ninjatrader_the_bot_and_consoles_stay(self):
        self.f.add("cmd.exe", "START_BOT"); self.f.add("WindowsTerminal.exe", "x"); was = [dict(w) for w in self.f.L]
        for s in ("close ninjatrader", "minimize ninjatrader", "switch to ninjatrader", "put ninjatrader on the left and discord on the right", "maximize the bot", "close the bot on my pc", "type buy in ninjatrader", "close python on my pc", "close cmd on my pc", "close windows terminal on my pc"):
            r = self.t(s); self.assertFalse(r.get("approval"), s); self.assertEqual([(w["exe"], w["min"], w["x"]) for w in self.f.L if hands.leave(w)], [(w["exe"], w["min"], w["x"]) for w in was if hands.leave(w)], s)
        self.assertFalse([x for x in self.f.did if x[1] in ("NinjaTrader.exe", "pythonw.exe", "cmd.exe", "WindowsTerminal.exe")])
        for w in ({"exe": "", "title": "?"}, {"exe": "powershell.exe", "title": ""}, {"exe": "Tradovate.exe", "title": ""}): self.assertTrue(hands.leave(w), w)
    # ---- letters
    def test_type_asks_first_and_presses_no_enter(self):
        r = self.asked("type see you at noon in notepad"); self.assertIn('Type "see you at noon" into Notepad', r["say"]); self.assertEqual(self.f.text, {}); self.assertIn("Enter is yours", self.yes(r)["say"]); self.assertEqual(self.f.text, {"notepad.exe": "see you at noon"}); self.assertFalse([x for x in self.f.did if x[0] == "key"])
    def test_type_needs_a_cursor(self):
        r = self.asked("type hello in notepad"); self.f.cursor = "none"; self.assertIn("no cursor", self.yes(r)["say"]); self.assertEqual(self.f.text, {})
    def test_type_goes_to_no_other_window(self):
        r = self.asked("type hello in discord"); self.f.w("discord")["title"] = "Discord | @Nova_7"; self.assertIn("Another page", self.yes(r)["say"]); self.assertEqual(self.f.text, {}); r = self.asked("type hello in notepad"); self.f.L.remove(self.f.w("notepad")); self.assertIn("gone", self.yes(r)["say"]); self.assertEqual(self.f.text, {})
    def test_type_never_into_a_password_or_a_broker(self):
        for t in ("Sign in to your account - Google Chrome", "1Password", "TradingView: NQ1", "PayPal: Log in", "My bank"): w = self.f.add("notepad++.exe", t, front=True); r = self.t("type hunter2"); self.assertFalse(r["ok"]); self.assertFalse(r.get("approval"), t); self.f.L.remove(w)
        self.f.up(self.f.w("NinjaTrader")); self.assertIn("never type", tools.call("pc_type", {"text": "buy one"})["say"]); self.assertFalse(self.t("type buy one").get("approval")); self.assertEqual(self.f.text, {})
    def test_copy_lock_picture(self):
        tools.call("pc_copy", {"text": "two\nlines"}); self.assertEqual(self.f.clip, "two\nlines"); self.t("lock my computer"); self.assertEqual(self.f.locked, 1); self.let()
        from core.mac import ears
        def shoot(*a): p = self.h / ".olympus/shot.jpg"; p.parent.mkdir(exist_ok=True); p.write_bytes(kit.JPG); return p
        with mock.patch.object(ears, "shoot", shoot), mock.patch.object(M, "notify", lambda *a: None): r = self.t("take a screenshot")
        self.assertIn("Pictures, Screenshots", r["say"]); self.assertTrue(list((self.h / "Pictures/Screenshots").glob("Screen *.jpg")))
    # ---- desk, search, slow
    def test_the_trading_desk_is_his_pages_only(self):
        for s in ("set up my trading desk", "set up my desk for trading", "get my trading desk ready", "get everything ready for trading"): self.b.shown.clear(); r = self.t(s); self.assertTrue(r["ok"], (s, r)); self.assertTrue(self.b.shown and all(u.startswith(M.BASE) for u in self.b.shown), s)
        self.assertFalse([x for x in self.b.opened if re.search("ninja|bot", x, re.I)]); self.assertFalse([x for x in self.f.did if "NinjaTrader.exe" in x])
    def test_search(self):
        self.t("search youtube for lofi beats & more"); self.assertEqual(self.b.shown[-1], "https://www.youtube.com/results?search_query=lofi%20beats%20%26%20more")
    def test_what_slows_it(self):
        self.assertIn("Nothing slows it", self.t("what is slowing my pc")["say"]); self.f.cpu, self.f.top = 93, [("chrome.exe", 70)]; r = self.t("what is slowing my pc"); self.assertIn("93 percent busy, most of it Chrome", r["say"]); self.f.top = [("NinjaTrader.exe", 80)]; self.assertNotRegex(self.t("what is slowing my pc")["say"], "close NinjaTrader")
    # ---- two things in one sentence, and sentences that are not mine
    def test_my_computer_is_this_pc(self):
        for t, n in (("how is my computer doing", "pc_health"), ("is my pc ok", "pc_health"), ("is my laptop healthy", "pc_health"), ("when did I last restart my computer", "pc_health"), ("why is my computer slow", "pc_slow"), ("my computer is lagging", "pc_slow"), ("how much storage do I have left on my computer", "pc_space"), ("is my disk full", "pc_space"), ("restart my computer", "pc_no"), ("turn off my computer", "pc_no"), ("turn my pc off", "pc_no"), ("shut my pc down", "pc_no"), ("lock my computer", "pc_lock"), ("open spotify on my laptop", "pc_open")): self.assertEqual((tools_win.hear(t) or [0])[0], n, t)
        for t in ("find my laptop charger", "where is my laptop", "find a case for my laptop", "I left my computer at school", "sell my laptop", "is my laptop worth fixing", "my computer science homework is due", "buy this computer"): self.assertIsNone(tools_win.hear(t), t)
    def test_two_things(self):
        self.assertEqual(planner.can("open spotify and turn it up")["tool"], "pc_say"); r = self.say("open spotify and turn it up"); self.assertIn("Spotify", " ".join(self.b.opened), r); self.assertEqual(self.f.loud, [62, False], r); self.say("mute and minimize everything"); self.assertEqual(self.f.loud[1], True); self.assertTrue(self.f.w("discord")["min"])
    def test_from_there_on(self):
        for s, d in (("open my planner on my pc", "pc_page"), ("open the money page on my pc", "pc_page"), ("set a timer for 10 minutes on my pc", "pc_say"), ("open discord on my pc", "pc_open")): self.assertEqual(planner.can(s)["tool"], d, s)
        self.say("open my planner on my pc"); self.assertRegex(self.b.shown[-1], r"^" + re.escape(M.BASE) + r"/renaissance/.*planner"); r = self.say("set a timer for 10 minutes on my pc"); self.assertEqual(r["did"], "timer_set", r); self.assertIn("in front", self.say("open discord")["say"])
        r = self.say("close it"); self.assertEqual(r["say"], "Close Discord?"); self.assertIsNotNone(self.f.w("discord")); self.yes(r); self.assertIsNone(self.f.w("discord"))
        self.say("put notepad on the left and spotify on the right"); self.assertEqual(self.say("put them back")["did"], "pc_windows"); self.assertEqual(self.f.w("notepad")["x"], 60)
        for s in ("side by side", "louder", "next", "pause", "full screen", "minimize it", "mute it"): self.assertTrue(self.say(s)["ok"], s)
    def test_not_mine(self):
        for s in ("call mom", "text mom i am late", "play a game", "play chess with me", "close my position", "close the day", "next", "how do i close a deal", "who should i call today", "switch to planning", "focus on my project", "go to sleep", "message the team that we are late", "play devil's advocate", "what is playing on my mind", "write an email to K1", "hide my balance", "type of music i like", "open my planner", "set a timer for 10 minutes"):
            r = kit.W.early_win(s); self.assertFalse(r and r[0] != "pc_no" and r[0].startswith("pc_"), (s, r))
    def test_only_his_own_sentence(self):
        m = {"mission": "m1", "step": 1}
        for n, a in (("pc_call", {"who": "Nova_7"}), ("pc_call_yes", {"who": "x", "title": "Nova_7", "at": desk.stamp()}), ("pc_call_press", {"on": True}), ("pc_hangup", {}), ("pc_message", {"who": "Nova_7", "text": "x"}), ("pc_type", {"text": "x"}), ("pc_type_go", {"text": "x", "window": 1, "exe": "x", "at": desk.stamp()}), ("pc_copy", {"text": "x"}), ("pc_close", {"what": "discord"}), ("pc_close_all", {"what": "discord", "count": 1, "at": desk.stamp()}), ("pc_shot", {}), ("pc_lock", {}), ("pc_search", {"q": "x"}), ("pc_update", {"do": "now"})):
            with self.assertRaises(tools.Refused, msg=n): tools.TOOLS[n]["run" if "run" in tools.TOOLS[n] else "fn"]({**ME, **m}, **a)
        self.assertEqual((self.f.rang, self.f.text, self.f.locked, self.f.clip), ([], {}, 0, "")); store.meta("pc_call_press", True)
        r = tools.call("pc_say", {"text": "call Nova_7 on discord"}, "jarvis", "m1", 1) if tools.call.__code__.co_argcount > 3 else {"ok": False}; self.assertEqual(self.f.rang, [], r)
    # ---- up to date
    def test_update(self):
        self.assertRegex(fresh.LINE, r"^irm https://raw\.githubusercontent\.com/dcondax1-wq/Olympus/pc/scripts/desk/core\.ps1 \| iex$"); went = []
        q = mock.patch.object(fresh, "version", lambda: ("pc", "a" * 40)); q.start(); self.addCleanup(q.stop)
        with mock.patch.object(fresh, "newer", lambda *a: True), mock.patch.object(fresh, "go", lambda *a: went.append(1)): r = self.t("update yourself on my pc")
        self.assertEqual((r["ok"], went), (True, [1]), r)
        with mock.patch.object(fresh, "newer", lambda *a: False), mock.patch.object(fresh, "go", lambda *a: went.append(1)): r = self.t("are you up to date"); self.assertEqual(went, [1]); self.t("keep yourself up to date"); self.assertTrue(store.meta("pc_nights"))
    def test_every_job_is_listed_and_says_what_it_does(self):
        mine = [n for n in tools.TOOLS if re.match("pc_(call|hang|mess|vol|mus|side|win|clos|type|copy|shot|lock|desk|search|slow|upd)", n)]; self.assertEqual(len(mine), 21, mine)
        for n in mine: self.assertLess(len(tools.TOOLS[n]["say"]), 170, n)


    # ---- what a second reader broke on 2027-01-01, each once
    def on(self, name="Nova_7"): store.meta("pc_call_press", True); self.f.w("discord")["title"] = f"Discord | @{name}"
    def test_broke_no_button_while_another_window_is_in_front(self):
        self.on(); real = self.f.press
        def press(w, keys): keys == "ctrl+'" and self.f.up(self.f.w("NinjaTrader")); return real(w, keys)
        for s in ("call Nova_7 on discord", "video call Nova_7 on discord"):
            with mock.patch.object(self.f, "press", press), mock.patch.object(self.f, "mic", lambda p: (self.f.up(self.f.w("NinjaTrader")), False)[1]): r = self.t(s)
            self.assertFalse(r["ok"], s); self.assertEqual((self.f.rang, [x for x in self.f.did if x[0] == "button"]), ([], []), r)
    def test_broke_he_clicks_another_chat_before_the_button(self):
        self.on(); self.f.key_works = False; self.f.swap = "Discord | @xX_dark_Xx"; r = self.t("call Nova_7 on discord"); self.assertFalse(r["ok"]); self.assertEqual(self.f.rang, [])
    def test_broke_two_steps_are_not_about_the_pc(self):
        store.meta("pc_call_press", True)
        for s in ("find sam's number and call sam", "google sam's pizza and call sam", "open spotify and call sam", "open spotify and call mom", "find leads in tampa and call them", "start a focus session and play lofi", "show me my tasks and read them to me", "start my day and open my planner", "read my emails and call the client", "find my next call and open the brief"): self.assertIsNone(tools_win.parts(s), s)
        for s in ("open spotify and turn it up", "open chrome and put it on the left", "open spotify and call Nova_7 on discord", "open my downloads and take a screenshot", "on my pc find the invoice and open spotify"): self.assertTrue(tools_win.parts(s), s)
        self.assertEqual(self.f.rang, [])
    def test_broke_no_address_out_of_a_plan(self):
        c = {**ME, "mission": "m1", "step": 1}
        with mock.patch.object(M, "browse", lambda u: self.fail(u)):
            for n, a in (("pc_window", {"how": "front", "what": "his-notes.example.com"}), ("pc_side", {"a": "his-notes.example.com", "b": "spotify"})):
                with self.assertRaises(tools.Refused): tools.TOOLS[n]["run" if "run" in tools.TOOLS[n] else "fn"](c, **a)
    def test_broke_no_letters_into_money_and_passwords(self):
        for e, t in (("TradingView.exe", "NQ1! 21,545.25 \u25b2 +0.33%"), ("chrome.exe", "NQ1! 21,545.25 +0.33% - Google Chrome"), ("KeePassXC.exe", "mine"), ("Bitwarden.exe", "Vault"), ("chrome.exe", "Robinhood - Google Chrome"), ("chrome.exe", "Chase Online - Google Chrome"), ("chrome.exe", "Log On - Wells Fargo"), ("node.exe", "npm")): self.assertTrue(hands.shut({"exe": e, "title": t, "kind": "ConsoleWindowClass" if e == "node.exe" else "W"}), (e, t))
        for e, t in (("notepad.exe", "letter.txt - Notepad"), ("Obsidian.exe", "Ideas - My Vault - Obsidian"), ("chrome.exe", "Hey! 5 tips for more sales - Google Chrome"), ("Discord.exe", "Discord | @Nova_7"), ("chrome.exe", "Inbox (3) - Gmail - Google Chrome")): self.assertFalse(hands.shut({"exe": e, "title": t, "kind": "W"}), (e, t))
        self.assertIn("IsPassword", hands.FIELD)
    def test_broke_a_console_by_its_kind(self):
        self.f.add("node.exe", "npm run dev", "ConsoleWindowClass", front=True); self.f.add("git.exe", "log", "CASCADIA_HOSTING_WINDOW_CLASS"); self.t("minimize everything"); self.assertFalse(self.f.w("node")["min"]); self.assertFalse(self.t("type rm x")["ok"]); self.assertEqual(self.f.text, {})
    def test_broke_him_is_no_name(self):
        self.on(); self.f.PEOPLE = {**self.f.PEOPLE, "Himmel": "444444444444444444"}
        for s in ("call him on discord", "call her on discord", "call them on discord", "call somebody on discord", "tell him on discord that I am late"): r = self.t(s); self.assertFalse(r["ok"], s); self.assertFalse(r.get("approval"), s)
        self.assertEqual((self.f.rang, self.f.text, store.meta("pc_call_names")), ([], {}, None))
    def test_broke_two_people_are_two_people(self):
        self.assertNotEqual(dial.plain("\u0410\u043b\u0435\u043a\u04417"), dial.plain("\u0411\u043e\u0440\u0438\u04417")); self.on("nova.7"); r = self.t("call Nova_7 on discord"); self.assertEqual(self.f.rang, [], r); self.assertIn("nova.7", r["say"])
        self.on("Nova_7"); self.assertTrue(self.t("call nova 7 on discord")["rings"]); self.f.in_call = False; self.f.w("discord")["title"] = "Discord | Nova_7"; self.assertEqual(self.f.rang, ["Nova_7"])
        with mock.patch.object(self.f, "PEOPLE", {}): r = self.t("call Nova_7 on discord"); self.assertEqual(self.f.rang, ["Nova_7"], r); self.assertEqual(dial.hand({"job": "call", "find": "Nova_7", "expect": ["Nova_7"]})["why"], "search"); self.assertEqual(self.f.rang, ["Nova_7"])
    def test_broke_an_old_yes_does_nothing(self):
        r = self.asked("type hello in notepad"); late = desk.stamp() + 700e3
        with mock.patch.object(desk, "stamp", lambda: late): self.assertIn("too old", self.yes(r)["say"])
        r = self.asked("type hello in notepad"); store.meta("stop", True); self.assertFalse(self.yes(r)["ok"]); store.meta("stop", False); self.asked("type hello in notepad"); self.assertEqual(self.f.text, {})
    def test_broke_after_a_no_he_can_ask_again(self):
        r = self.asked("type hello in notepad"); server.approve(r["approval"], False); r = self.asked("type hello in notepad"); self.assertTrue(self.yes(r)["ok"]); self.assertEqual(self.f.text, {"notepad.exe": "hello"})
        r = self.asked("call Nova_7 on discord"); server.approve(r["approval"], False); r = self.t("call K1 TRX9 on discord"); self.assertFalse(r.get("approval")); self.assertIn("Press the phone", r["say"]); self.assertEqual(self.f.rang, [])
    def test_broke_close_calculator_closes_only_that(self):
        for t in ("Calculator", "Settings", "Photos"): self.f.add("ApplicationFrameHost.exe", t)
        self.assertIn("Calculator is closed", self.t("close calculator")["say"]); self.assertEqual([w["title"] for w in self.f.L if w["exe"] == "ApplicationFrameHost.exe"], ["Settings", "Photos"])
    def test_broke_everyday_sentences_are_left_alone(self):
        for s in ("put on my list milk", "put on my to do list call Sam", "play therapist", "play the angry customer", "play twenty questions", "play my briefing", "play my voicemail", "put on hold the cedar job", "play around with the numbers", "show me june and july side by side", "compare claude and gpt side by side", "put lunch next to dinner", "go to my calendar", "go to settings", "focus on mail", "i can't hear you", "i need to get ready for work", "i need to call nova on discord", "type faster", "type this up", "type an email to sam", "dm me the details", "write a post on discord about the launch"):
            x = tools_win.hear(s); self.assertFalse(x and x[0].startswith("pc_") and x[0] != "pc_no", (s, x))
        for s, n in (("play lofi beats", "pc_music"), ("put notepad and spotify side by side", "pc_side"), ("go to spotify", "pc_window"), ("i can't hear the music", "pc_volume"), ("type see you at noon", "pc_type"), ("i need you to lock my pc", "pc_lock"), ("dm Nova_7 see you", "pc_message"), ("call the_rock on discord", "pc_call")): self.assertEqual((tools_win.hear(s) or [0])[0], n, s)


for n in [n for n in dir(kit.PC) if n.startswith("test_")]: setattr(Desk, n, None)          # those run in their own file
if __name__ == "__main__": unittest.main(warnings="ignore")
