"""python3 -m unittest tests.test_core_mind   JARVIS's mind with a pretend `claude` command (no internet, no plan used): routes, privacy, no trade calls, timeout, stop, cap, simulations, cards, guesses.
The live routes were asked for real by hand: docs/os/MIND.md. `python3 tests/test_core_mind.py fake` IS the pretend command (tests/test_core_mind.cjs uses it too)."""
import datetime, json, os, pathlib, sys, tempfile, threading, time, unittest, unittest.mock

if __name__ == "__main__" and sys.argv[1:2] == ["fake"]:
    d = json.loads(sys.stdin.readline())["message"]["content"]; q = d[-1]["text"]; h = pathlib.Path(os.environ["OLYMPUS_HOME"]); say = lambda **k: print(json.dumps(k), flush=True)
    with open(h / "fake.log", "a") as f: f.write(json.dumps({"argv": sys.argv[2:], "asked": q, "picture": len(d) > 1, "paid": "ANTHROPIC_API_KEY" in os.environ}) + "\n")
    last = q.rsplit("His question: ", 1)[-1]; say(type="system", subtype="init", apiKeySource="none"); end = lambda t, bad=False: say(type="result", is_error=bad, result=t, total_cost_usd=.01)
    if "slowly" in last: time.sleep(60)
    if "signed out" in last: end("Invalid API key. Please run /login", True); sys.exit(1)
    if "used up" in last: end("You have reached your usage limit", True); sys.exit(1)
    say(type="assistant", parent_tool_use_id=None, message={"model": "pretend", "content": []})
    if "WebSearch" in sys.argv: say(type="user", message={"content": [{"type": "tool_result", "content": 'Links: [{"title":"Real page","url":"https://real.example/a"},{"title":"Other","url":"https://other.example/b"}]'}]})
    end("A window with a chart." if len(d) > 1 else '[{"q":"What is interest?","a":"Money paid for borrowing."},{"q":"","a":"x"}]' if "JSON array" in last else "It is 4 percent [here](https://real.example/a), says [this](https://invented.example/x)." if "rate" in last
        else "The market is calm. Buy 2 contracts of NQ now. Wait for the news." if "nq" in last.lower() else "Pretend answer to: " + last[:200]); sys.exit()

HOME = pathlib.Path(tempfile.mkdtemp()); os.environ["OLYMPUS_HOME"] = str(HOME); sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))
BIN = pathlib.Path(tempfile.mkdtemp()); (BIN / "claude").write_text(f'#!/bin/sh\nexec "{sys.executable}" "{pathlib.Path(__file__).resolve()}" fake "$@"\n'); (BIN / "claude").chmod(0o755); os.environ["PATH"] = f"{BIN}{os.pathsep}{os.environ['PATH']}"
from core import brain, store, tools, tools_sim
tools.load(); run = lambda n, **a: tools.call(n, a); day = lambda n: (datetime.date.today() + datetime.timedelta(days=n)).isoformat()
def log(): f = HOME / "fake.log"; return [json.loads(l) for l in f.read_text().splitlines()] if f.exists() else []


