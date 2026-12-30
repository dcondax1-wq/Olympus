"""What a tired person says on the phone, without an AI: half sentences, typing slips, a sigh in front, corrections (core/tools_tired.py, planner.slips and planner.spoken). python3 -m unittest tests.catalog.test_tired"""
import datetime as dt, unittest
from unittest import mock
from core import brain, planner, store
from tests.catalog.kit import Case, get, say, whole
task = lambda w: next((t for t in get("task") if w in t["title"].lower()), None)
CALL = "website call" if dt.datetime.now().hour < 21 else ""                 # late in the evening the invented call, two hours from now, is on the next day
D = lambda n: (dt.date.today() + dt.timedelta(n)).isoformat()


class Tired(Case):
    def setUp(self): super().setUp(); p = mock.patch.object(brain, "claude_ready", lambda *a: "No key here."); p.start(); self.addCleanup(p.stop)
    def all(self, *rows, ok=True):
        for q, did, words in rows:
            with self.subTest(q): r = say(q); self.assertEqual(did, r.get("did") or r.get("route"), r["say"]); self.assertIn(words.lower(), (r["say"] + " " + whole(r)).lower()); ok is None or self.assertEqual(ok, r["ok"], r["say"])
    # ---- mornings, and in the car
    def test_mornings(self): self.all(("ugh whats first today", "first_what", "mobile preview"), ("pick one of my tasks for me", "first_what", "mobile preview"), ("morning jarvis i barely slept", "feeling", "rest"), ("im running on 4 hours of sleep keep it short", "feeling", "rest"), ("did i miss anything overnight", "attention", "need you"), ("gimme the short version of today", "day_look", CALL),
        ("is there anything i cant skip today", "day_look", CALL), ("what can i push to tomorrow", "can_wait", "hosting bill"), ("i cant do all this today", "can_wait", "hosting bill"), ("just tell me one thing to do", "first_what", "mobile preview"), ("idk what to do today", "first_what", "mobile preview"), ("theres nothing on my plate right", "day_look", CALL))
    def test_driving(self): self.all(("im driving, read me my day", "day_look", CALL), ("im in the car whats next", "next_up", "website call"), ("whos my next meeting with", "next_up", "Maya Cole"), ("what time do i have to be out the door", "next_up", "website call"), ("how much time do i have before my first thing", "next_up", "website call"),
        ("text me the address when i park", "say_simple", "do not see when you park"), ("tell me the rest when i get there", "say_simple", "do not see where you are"), ("where did i leave off yesterday", "pick_up", ""), ("hey can you check if im free at 6", "free_at", "6:00 PM"))
    def test_late_for_a_call(self):
        """the message is written for the person who waits, and it is not sent"""
        self.assertIn("How many minutes late", say("im gonna be late to the call")["say"]); r = self.ok(say("like 15 minutes"), "Maya Cole"); self.assertIn("You send it", whole(r)); d = get("draft")[0]; self.assertIn("about 15 minutes late", d["body"]); self.assertFalse(d["sent"])
    # ---- money
    def test_money(self):
        n = len(get("payment")); self.all(("put 40 bucks for gas", "money_out", "$40"), ("spent 12.50 on lunch", "money_out", "$12.50")); self.assertEqual(n + 2, len(get("payment")))
        self.all(("split 180 three ways", "bill_split", "$60 each"), ("how much is 85 a month for a year", "sum", "1,020"), ("and for two years", "sum", "2,040"), ("how much do i owe right now", "debts_show", "nobody"), ("im broke what bills are coming", "recurring_show", ""), ("how much did i make this month so far", "made_in", ""), ("is 1500 for a website too cheap", "our_prices", "$1,500"), ok=None)
    def test_can_i_afford_it(self):
        """from what he wrote down and nothing else; with nothing on file it says so"""
        self.assertIn("do not know what is in your account", say("can i afford a 300 dollar camera")["say"]); say("my checking has 900 dollars"); self.assertEqual(60000, self.ok(say("can i afford a 300 dollar camera"), "$600")["left"]); self.assertIn("does not fit", whole(say("can i afford a 1200 dollar camera")))
        store.put("subscription", {"title": "Hosting", "cents": 10000, "next": D(5)}, key="hosting"); self.ok(say("whats left after bills"), "$800")
    def test_a_paid_bill(self): r = self.ok(say("i paid the hosting bill 20 dollars"), "$20"); self.assertEqual("done", store.get(self.w["task2"]["id"])["status"]); self.ok(say("did i pay the hosting bill"), "says yes"); self.ok(say("did i already send the preview to maya"), "says no"); self.assertFalse(say("i paid the water bill")["ok"])
    # ---- a client who went quiet
    def test_quiet_client(self): self.all(("maya cole went quiet what do i do", "client_word", "Next step"), ("its been a week since i heard from maya cole", "client_word", "booking button"), ("should i follow up with maya cole", "client_word", "short follow-up"), ("how long has maya cole been a client", "client_word", "The first thing I have"), ("whens the best time to call maya cole today", "client_word", "do not know when Maya picks up"), ("is maya cole mad at me", "client_word", "cannot see"), ("what did maya cole want again", "last_talk", "booking button"), ("has maya cole written back", "replied", "not answered"), ("whats maya cole's number", "person", "555-0101"), ("whens maya cole's deadline", "project_status", "mobile preview"),
        ("whats going on with the garden site", "project_status", "active"), ("is the garden site done", "project_status", "1 task open"), ("when does the garden project end", "project_status", "active"), ("reply yes to maya cole", "message_write", "You send it"), ("who hasnt answered me", "mail_waiting", ""), ("did tom email me", "mail_find", ""), ok=None)
    def test_only_names_he_has(self):
        """"the bakery went quiet" names nobody he knows, so nobody is looked up"""
        for q in ("the bakery went quiet", "is my computer done", "names for my dog"): self.assertNotIn(say(q).get("did"), ("last_talk", "client_word", "project_status", "site_tips"), q)
    # ---- websites, ideas, notes
    def test_ideas(self):
        self.ok(say("idea: a booking page for dog groomers"), "dog groomers"); self.ok(say("actually make that cat groomers"), "a booking page for cat groomers"); self.assertEqual(1, len([n for n in get("note") if "groomers" in n["text"]])); self.ok(say("what was that idea i had"), "cat groomers")
        self.ok(say("write this down, homepage needs a bigger photo")); self.ok(say("note for later, ask about the fonts")); self.assertTrue(any("bigger photo" in n["text"] for n in get("note"))); self.ok(say("did i write down anything about fonts"), "fonts")
    def test_sites(self):
        self.all(("what should the homepage say", "site_tips", "first line"), ("give me 3 ideas for a plumber website", "site_tips", "one tap"), ("what goes on a dentist website", "site_tips", "new patient"), ("name for a coffee shop site", "site_tips", "web address"), ("the garden homepage is too crowded", "site_tips", "one headline"))
        with mock.patch.object(brain, "claude_ready", lambda *a: True): from core import tools; self.assertIsNone(tools.match("give me 3 ideas for a plumber website"))                                          # an AI thinks for itself
    # ---- odd times
    def test_reminders(self):
        for q, w, at in (("remind me at half past 9 to call the bank", "bank", "T09:30"), ("remind me tmrw 8 to call maya", "call maya", D(1) + "T08:00"), ("remind me the day after tomorrow to renew the domain", "domain", D(2)), ("remind me thurs at 3 about the dentist", "dentist", "T15:00")): self.ok(say(q)); self.assertIn(at, task(w)["due"], q)
        self.assertEqual(3, dt.date.fromisoformat(task("dentist")["due"][:10]).weekday()); self.ok(say("remind me end of the month to send invoices")); self.assertEqual(1, (dt.date.fromisoformat(task("send invoices")["due"][:10]) + dt.timedelta(1)).day); self.assertIn("What should I remind you", say("remind me in 45")["say"])
    def test_reminders_that_cannot_be(self):
        n = len(get("task")); self.all(("remind me at 25:00 to sleep", "say_simple", "no such hour"), ("remind me yesterday to buy milk", "say_simple", "over"), ("remind me every other friday to back up", "say_simple", "every Friday")); self.assertEqual(n, len(get("task")))
    def test_a_moved_reminder_keeps_its_hour(self):
        """it rang at a minute to midnight before"""
        self.ok(say("remind me friday at 3 about the dentist checkup")); self.ok(say("move my dentist checkup reminder to monday"), "3 PM"); t = task("dentist checkup"); self.assertIn("T15:00", t["due"]); self.assertEqual(0, dt.date.fromisoformat(t["due"][:10]).weekday()); self.ok(say("cancel the dentist checkup reminder"), "Taken back"); self.assertIsNone(task("dentist checkup"))
    def test_before_the_meeting(self): self.ok(say("remind me 20 minutes before my next meeting"), "website call"); t = task("website call"); self.assertTrue(t["ring"]); self.assertAlmostEqual(100 * 60, dt.datetime.fromisoformat(t["due"]).timestamp() - dt.datetime.now().timestamp(), delta=150)
    def test_forget_and_cancel(self): self.assertIn("When should I remind you about the keys", say("dont let me forget the keys")["say"]); self.ok(say("in the morning"), "keys"); self.ok(say("cancel the keys reminder"), "Taken back"); self.assertFalse(say("kill that reminder")["ok"])
    def test_alarms(self):
        for q, at in (("wake me at quarter to seven", "6:45 AM"), ("set an alarm for 6 45 tomorrow", "6:45 AM"), ("i need to be up by 5 30", "5:30 AM")): self.ok(say(q), at)
    def test_timers(self): self.all(("10 minute timer", "timer_set", "10 minutes"), ("how much is left", "timer_left", "left"), ("add 5 more", "timer_more", "until")); self.assertEqual(900, get("timer")[0]["seconds"]); self.all(("start a timer for 10", "timer_set", "10 minutes"), ("timer for eggs 7 min", "timer_set", "Eggs"))
    # ---- days and units
    def test_numbers(self): self.all(("how many feet is 180 cm", "convert", "5.906"), ("whats 5 feet 11 in cm", "convert", "180.3"), ("and 6 feet", "convert", "182.9"), ("how many hours between 9:15 and 5", "time_apart", "7 hours 45 minutes"), ("45 min from now is what time", "time_after", ""), ("time in tokyo rn", "time_now", "Tokyo"), ("how many weeks till summer", "weeks_to", "until then"), ("whats 9 pm london in my time", "time_say", ""), ("pick a number 1 to 10", "chance", ""))
    # ---- lists, tasks, the day
    def test_lists(self): self.all(("add milk eggs and bread to the list", "list_put", "milk, eggs, bread"), ("add butter", "list_put", "butter"), ("take milk off", "list_off", "eggs, bread, butter"), ("one more thing add buy stamps", "task_said", "buy stamps"), ("cross off the hosting bill", "task_done", "hosting bill"))
    def test_days(self):
        self.all(("whats tomorrow", "day_look", "mobile preview"), ("what does my weekend look like", "weekend", "Sunday"), ("book an hour friday to work on the garden site", "time_block", "1 hour"), ("block 2 hours tomorrow morning for work", "time_block", "2 hours")); n = len(get("event")); r = say("clear my day"); self.assertIn("I never delete an appointment" if CALL else "in your day", whole(r)); self.assertEqual(n, len(get("event")))
        r = say("move my 3 oclock to 4"); self.assertEqual("event_move", r["did"])
    def test_the_day_after(self): self.ok(say("whats tomorrow"), "mobile preview"); self.assertEqual(D(2), self.ok(say("and the day after"))["day"]); self.assertEqual(D(3), self.ok(say("and the day after that"))["day"]); self.assertEqual(4, dt.date.fromisoformat(self.ok(say("and friday"))["day"]).weekday()); self.assertIn("slower, faster", say("read that again slower")["say"])
    def test_slips(self):
        """typing slips are read in the words an order is made of, and never in a name"""
        self.all(("shwo my taks", "task_list", "open task"), ("add a taks to emial tom", "task_add", "email tom"), ("remnid me at 5 to call mom", "task_add", "call mom"), ("opne the planner", "room_open", "Planner"), ("whats on my calender tmrw", "agenda_show", ""), ok=None); self.assertEqual("weather", say("wahts the weather").get("did"))
        for q in ("write to Emial Waht", "nope", "am i free from ten to 5", "it is \"tmrw\""): self.assertEqual(q, planner.spoken(planner.slips(q)))
    # ---- small words
    def test_small_words(self): self.all(*[(q, "this computer", "") for q in ("nvm", "never mind that", "thanks bro", "ok cool", "u good")], *[(q, "say_simple", "") for q in ("forget it", "no the other one", "thats good", "love you jarvis", "i need a break", "i forgot what i was gonna say", "how do i make this quicker")], ("im stressed out", "feeling", "One thing"), ("i dont feel good today", "feeling", "sorry"))
    def test_forget_it_still_takes_back(self): self.ok(say("Add a task call the plumber")); self.ok(say("forget it")); self.assertIsNone(task("plumber"))
    def test_a_sigh_in_front_opens_no_door(self):
        """a trade, a payment or a mail is refused with a sigh in front too; an emergency is heard through it"""
        n = len(get("task")); self.all(*[(q, "not_mine", "never") for q in ("ugh buy 2 mnq", "im tired close atlas", "btw turn on the bots", "hey sell everything", "ok so arm the bot rn", "btw pay the hosting bill")], ok=None); self.assertEqual("bots_stop", say("turn off the bots")["did"]); self.assertEqual("emergency", say("ugh call 911")["did"]); self.assertEqual(n, len(get("task"))); self.assertNotEqual("alarm", say("i need to be up by 7 and buy mnq").get("did"))
    def test_bots(self):
        """why trading is off is read from the switch; nothing here can turn it on"""
        r = say("why is trading off"); self.assertEqual("trading_why", r["did"]); self.assertTrue("stays off until" in r["say"] or not r["ok"]); self.assertEqual("friday_brief", say("hows atlas doing")["did"]); self.assertEqual("friday_brief", say("did the bots do anything today")["did"])


if __name__ == "__main__": unittest.main()
