"""A pretend Mac for tests: the same questions and answers as core/mac/hands.py, with windows, displays, a player and a battery that only exist here."""
from unittest import mock


class Pretend:
    on = True
    def __init__(self):
        self.L = [dict(app="Pages", title="Garden proposal", x=100, y=100, w=900, h=700, min=False, doc="", front=True), dict(app="Safari", title="Website preview", x=0, y=30, w=1000, h=800, min=False, doc="", front=False), dict(app="Notes", title="Call notes", x=300, y=200, w=500, h=500, min=True, doc="", front=False)]
        self.D = [dict(name="Built-in", main=True, x=0, y=25, w=1440, h=850), dict(name="Studio Display", main=False, x=1440, y=0, w=2560, h=1400)]
        self.A = {"Pages": "/Applications/Pages.app", "TextEdit": "/System/Applications/TextEdit.app", "Safari": "/Applications/Safari.app", "Notes": "/System/Applications/Notes.app", "Numbers": "/Applications/Numbers.app", "Spotify": "/Applications/Spotify.app"}
        self.opened, self.mark, self.paste, self.play, self.vol, self.batt, self.out, self.ran = [], {"app": "Notes", "text": ""}, {}, [dict(app="Spotify", state="playing", track=dict(title="Blue Hour", artist="The Invented Band", album="Evening", long=200))], {"level": 50, "muted": False}, {"percent": 62, "charging": False, "left": 190}, [dict(id=1, name="MacBook Speakers", on=True), dict(id=2, name="AirPods Pro", on=False)], []
        self.P = [dict(pid=400 + i, cpu=2.0, mb=300, since=7200, name=a, path=f"{self.A[a]}/Contents/MacOS/{a}") for i, a in enumerate(("Pages", "Safari", "Notes"))]
        self.E, self.R, self.S, self.B, self.alive, self.cloud, self.cuts = [dict(name="Safari", power=31.0), dict(name="Pages", power=4.2)], [], [], None, True, set(), set()
        self.typed, self.field, self.bright = [], "ok", []
    def windows(self): return [dict(w) for w in self.L]
    def place(self, L):
        out = []
        for g in L:
            W = [w for w in self.L if w["app"] == g["app"] and w["title"] == g["title"]]; w = W[g.get("nth") or 0] if len(W) > (g.get("nth") or 0) else None
            if w and "min" in g: w["min"] = bool(g["min"])
            if w and g.get("w"): w.update({k: g[k] for k in "xywh"})
            if w and g.get("front"): [x.update(front=False) for x in self.L]; w["front"] = True
            out.append(w and [w[k] for k in "xywh"])
        return out
    def displays(self): return [dict(d) for d in self.D]
    def openers(self, path): return {"all": [self.A["TextEdit"], self.A["Pages"], "/Applications/Old Editor.app"], "first": self.A["Pages"]} if "." in path.rsplit("/", 1)[-1] else {"all": [], "first": ""}
    def open(self, path, app=""):
        self.opened.append((str(path), app)); a = app or ("Pages" if "." in str(path).rsplit("/", 1)[-1] else "Finder")
        if app in self.A or not app: self.L.append(dict(app=a, title=str(path).rsplit("/", 1)[-1], x=50, y=50, w=800, h=600, min=False, doc=str(path), front=False))
    def launch(self, app):
        n = next(k for k, v in self.A.items() if v == app); self.opened.append((app, n)); W = [w for w in self.L if w["app"] == n]; [w.update(front=False) for w in self.L]
        if W: W[0].update(front=True, min=False)
        else: self.L.append(dict(app=n, title="Untitled", x=60, y=60, w=700, h=500, min=False, doc="", front=True)); self.P.append(dict(pid=900 + len(self.P), cpu=1.0, mb=120, since=5, name=n, path=f"{app}/Contents/MacOS/{n}"))
    def apps(self): return dict(self.A)
    def marked(self): return dict(self.mark)
    def clipboard(self): return dict(self.paste)
    def players(self, do="", app=""):
        for p in self.play:
            if do and (not app or p["app"] == app): p["state"] = {"play": "playing", "pause": "paused"}.get(do, p["state"])
        return [dict(p) for p in self.play]
    def volume(self, to=None, mute=None):
        if to is not None: self.vol["level"] = to
        if mute is not None: self.vol["muted"] = mute
        return dict(self.vol)
    def outputs(self, to=None):
        for o in self.out: o["on"] = o["id"] == to if to is not None else o["on"]
        return [dict(o) for o in self.out]
    def battery(self): return self.batt and dict(self.batt)
    def energy(self): return list(self.E)
    def programs(self): return list(self.P)
    def answers(self, app): return self.alive
    def reports(self, name): return list(self.R)
    def logins(self): return [dict(x) for x in self.S]
    def backup(self): return self.B
    def shortcut(self, name, text=""): self.ran.append((name, text) if text else name); return name in self.cuts
    def has(self, name): return name in self.cuts
    def link(self, url): self.opened.append((url, "")); [w.update(front=False) for w in self.L]; self.L.insert(0, dict(app="Safari", title="NQ", x=80, y=60, w=900, h=700, min=False, doc="", front=True))
    def type(self, app, text):
        if self.field == "ok": self.typed.append((app, text))
        return self.field
    def brightness(self, to=None, by=None): self.bright.append((to, by))
    def placeholder(self, path): return str(path) in self.cloud


def on(case):
    """this test runs on the pretend Mac: -> it, to look at and to change"""
    from core.mac import hands
    p = Pretend(); q = mock.patch.object(hands, "H", p); q.start(); case.addCleanup(q.stop); return p
