"""Strategy DNA: a strategy = parts. Parts can be changed, dropped, flipped and crossed; every child keeps its parents.

dna {setup:{k,..,dir}, win, side, env:[{f,op,v}], confirm, entry:{k,x?}, stop:{k,x?}, exit:{r,hold}}"""
from __future__ import annotations

import copy
import hashlib
import json

from .table import FEATURES, when

WIN = {"open": ("09:35", "10:30", "the first hour"), "am": ("09:35", "11:30", "the morning"), "mid": ("11:30", "14:00", "midday"),
       "pm": ("14:00", "15:30", "the afternoon"), "day": ("09:35", "15:30", "the cash session"),
       "london": ("03:00", "08:25", "London hours"), "asia": ("18:30", "02:00", "Asia hours")}
LV = {"pd": "yesterday's high or low", "on": "the overnight high or low", "as": "the Asia high or low", "ld": "the London high or low"}
CLOCK = ["09:35", "10:00", "10:30", "11:30", "12:00", "13:00", "14:00", "15:00"]
# setup -> (family name, parameter choices, what it is, search words for the "tested and rejected" file)
SETUPS = {
    "orb": ("Opening range", {"n": [1, 3, 6, 12]}, "a 5m close outside the first {n5} minutes' range", "ORB|opening range"),
    "orfail": ("Failed breakout", {"n": [1, 3, 6, 12]}, "a break of the first {n5} minutes' range that closes back inside", "failed break|ORB"),
    "break": ("Level break", {"lv": list(LV)}, "a 5m close through {lv}", "breakout|level break|PDH"),
    "sweep": ("Liquidity sweep", {"lv": list(LV)}, "a poke through {lv} that closes back inside on the same bar", "sweep"),
    "shift": ("Sweep then shift", {"lv": list(LV), "n": [3, 6]}, "a sweep of {lv}, then a close beyond the last {n} bars the other way", "MSS|structure shift|displacement"),
    "clock": ("Time and momentum", {"t": CLOCK[1:], "ref": ["18:00", "09:30"]}, "at {t}, the direction of the move since {ref}", "momentum|first-hour|last half hour"),
    "drift": ("Time of day", {"t": CLOCK, "sd": [1, -1]}, "at {t}, always {sdw}", "time of day|drift|overnight"),
    "fvg": ("Fair value gap", {"x": [1.0, 1.5, 2.0]}, "a three-bar gap left by a bar {x} times normal size", "FVG|fair value"),
    "box": ("Compression", {"n": [6, 12, 24], "x": [0.6, 0.8]}, "a close out of a quiet {n}-bar box", "compression|squeeze|consolidation"),
    "stretch": ("Distance from VWAP", {"x": [0.2, 0.35, 0.5]}, "price {x} of a normal day away from VWAP", "VWAP"),
    "vwap": ("VWAP pullback", {"n": [6, 12]}, "a touch of VWAP after {n} bars on one side that closes back on that side", "VWAP"),
    "bigbar": ("Big bar", {"x": [2.0, 3.0]}, "a 5m bar {x} times normal size closing at its end", "big bar|displacement|impulse"),
    "run": ("Run of bars", {"n": [4, 5, 6]}, "{n} 5m closes in a row the same way", "consecutive|in a row"),
    "high": ("New high or low", {"n": [12, 24, 48]}, "a close beyond the last {n} bars", "Donchian|breakout"),
    "gap": ("Opening gap", {"x": [0.15, 0.3, 0.5]}, "an opening gap of at least {x} of a normal day", "gap"),
}
STOPS = [{"k": "atr", "x": x} for x in (0.1, 0.15, 0.25, 0.4)] + [{"k": "bar"}, {"k": "swing"}]
HOLDS = [30, 60, 120, 0]
RS = [1.0, 1.5, 2.0, 3.0, 0]
CONFIRMS = ["none", "vwap", "volume", "trend"]
ENTRIES = [{"k": "market"}, {"k": "retrace", "x": 0.3}, {"k": "retrace", "x": 0.6}]
MAX_ENV = 3


def canon(d) -> str:
    d = copy.deepcopy(d)
    d["env"] = sorted(d["env"], key=lambda w: json.dumps(w, sort_keys=True))
    return json.dumps(d, sort_keys=True, separators=(",", ":"))


def hash_of(x) -> str:
    return hashlib.sha1((x if isinstance(x, str) else json.dumps(x, sort_keys=True, separators=(",", ":"))).encode()).hexdigest()[:12]


def base(k, win="am", dir="with", **par):
    return {"setup": {"k": k, "dir": dir, **par}, "win": win, "side": "both", "env": [], "confirm": "none",
            "entry": {"k": "market"}, "stop": {"k": "atr", "x": 0.15}, "exit": {"r": 2.0, "hold": 0}}


def start(d) -> str:
    """earliest moment the strategy can act."""
    s = d["setup"]
    if s["k"] in ("clock", "drift"):
        return s["t"]
    if s["k"] == "gap":
        return "09:35"
    return WIN[d["win"]][0]


