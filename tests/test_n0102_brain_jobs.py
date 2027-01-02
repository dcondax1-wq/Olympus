"""BRAIN 2027-01-02: "find out X while I do something else", "and get back to me", "tell me when you are done": a job beside his day; everything that only sounds like one stays what it was.      python tests/test_n0102_brain_jobs.py"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from core import jobs
ok = bad = 0
def is_(n, v, x=None):
    global ok, bad
    if v: ok += 1
    else: bad += 1; print("FAIL", n, "->", repr(x)[:300])

for t, topic in [("find out the best free invoicing app while i do something else and tell me later", "the best free invoicing app"), ("find out the best free invoicing app and get back to me", "the best free invoicing app"), ("look into dog breeds for a small apartment and let me know when you're done", "dog breeds for a small apartment"),
                 ("research standing desks, tell me when you are done", "standing desks"), ("compare roth and 401k and come back to me later", "compare roth and 401k"), ("can you research e-bikes for me while i work on something else", "e-bikes"), ("look up flights to rome, no rush", "flights to rome"), ("Find out which phone has the best camera. Take your time.", "which phone has the best camera"),
                 ("jarvis figure out the cheapest way to ship a couch and report back to me when its done", "the cheapest way to ship a couch"), ("find me a good standing desk while i cook", "a good standing desk"), ("research solar panels while im doing other stuff", "solar panels"), ("dig into how airbnb taxes work and get back to me with what you find", "how airbnb taxes work")]:
    d = jobs.parse(t); is_(t, d and d.get("do") == "look" and d["what"].lower() == topic and not d["when"] and d["where"] == "here", d)
for t in ["let me know when it rains", "tell me later", "what is the capital of peru and tell me later", "remind me later to call mom", "get back to me", "take your time", "no rush", "find a podcast to listen to while i cook", "look up what to eat while i train", "find out how many calories i burn while i work", "call the bank and get back to me", "what should i do while i work on something else", "set a timer while i cook", "play music while i work", "tell me when you are done", "did the client get back to me", "write to the client that he should get back to me"]:
    d = jobs.parse(t); is_("no job: " + t, d is None, d)
for t, k in [("buy me a desk and get back to me", "pay"), ("find a cheap desk and buy it while i do something else", "pay"), ("look up my client and email him, no rush", "send"), ("research nq and short it while i do something else", "trade"), ("find old files and delete them, get back to me", "wipe")]:
    d = jobs.parse(t); is_("stays shut: " + t, d is None or d.get("bad") == k, d)
for t in ["every sunday at 6 give me a summary of my week", "every sunday at 6 make me a summary of my week", "give me a summary of my week every sunday at 6"]:
    d = jobs.parse(t); is_(t, d and d["do"] == "own" and d["what"] == "week" and d["when"] and d["when"] == {"every": "sun", "at": "18:00"}, d)
is_("a morning stays a morning", jobs.parse("every monday morning at 6 make me a list of what i have to do")["when"]["at"] == "06:00" and jobs.parse("every monday at 6am make me a list of what i have to do")["when"]["at"] == "06:00" and jobs.parse("every monday at 9 make me a list of what i have to do")["when"]["at"] == "09:00")
print(f"{ok} ok, {bad} bad"); sys.exit(1 if bad else 0)
