"""Pretend hands for the Windows PC (core/win/hands.py: now): windows in a pile, a Discord that finds people, opens links and rings, a Spotify, sound, a clipboard, and a clock that does not wait.
No tests in here: tests/test_p0101_pchands_jobs.py uses it, and the older tests of the PC (test_n0101_pc_jobs, n0101_pc_pretend, test_breakers_pc) get their hands from it."""
import re, time
from core.win import hands


class Clock:
    """time without waiting: sleep() only moves the clock"""
    def __init__(self): self.on = 0.0
    def sleep(self, s): self.on += s
    def monotonic(self): self.on += .001; return self.on
    def time(self): return time.time() + self.on
    def __getattr__(self, n): return getattr(time, n)


class Fake(hands.Hands):
    PEOPLE = {"Nova_7": "111111111111111111", "xX_dark_Xx": "222222222222222222", "K1 TRX9": "333333333333333333"}
    def __init__(self, *W):
        self.L, self.n, self.did, self.rang, self.clip, self.loud, self.in_call, self.text, self.locked, self.find, self.apps, self.top, self.playing = [], 100, [], [], "", [50, False], False, {}, 0, None, {"discord", "spotify"}, [("chrome.exe", 38), ("NinjaTrader.exe", 9)], "Spotify Free"
        self.key_works, self.unsaved, self.steal, self.stuck, self.cursor, self.note = True, set(), None, set(), "", True
        for w in W: self.add(*w)
    def add(self, exe, title, kind="W", front=False, **k): self.n += 1; w = {"id": self.n, "exe": exe, "title": title, "kind": kind, "x": 60, "y": 60, "w": 900, "h": 600, "min": False, "max": False, **k}; self.L.insert(0 if front else len(self.L), w); return w
    def w(self, exe): return next((w for w in self.L if w["exe"].lower() == (exe + ".exe").lower()), None)
    # ---- what Windows does
    def windows(self): return [{**w, "front": not i and not w["min"]} for i, w in enumerate(self.L) if w["title"]]
    def front(self): return next(iter(w for w in self.windows() if not w["min"]), None)
    def there(self, w): return any(x["id"] == w["id"] and x["exe"] == w["exe"] for x in self.L)
    def real(self, w): return next(x for x in self.L if x["id"] == w["id"])
    def screens(self): return [{"x": 0, "y": 0, "w": 1920, "h": 1040, "main": True}, *([{"x": 1920, "y": 0, "w": 1280, "h": 984, "main": False}] if getattr(self, "two", False) else [])]
    def up(self, w): r = self.real(w); self.L.remove(r); self.L.insert(0, r); r["min"] = False
    def place(self, w, x, y, wide, high, back=False):
        if hands.leave(w) or not self.there(w) or w["exe"] in self.stuck: return False
        self.real(w).update(x=x, y=y, w=wide, h=high, min=False, max=False); self.did.append(("place", w["exe"])); return True
    def show(self, w, how):
        if hands.leave(w) or not self.there(w): return False
        r = self.real(w); r["min"], r["max"] = how == "min", how == "max"; self.did.append((how, w["exe"])); return True
    def focus(self, w, wait=1):
        if hands.leave(w) or not self.there(w) or w["exe"] in self.stuck: return False
        self.up(w); return True
    def close(self, w):
        if hands.leave(w) or not self.there(w): return False
        self.did.append(("close", w["exe"])); w["exe"] in self.unsaved or self.L.remove(self.real(w)); return True
    def press(self, w, keys):
        f = self.front(); K = keys.split("+")
        if not f or f["id"] != w["id"] or hands.leave(f) or "alt" in K or not all(k in hands.VK for k in K): return False
        self.did.append(("key", w["exe"], keys)); r = self.real(w)
        if re.match("discord", w["exe"], re.I):
            if keys == "ctrl+k": self.find = ""
            elif keys == "esc": self.find = None
            elif keys == "enter" and self.find is not None:
                q = re.sub(r"[^a-z0-9]", "", self.find.lower()); self.find = None; n = next((n for n in self.PEOPLE if q and re.sub(r"[^a-z0-9]", "", n.lower()).startswith(q[:3])), None)
                if n: r["title"] = f"Discord | @{n}"
            elif keys == "ctrl+'" and self.key_works and "@" in r["title"]: self.ring(r)
        if self.steal: self.add(*self.steal, front=True); self.steal = None
        return True
    def ring(self, r): self.rang.append(r["title"].split("@")[1]); self.in_call = True
    def type(self, w, text):
        if hands.shut(w): return "no"
        f = self.front()
        if not f or f["id"] != w["id"] or hands.shut(f): return "moved"
        if self.find is not None: self.find += text
        else: self.text[w["exe"]] = self.text.get(w["exe"], "") + text
        return "ok"
    def media(self, what): self.did.append(("media", what)); s = self.w("spotify"); s and what in ("next", "back") and s.update(title={"next": "Song B - K1", "back": "Song A - K1"}[what]); return True
    def button(self, w, names, words="", seconds=5, look=False, title=""):
        if hands.leave(w) or not self.there(w): return False
        if look: return "Disconnect" in names and self.in_call
        if getattr(self, "swap", None): self.real(w)["title"] = self.swap; self.swap = None          # he clicks another chat while Windows still looks for the button
        if title and self.real(w)["title"] != title: return False
        self.did.append(("button", w["exe"], names[0], words))
        if "Disconnect" in names and self.in_call: self.in_call = False; return True
        if "Start Voice Call" in names and not self.in_call and "@" in self.real(w)["title"] and getattr(self, "offers", True): self.ring(self.real(w)); return True
        if names == ["Play *"] and words in getattr(self, "songs", ()): self.real(w)["title"] = f"{words.title()} - Some One"; return True
        return False
    def field(self, want="", seconds=2): return self.cursor or ("search" if self.find is not None else "text")
    def volume(self, to=None, mute=None):
        if self.loud is None: return None
        if to is not None: self.loud[0] = to
        if mute is not None: self.loud[1] = mute
        return tuple(self.loud)
    def mic(self, program): return self.in_call if self.note else None
    def copy(self, text): self.clip = text; return True
    def lock(self): self.locked += 1; return True
    def knows(self, kind): return kind in self.apps
    def busiest(self, seconds=1): return self.top
    def link(self, url):
        """box.link: what Discord and Spotify do with their own addresses"""
        self.did.append(("link", url)); i = (re.search(r"@me/(\d+)$", url) or [0, ""])[1]
        if url.startswith("spotify"): w = self.w("spotify") or self.add("Spotify.exe", "Spotify Free"); self.up(w); return
        w = self.w("discord") or self.add("Discord.exe", "Friends - Discord"); n = next((n for n, k in self.PEOPLE.items() if k == i), None); self.up(w)
        if n: self.real(w)["title"] = f"(2) Discord | @{n}"


def put(case, f=None):
    """these hands for one test"""
    from unittest import mock
    from core import tools_mac as M
    from core.win import box, desk, dial
    f, c = f or Fake(), Clock(); f.cpu = 12
    for p in (mock.patch.object(hands, "now", f), mock.patch.object(dial, "time", c), mock.patch.object(desk, "time", c), mock.patch.object(M, "cpu", lambda: f.cpu), mock.patch.object(box.Box, "link", lambda self, url: f.link(url))): p.start(); case.addCleanup(p.stop)
    return f