@unittest.skipIf(os.name == "nt", "the pretend command is a shell file")
class Mind(unittest.TestCase):
    def setUp(self): p = unittest.mock.patch("core.web.get", side_effect=tools.Refused("No network in this test.", "no_connection")); p.start(); self.addCleanup(p.stop); was = os.environ["OLYMPUS_HOME"]; self.addCleanup(os.environ.__setitem__, "OLYMPUS_HOME", was); os.environ["OLYMPUS_HOME"] = str(HOME); brain.PAST.clear(); store.meta("stop", None); store.meta("brain.private", None); store.meta("brain.used", None); store.meta("brain.cap", None); (HOME / "fake.log").unlink(missing_ok=True)

    def test_a_question_goes_to_claude_and_says_so(self):
        os.environ["ANTHROPIC_API_KEY"] = "x"; self.addCleanup(os.environ.pop, "ANTHROPIC_API_KEY"); r = brain.ask("Why is the sky blue?"); l = log()[0]; a = l["argv"]
        self.assertEqual(("claude", None, "pretend", []), (r["route"], r["cost"], r["model"], r["sources"])); self.assertIn("your own plan", r["from"]); self.assertFalse(l["paid"], "a paid key is never used"); self.assertEqual("", a[a.index("--tools") + 1], "no tools at all"); self.assertNotIn("Why is the sky", " ".join(a))
        brain.ask("And at night?"); self.assertIn("Why is the sky blue?", log()[1]["asked"]); brain.ask("And at night?", "friday"); self.assertNotIn("sky", log()[2]["asked"], "each agent has its own talk")
    def test_only_pages_really_found_are_sources(self):
        r = brain.ask("What is the current interest rate in Freedonia?"); self.assertEqual(["https://real.example/a"], [s["url"] for s in r["sources"]]); self.assertNotIn("http", r["say"]); self.assertEqual("web", r["kind"])
    def test_his_own_data_never_leaves(self):
        store.put("task", {"title": "Call the printer", "status": "open", "due": ""}); store.put("contact", {"name": "Oak Barber (sample)"}, scope="sample")
        for q, want in (("what should I do today", "printer"), ("how much room does ATLAS have", "ATLAS"), ("find oak barber", "sample"), ("how are my accounts", "room")): r = brain.ask(q); self.assertEqual("this computer", r["route"], q); self.assertIn(want, r["say"])
        self.assertNotIn("BLITZ", brain.ask("how are my accounts")["say"].upper()); self.assertEqual([], log())
    def test_private_waits_for_him_and_a_code_never_goes(self):
        for q in ("is my rent too high for my salary?", "write to sam@shop.example", "why does my bank charge me?"): r = brain.ask(q); self.assertEqual(("kept", True), (r["route"], r["can_send"]), q)
        self.assertEqual("kept", run("poke_holes", plan="I stop paying my rent and use my savings")["route"]); r = brain.ask("my bank password is hunter2", context={"send": True}); self.assertEqual(("kept", False), (r["route"], r["can_send"])); self.assertEqual([], log())
        self.assertEqual("claude", run("ask_anything", question="is my rent too high?", send=True)["route"]); brain.ask("Why is the sky blue?"); self.assertNotIn("rent", log()[-1]["asked"], "a private one is not carried along"); store.meta("brain.private", True); self.assertEqual("claude", brain.ask("is my rent too high?")["route"])
        self.assertFalse(tools.call("ask_anything", {"question": "is my rent too high?", "send": True}, "jarvis", mission="m1")["ok"], "a mission cannot send it for him")
    def test_no_trade_orders_in_or_out(self):
        for q in ("buy 1 MNQ", "arm atlas", "turn trading back on", "move my stop to 21000", "please flatten the position"): self.assertEqual("refused", brain.ask(q)["route"], q)
        self.assertEqual([], log()); s = brain.ask("what is going on with NQ?")["say"]; self.assertNotIn("Buy 2", s); self.assertIn("decision is yours", s)
    def test_timeout_stop_signed_out_and_used_up_are_said_plainly(self):
        was = brain.LIMIT["quick"]; brain.LIMIT["quick"] = 1; t = time.time(); r = brain.ask("answer slowly please"); brain.LIMIT["quick"] = was; self.assertEqual("none", r["route"]); self.assertIn("1 seconds", r["say"]); self.assertLess(time.time() - t, 8)
        self.assertIn("sign in", brain.ask("are you signed out")["say"]); self.assertIn("reached its limit", brain.ask("is it used up")["say"]); self.assertEqual("page", brain.ask("is it used up", context={"page_key": True})["route"])
        threading.Timer(1.2, store.meta, ("stop", True)).start(); t = time.time(); r = run("ask_anything", question="answer slowly please"); self.assertEqual((False, "stopped"), (r["ok"], r["kind"])); self.assertLess(time.time() - t, 8)
    def test_a_loop_cannot_eat_his_plan(self):
        store.meta("brain.cap", 2); brain.ask("One?"); brain.ask("Two?"); self.assertEqual("limit", run("ask_anything", question="Three?")["kind"]); self.assertEqual(2, len(log())); self.assertEqual("simulation", brain.ask("odds of 3 heads in 5 flips")["route"], "sums still work")
    def test_no_claude_here(self):
        was = brain.claude_path; brain.claude_path = lambda: None; self.addCleanup(setattr, brain, "claude_path", was); r = brain.ask("Why is the sky blue?"); self.assertEqual("none", r["route"]); self.assertIn("not on this computer", r["say"]); self.assertFalse(run("poke_holes", plan="sell socks")["ok"])
    def test_gpt_waits_for_his_yes(self):
        had = {k: tools.TOOLS.pop(k) for k in ("ask_gpt",) if k in tools.TOOLS}; self.addCleanup(tools.TOOLS.update, had)
        tools.tool("ask_gpt", "Ask GPT", "Research", "ask", {"goal": {"type": "string"}}, need=["goal"])(lambda ctx, goal: {"say": "GPT: " + goal}); self.addCleanup(tools.TOOLS.pop, "ask_gpt", None)
        r = brain.ask("ask gpt why cats purr"); self.assertEqual("waiting", r["route"]); self.assertEqual("why cats purr", store.get(r["approval"])["args"]["goal"]); self.assertEqual([], log())
    def test_a_picture(self):
        r = run("look_at_picture", picture="data:image/jpeg;base64,/9j/AAAA", question="what is this?"); self.assertIn("window", r["say"]); self.assertTrue(log()[0]["picture"]); self.assertFalse(run("look_at_picture", picture="R0lGODlh")["ok"]); self.assertFalse(tools.call("look_at_picture", {"picture": "/9j/AAAA"}, "jarvis", mission="m1")["ok"])

    def test_simulations_match_the_exact_maths_and_repeat(self):
        for q, want in (("odds of 3 heads in 5 flips", .5), ("odds of exactly three heads in five flips", .3125), ("odds of rolling a 7 with two dice", 1 / 6), ("chance of at least one six in four rolls", 1 - (5 / 6) ** 4)):
            r = run("simulate", about=q); self.assertAlmostEqual(want, r["exact"], 6, q); self.assertAlmostEqual(want, r["tried"], delta=.04, msg=q); self.assertEqual(r, run("simulate", about=q))
        for q in ("simulate saving $300 a month for 2 years", "simulate the 50k eval", "simulate 10 calls a day"):
            r = run("simulate", about=q); self.assertTrue(r["ok"], r); self.assertIn("a model", r["say"]); self.assertIn("You can change", r["say"]); self.assertEqual(4, len(r["bands"])); self.assertTrue(r["paths"] and r["visual"]); self.assertEqual(r["say"], run("simulate", about=q)["say"])
    def test_a_debt_ends_when_the_formula_says(self):
        r = run("simulate", about="simulate a $4,000 debt at 24% and paying $250 a month"); self.assertRegex(r["say"], r"\b(19|20|21)\b")
    def test_account_rules_come_from_the_rules_file(self):
        P = tools_sim.plans(); self.assertEqual((3000, 2000), (P["Builder 50K"]["target"], P["Builder 50K"]["room"])); self.assertEqual({"Builder 50K": 91.8, "Builder 25K": 63}, {k: P[k]["price"] for k in ("Builder 50K", "Builder 25K")})
        lo, hi = (run("sim_account", win=w)["odds"]["Passes"] for w in (30, 65)); self.assertLess(lo, hi); self.assertIn("not a size to use", run("sim_account")["say"])
        r = run("sim_account", win=1, risk=1000, days=20); self.assertGreater(r["odds"]["Fails"], .99)
    def test_spoken_money_and_dates(self):
        for q in ("simulate saving 400 dollars a month for 2 years", "simulate saving $400 a month for 2 years", "simulate saving 0.4k dollars a month for 2 years"): self.assertEqual(("sim_money", {"months": 24, "income": 400}), tools_sim.from_words(q), q)
        self.assertEqual(4000, tools_sim.from_words("simulate a 4,000 dollar debt at 24 percent and paying 250 bucks a month")[1]["debt"])
        for q in ("When is the next Fed meeting?", "when does the stock market open", "how much is a Mac mini", "what's the latest on bitcoin"): self.assertTrue(brain.WEB.search(q), q)
        for q in ("why is the sky blue", "when I was young I liked math", "what is a fair price for a haircut business plan"): self.assertFalse(brain.WEB.search(q), q)

    def test_words_it_should_leave_alone(self):
        for q in ("what is the capital of France", "what if I moved to 2 bedrooms"): self.assertIsNone(tools_sim.from_words(q), q)
        self.assertFalse(run("simulate", about="simulate my life")["ok"]); self.assertFalse(run("sim_money", start=float("nan"))["ok"])

    def test_cards_come_back_later_when_he_knows_them(self):
        r = run("ask_anything", question="make me cards about interest"); self.assertEqual(("cards_make", 1), (r["tool"], len(r["ids"]))); c = run("card_next"); self.assertEqual("Money paid for borrowing.", c["back"])
        self.assertEqual(day(1), run("card_done", id=c["id"], knew=True)["due"]); store.put("memory", {"due": day(0)}, id=c["id"]); self.assertEqual(day(3), run("card_done", id=c["id"], knew=True)["due"]); self.assertEqual(day(1), run("card_done", id=c["id"], knew=False)["due"]); self.assertEqual(0, run("card_next")["left"])
        run("cards_make", topic="interest"); self.assertEqual(1, len(store.find("memory", card=True)), "made twice, kept once")
    def test_guesses_are_counted_honestly(self):
        a = run("ask_anything", question="I'm 80% sure the first client signs in 20 days"); self.assertEqual("guess_add", a["tool"]); run("ask_anything", question="I'm 80% sure the first client signs in 20 days"); self.assertEqual(1, len(store.find("decision", guess=True))); self.assertIn("No guess", run("guess_check")["say"])
        store.put("decision", {"check": day(0)}, id=a["id"]); self.assertEqual(1, len(run("guess_check")["due"])); run("guess_close", id=a["id"], came_true=True); r = run("guess_check"); self.assertIn("Under 10", r["say"]); self.assertEqual(100, r["rows"][0]["value"])
    def test_what_a_call_is_worth(self): r = run("call_worth"); self.assertGreater(r["hour"], r["one"]); self.assertIn("estimates", r["say"])


if __name__ == "__main__": unittest.main()