def check(d) -> str | None:
    """None when legal, else why not. This is the look-ahead guard."""
    s = d["setup"]
    cash = s["k"] in ("orb", "orfail", "stretch", "vwap", "gap", "clock", "drift")
    if cash and d["win"] in ("asia", "london"):
        return "needs the cash session"
    if s.get("lv") == "on" and d["win"] in ("asia", "london"):
        return "the overnight range is not finished"
    if s.get("lv") in ("ld", "as") and d["win"] == "asia" or s.get("lv") == "ld" and d["win"] == "london":
        return "the level is not finished"
    if len(d["env"]) > MAX_ENV or len({w["f"] for w in d["env"]}) < len(d["env"]):
        return "too many conditions"
    for w in d["env"]:
        f = FEATURES.get(w["f"])
        if not f or "from" in f:
            return "not a condition"
        if when(f["knownAt"]) > when(start(d)):
            return "condition known too late"
    if s["k"] == "drift" and d["side"] != "both":
        return "side already set"
    return None


def complexity(d) -> int:
    return len(d["env"]) + (d["confirm"] != "none") + (d["entry"]["k"] != "market") + (d["side"] != "both") + (d["exit"]["hold"] != 0)


def cond_text(w) -> str:
    f = FEATURES.get(w["f"], {"label": w["f"], "unit": ""})
    if f["unit"].startswith("1 yes"):
        yes = (w["op"] in ("==", ">", ">=") and w["v"] in (1, 1.0, 0.5))
        return f["label"] if yes else "not " + f["label"]
    op = {">": "above", "<": "below", ">=": "at least", "<=": "at most", "==": "is", "in": "one of"}[w["op"]]
    v = f"{w['v']:g}" if isinstance(w["v"], (int, float)) else ", ".join(f"{x:g}" for x in w["v"])
    return f"{f['label']} {op} {v}"


def trigger_text(d) -> str:
    s = d["setup"]
    return SETUPS[s["k"]][2].format(**{**s, "n5": s.get("n", 0) * 5, "lv": LV.get(s.get("lv"), ""), "sdw": "long" if s.get("sd") == 1 else "short"})


def parts(d) -> dict:
    """the parts of the brief in plain words (a part that is not used says so)."""
    vol = [w for w in d["env"] if any(k in w["f"] for k in ("range", "atr", "nr7", "inside", "vol"))]
    inter = [w for w in d["env"] if w["f"].startswith("vix") or w["f"].startswith("vxn")]
    rest = [w for w in d["env"] if w not in vol and w not in inter]
    s, e, st = d["setup"], d["exit"], d["stop"]
    j = lambda ws: "; ".join(map(cond_text, ws)) or "any"      # noqa: E731
    clock = s["k"] in ("clock", "drift", "gap")
    return {
        "setup": SETUPS[s["k"]][0], "trigger": trigger_text(d), "direction": {"with": "go with it", "against": "fade it"}[s["dir"]] +
        {"both": "", "long": ", longs only", "short": ", shorts only"}[d["side"]],
        "context": j(rest), "volatility": j(vol), "intermarket": j(inter),
        "timing": ("at " + start(d) + " ET") if clock else f"{WIN[d['win']][2]} ({WIN[d['win']][0]} to {WIN[d['win']][1]} ET), first signal of the day",
        "confirmation": {"none": "none", "vwap": "price on the trade's side of VWAP", "volume": "the bar has more volume than the last 12", "trend": "the last 24 bars lean the trade's way"}[d["confirm"]],
        "entry": "market, next bar's open" if d["entry"]["k"] == "market" else f"limit, {round(d['entry']['x'] * 100)}% back into the signal bar, good for 30 minutes",
        "invalidation": {"atr": f"stop {st.get('x')} of a normal day away", "bar": "stop 1 tick beyond the signal bar", "swing": "stop 1 tick beyond the last hour's extreme"}[st["k"]],
        "exit": f"target {e['r']:g} times the risk" if e["r"] else "no target", "holding": f"out after {e['hold']} minutes" if e["hold"] else "out at 15:55 ET",
        "risk": "1 MNQ, one trade a day"}


def name(d) -> str:
    s = d["setup"]
    n = SETUPS[s["k"]][0]
    tag = {"lv": {"pd": "prior day", "on": "overnight", "as": "Asia", "ld": "London"}.get(s.get("lv")), "t": s.get("t")}
    bits = [n] + [v for v in tag.values() if v]
    if "n" in s and s["k"] in ("orb", "orfail"):
        bits.append(f"{s['n'] * 5}m")
    if s["k"] == "drift":
        bits.append("long" if s["sd"] == 1 else "short")
    elif s["dir"] == "against":
        bits.append("faded")
    if d["side"] != "both":
        bits.append(d["side"] + "s")
    if s["k"] not in ("clock", "drift", "gap"):
        bits.append({"open": "first hour", "am": "morning", "mid": "midday", "pm": "afternoon", "day": "all day", "london": "in London", "asia": "in Asia"}[d["win"]])
    return " ".join(bits) + (f" + {len(d['env'])} condition" + "s" * (len(d["env"]) > 1) if d["env"] else "")


# ------------------------------------------------------------------ evolution
def random_env(d, rng, pool):
    """pool = [(weight, cond)]: conditions that looked useful in earlier research weigh more."""
    ok = [(w, c) for w, c in pool if when(FEATURES[c["f"]]["knownAt"]) <= when(start(d)) and c["f"] not in {e["f"] for e in d["env"]}]
    if not ok:
        return None
    r = rng.random() * sum(w for w, _ in ok)
    for w, c in ok:
        r -= w
        if r <= 0:
            return dict(c)
    return dict(ok[-1][1])


def mutate(d, rng, pool):
    """one change. Returns (child, what changed in plain words) or None."""
    c = copy.deepcopy(d)
    op = rng.choice(["env+", "env+", "env+", "env-", "param", "param", "win", "stop", "stop", "exit", "exit", "hold", "side", "dir", "confirm", "entry"])
    s = c["setup"]
    if op == "env+":
        e = random_env(c, rng, pool)
        if not e:
            return None
        c["env"].append(e)
        what = "added: " + cond_text(e)
    elif op == "env-":
        if not c["env"]:
            return None
        e = c["env"].pop(rng.randrange(len(c["env"])))
        what = "removed: " + cond_text(e)
    elif op == "param":
        k = rng.choice(list(SETUPS[s["k"]][1]))
        v = rng.choice(SETUPS[s["k"]][1][k])
        what = f"changed the setup's {k} from {s[k]} to {v}"
        s[k] = v
    elif op == "win":
        if s["k"] in ("clock", "drift", "gap"):
            return None
        c["win"] = rng.choice(list(WIN))
        what = "moved to " + WIN[c["win"]][2]
    elif op == "stop":
        c["stop"] = dict(rng.choice(STOPS))
        what = "new stop: " + parts(c)["invalidation"]
    elif op == "exit":
        c["exit"]["r"] = rng.choice(RS)
        what = "new exit: " + parts(c)["exit"]
    elif op == "hold":
        c["exit"]["hold"] = rng.choice(HOLDS)
        what = "holding: " + parts(c)["holding"]
    elif op == "side":
        c["side"] = rng.choice(["both", "long", "short"])
        what = "direction: " + parts(c)["direction"]
    elif op == "dir":
        if s["k"] == "drift":
            s["sd"] = -s["sd"]
        else:
            s["dir"] = "against" if s["dir"] == "with" else "with"
        what = "tested the opposite"
    elif op == "confirm":
        c["confirm"] = rng.choice(CONFIRMS)
        what = "confirmation: " + parts(c)["confirmation"]
    else:
        c["entry"] = dict(rng.choice(ENTRIES))
        what = "entry: " + parts(c)["entry"]
    if canon(c) == canon(d) or check(c):
        return None
    return c, what


def cross(a, b, rng):
    """setup of one parent, the other parent's conditions / exits / stop."""
    c = copy.deepcopy(a)
    took = []
    if b["env"]:
        c["env"] = copy.deepcopy(b["env"])
        took.append("conditions")
    if rng.random() < 0.5 or not took:
        c["exit"], c["stop"] = copy.deepcopy(b["exit"]), copy.deepcopy(b["stop"])
        took.append("stop and exit")
    if canon(c) == canon(a) or check(c):
        return None
    return c, "crossed: took the " + " and ".join(took) + " of the second parent"


def drops(d):
    """every simpler version with one part removed: [(what, child)]."""
    out = []
    for i, w in enumerate(d["env"]):
        c = copy.deepcopy(d)
        c["env"].pop(i)
        out.append(("without: " + cond_text(w), c))
    for key, plain, lab in (("confirm", "none", "without the confirmation"), ("side", "both", "both directions"), ("entry", {"k": "market"}, "market entry")):
        if d[key] != plain:
            c = copy.deepcopy(d)
            c[key] = plain
            out.append((lab, c))
    return [(w, c) for w, c in out if not check(c)]


def neighbours(d):
    """one step up and down on every number of the rule."""
    out = []
    for k, ch in SETUPS[d["setup"]["k"]][1].items():
        if k in ("lv", "ref", "sd") or len(ch) < 2:
            continue
        i = ch.index(d["setup"][k])
        for j in (i - 1, i + 1):
            if 0 <= j < len(ch):
                c = copy.deepcopy(d)
                c["setup"][k] = ch[j]
                out.append(c)
    if d["stop"]["k"] == "atr":
        for f in (0.75, 1.3):
            c = copy.deepcopy(d)
            c["stop"]["x"] = round(c["stop"]["x"] * f, 3)
            out.append(c)
    if d["exit"]["r"]:
        for f in (0.75, 1.3):
            c = copy.deepcopy(d)
            c["exit"]["r"] = round(c["exit"]["r"] * f, 2)
            out.append(c)
    for i, w in enumerate(d["env"]):
        if isinstance(w["v"], float) and w["op"] in ("<", ">") and not FEATURES[w["f"]]["unit"].startswith("1 yes"):
            for f in (0.85, 1.15):
                c = copy.deepcopy(d)
                c["env"][i]["v"] = round(w["v"] * f, 4)
                out.append(c)
    return [c for c in out if not check(c)]
