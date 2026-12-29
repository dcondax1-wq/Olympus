"""The way in to every data hub (lane d-wall, wave 12-26): nq/hubs/wall.json + small pictures + missing registry rows.

    python -X utf8 tools/hubs/wall_build.py            build wall.json and the small pictures from what is on disk (no network)
    python -X utf8 tools/hubs/wall_build.py --sync     first add a registry row for every hubs/<id>.html that has none
    python -X utf8 tools/hubs/wall_build.py --check    say what is missing (row, poster, shelf), write nothing; exit 1 when something is

The Data page (renaissance/intel/wall.js) reads ONE small file instead of forty: per hub its shelf, name, colour, one live fact with its date,
a short line of real values where the hub's file has one, and SIGNALS: why this hub could matter today. A signal is one of
  {"s": 0-100, "t": words, "d": day it is about}      something out of its usual range; it fades 6 points a day
  {"at": iso ET, "base": n, "t": "Fed minutes {in}"}  something with a time; it grows as the time comes, gone once it passed
  {"wd": [0-6, Mon=0], "a": "06:00", "b": "09:30", "s": n, "t": words}   the hour of the week this hub is for
The phone picks three with intel/today3.js. Every word comes from the site's own published files; a hub without a file says its plain line.
"""
from __future__ import annotations

import argparse
import json
import os
import re
import sys
from datetime import date, datetime, timedelta

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
WEB = os.path.join(ROOT, "tools", "web_public")
REN = os.path.join(WEB, "renaissance")
HUBS = os.path.join(REN, "hubs")
DATA = os.path.join(WEB, "nq", "hubs")
REG = os.path.join(REN, "intel", "registry.json")
OUT = os.path.join(DATA, "wall.json")
THUMB_W = 480

SHELVES = [
    ("day", "Price and the day", "Where NQ is, and what is normal"),
    ("flow", "Who is trading", "Big players, dealers, buyers and sellers"),
    ("fear", "Fear and odds", "How nervous the market is"),
    ("economy", "Economy and the Fed", "Releases, rates and the money behind them"),
    ("companies", "Companies", "The few names that move the Nasdaq"),
    ("world", "The world", "Other markets that pull on NQ"),
    ("history", "Long memory", "Every drop, month and look-alike day"),
    ("proof", "Bots and research", "What was tested, what held, what died"),
    ("you", "You and your business", "Your time, habits, towns and clients"),
]

# id: (shelf, name, plain line, colour, colour on white, words he might type)
MAP = {
    "terrain": ("day", "Market terrain", "NQ sessions as a 3D landscape", "#FF9A6A", "#9A3A0B", "range session landscape"),
    "liquidity": ("day", "Liquidity map", "Stop pools as glowing walls", "#FF6FAE", "#A3245E", "stops levels walls targets"),
    "heartbeat": ("day", "Heartbeat", "The normal move of every minute of the day", "#FF5C7A", "#B01C3E", "minute time of day speed fast slow"),
    "daydna": ("day", "Day DNA", "When the high and the low of the day form", "#7DF0C0", "#0C7350", "high low session weekday when"),
    "opening": ("day", "The opening", "The first 30 minutes and what each day became", "#FF8552", "#A63A0C", "open 9:30 first half hour drive"),
    "overnight": ("day", "Overnight", "Overnight moves and gaps, and what the day did next", "#7C9CFF", "#2F4CC0", "gap night globex asia london"),
    "magnets": ("day", "Magnets", "Untouched highs, lows and gaps, and how long until price came back", "#5CE1E6", "#0A6E74", "naked levels gaps untouched"),
    "skyline": ("day", "Skyline", "Five years of volume at each price, as a city", "#8FB4FF", "#2B55B5", "volume profile poc value area city"),
    "giant": ("flow", "The giant", "587 order flow findings inside a standing person of light", "#D7E4FF", "#3A4A6B", "order flow tape book body"),
    "river": ("flow", "The river", "Bought minus sold, day by day", "#4FC3FF", "#0B6496", "delta cvd order flow buyers sellers"),
    "bigmoney": ("flow", "Big money", "Who is long and who is short Nasdaq futures each week", "#56E0A0", "#0B7448", "cot cftc funds hedge positions"),
    "gamma": ("flow", "Gamma field", "Dealer gamma as calm or storm", "#C6FF5A", "#4C7A05", "dealers options gex"),
    "shortside": ("flow", "Short side", "Daily short volume in big tech and QQQ", "#FF7C8C", "#AE2438", "short selling finra"),
    "vol": ("fear", "Volatility weather", "VIX and VXN as a storm in glass", "#8CC8FF", "#1D5FA8", "vix vxn expected move options fear"),
    "stress": ("fear", "Stress", "Credit and funding strain as cracks in glass", "#FF6B5E", "#B02A1E", "credit spreads financial conditions crisis"),
    "mood": ("fear", "Market mood", "Risk on or risk off, with its real hit rate", "#E58BFF", "#8A24A8", "risk on off sentiment"),
    "oddsboard": ("fear", "Odds board", "What the Kalshi crowd says about the Fed, inflation and jobs", "#6DF0D8", "#0B7364", "kalshi prediction probability crowd"),
    "calendar": ("economy", "Event clock", "Countdown to the next big US release", "#57E389", "#137A3A", "news release cpi jobs fomc when"),
    "release": ("economy", "Release day", "Every CPI, jobs report and Fed day since 2021, and what NQ did", "#6FE86F", "#1F7A1F", "cpi nfp fomc inflation jobs reaction"),
    "economy": ("economy", "Economy engine", "Jobs, inflation and growth as one machine", "#7FD6B0", "#17694A", "gdp inflation unemployment"),
    "rates": ("economy", "Rates and Fed", "The yield curve in 3D, Fed redline", "#4D8DFF", "#1F4FC2", "yield treasury curve bonds"),
    "auctions": ("economy", "Treasury auctions", "Who shows up to buy US debt, and NQ around 1 PM", "#76B7E8", "#205F92", "bonds treasury demand debt"),
    "tide": ("economy", "Tide of money", "Fed balance sheet and Treasury cash against the Nasdaq", "#3FB8D9", "#0C6078", "liquidity fed balance sheet repo qt"),
    "fedvoice": ("economy", "Fed voice", "What the Fed says, and how its tone shifts", "#A9C1FF", "#3A55A8", "fomc statement speech hawkish dovish"),
    "headlines": ("economy", "Headlines", "Official releases as they land, and how loud each was for NQ", "#FF9CC2", "#A32C62", "news official press"),
    "earnings": ("companies", "Earnings radar", "NQ after the 8 heavyweights report", "#FF5A5F", "#B3202A", "apple nvidia microsoft report"),
    "engine": ("companies", "The engine", "The 15 biggest stocks as pistons that pull the index", "#FF8F70", "#A8431F", "weights nvidia apple nasdaq 100 breadth"),
    "titans": ("companies", "Titans", "Big tech sales, profit and spending as growing towers", "#9AA8FF", "#4450BE", "revenue capex profit sec"),
    "insiders": ("companies", "Insiders", "What bosses buy and sell of their own stock", "#5DE0B5", "#0D7355", "form 4 ceo buying selling"),
    "web": ("world", "The web", "NQ tied to 12 markets, tight or loose", "#B79BFF", "#5E37BE", "correlation bonds oil dollar"),
    "worldclock": ("world", "World clock", "24 hours of world sessions, and who moves NQ when", "#62C9FF", "#0C6797", "asia london new york sessions globe"),
    "cryptopulse": ("world", "Crypto pulse", "Bitcoin and ether against NQ, together or apart", "#FF8A5B", "#A8400F", "bitcoin btc ethereum eth coin"),
    "cash": ("you", "Money soon", "Real ways to get cash in 7, 30 and 60 days", "#7DF0C2", "#0B6B4A", "cash money fast shifts bank bonus offers"),
    "smallacct": ("you", "Small accounts", "One dollar into each small account, and what comes back", "#A9D6FF", "#1F5E96", "prop firm eval small balance mffu lucid topstep"),
    "btcclock": ("world", "Bitcoin clock", "Which hour, weekday and big move matters, with luck marked", "#FF8A66", "#B23A12", "bitcoin btc hour weekday crypto"),
    "metals": ("world", "The pull", "Gold, oil and copper, and how hard the funds lean on each", "#8FB8FF", "#2A55B8", "gold silver oil copper gas cot funds"),
    "dollar": ("world", "The dollar", "The dollar, the yen and oil pulling at NQ", "#7BE0A3", "#17713F", "usd yen oil currency forex"),
    "canyon": ("history", "The canyon", "Every Nasdaq drop since 1971, and the climb out", "#FF7A6B", "#AE3020", "crash drawdown bear market recovery"),
    "seasons": ("history", "Seasons", "Month, weekday and hour, with luck marked as luck", "#8EE66A", "#3B7A17", "month weekday january santa seasonality"),
    "twins": ("history", "Twin days", "Look-alike days and what came next", "#DDE3EC", "#3E4652", "similar pattern history"),
    "brain": ("proof", "Research galaxy", "Every research note as a star", "#6CF2D2", "#0F7660", "ideas notes stars"),
    "graveyard": ("proof", "The graveyard", "Every idea that was tested, and why it died", "#A7B4CC", "#475470", "rejected failed ideas lessons"),
    "tradesky": ("proof", "Trade sky", "Every trade ATLAS's rules made since 2021, tested", "#9FD8FF", "#1E6594", "atlas backtest trades stars"),
    "evals": ("proof", "Eval machine", "10,000 tries at an MFFU eval, with sliders", "#FF7FD0", "#A81E78", "mffu prop pass fail simulator funded"),
    "scout": ("proof", "Scout, the crawler", "Spiders read filings, the Fed and NQ", "#B18CFF", "#5B2FC2", "crawler spiders filings"),
    "dataroom": ("proof", "Data room", "11 full-screen scenes of the bot's own data", "#8AA2FF", "#3550B8", "film scenes bot"),
    "roundnum": ("day", "Round numbers", "Does NQ stop at 28,000 more than at a random price?", "#7FE3F0", "#0A6B7A", "27500 28000 levels support resistance"),
    "expiry": ("history", "Expiry record", "Options expiry, month end and holidays against a normal day", "#8FB4FF", "#2A4FA8", "opex quad witching month end holiday friday"),
    "storm": ("fear", "Storm", "36 years of fear, and what each storm turned into", "#B9C8FF", "#3B4BA8", "vix crash panic"),
    "margin": ("fear", "Borrowed money", "What investors owe against their shares", "#8BE3F5", "#0A6478", "margin debt leverage loans finra"),
    "bubble": ("history", "Bubble", "The Nasdaq's price against its profits, now and in 2000", "#F3B1DC", "#94306F", "valuation expensive pe 2000 dotcom"),
    "flood": ("economy", "The flood", "All the money in the US against the Nasdaq since 1971", "#5EA8FF", "#0B57B0", "m2 money supply printing inflation"),
    "barrel": ("economy", "Barrel", "Oil in storage, and whether the report moves NQ", "#7FE3E6", "#0A6470", "oil crude eia inventories wednesday"),
    "wallet": ("economy", "Wallet", "How the American shopper is doing", "#AFC4FF", "#2F4BB0", "consumer saving credit card retail"),
    "chips": ("companies", "Chip cycle", "Ten chip makers: what they sell and what sits unsold", "#7FD0FF", "#0B62A8", "semiconductor nvidia inventory glut soxx"),
    "power": ("companies", "Power and data centers", "The money going into data centers, and the electricity", "#4FE3A5", "#0B7A4B", "ai electricity grid energy capex"),
    "newbiz": ("you", "New shops", "New businesses filed, state by state", "#6CF0AE", "#0B6B42", "census startups leads clients agency"),
    "trades": ("you", "Growth rings", "Which trades are growing, and could pay for a website", "#7CF2D4", "#0B6660", "plumbing hvac roofing wages clients agency"),
    "lifemap": ("you", "Life map", "Your time, habits and goals as one map", "#5FE6D8", "#0B6F63", "time goals habits personal"),
    "streaks": ("you", "Streaks", "Every good habit as a growing crystal", "#8BF0FF", "#0B6A7A", "habits crystal days"),
    "localmap": ("you", "Local map", "Towns and trades where the best website clients are", "#FF8A78", "#B4391F", "leads clients websites towns agency"),
    "closemath": ("you", "Close math", "From calls to clients to dollars a month", "#62E59B", "#0B7A45", "sales calls revenue agency money"),
    # second round (12 more hubs, 12-26 evening)
    "roundnum": ("day", "Round numbers", "What NQ does at 27,000, 27,500 and 28,000, next to any other price", "#8FE3FF", "#12637F", "psychological level 28000 touch break"),
    "margin": ("flow", "Borrowed money", "How much investors borrow to buy stocks, against the Nasdaq", "#FF9180", "#A63A28", "margin debt leverage finra"),
    "storm": ("fear", "Storm history", "The VIX since 1990 as weather, and what each storm turned into", "#A6B8FF", "#3F52B0", "vix 1990 fear panic calm"),
    "bubble": ("fear", "Bubble check", "The Nasdaq against profits and the economy, next to 1999", "#F29BE0", "#94307E", "valuation 1999 dotcom expensive"),
    "flood": ("economy", "Flood of money", "Money supply and the Nasdaq since 1971", "#59C7F2", "#0E6289", "m2 money supply printing"),
    "wallet": ("economy", "The shopper", "Saving, card debt, late payments and sales in America", "#86E3A8", "#1B7040", "consumer credit card retail savings"),
    "barrel": ("economy", "Oil Wednesday", "Oil stocks at 10:30 AM on Wednesdays, and what NQ did", "#9BB3C9", "#3D5469", "crude inventory eia barrel"),
    "chips": ("companies", "Chip cycle", "Chip makers' sales, stock on hand and spending", "#7DF5D5", "#0C715A", "semiconductor nvidia micron inventory"),
    "power": ("companies", "Power", "Electricity and data centers", "#8EA2FF", "#3B4CB8", "electricity data center grid ai energy"),
    "expiry": ("history", "Expiry days", "Options expiry, month end and holidays, with luck marked", "#C7A6FF", "#6135B0", "opex triple witching month end quarter holiday"),
    "newbiz": ("you", "New businesses", "Where new companies start, by state and week", "#74E0FF", "#0B6582", "census applications startups leads website"),
    "trades": ("you", "Local trades", "What 20 local trades earn and how fast they grow", "#A3E88A", "#3B741F", "plumber roofer electrician wages bls"),
}
PRIVATE = {"lifemap", "streaks"}
CATS = {"lifemap": "planner", "streaks": "planner", "localmap": "agency", "closemath": "agency", "newbiz": "agency", "trades": "agency"}
LINKS = {"day": ["nq-market", "terrain"], "flow": ["quant-research", "gamma"], "fear": ["market-regime", "vol"], "economy": ["economy", "calendar"], "companies": ["nq-market", "earnings"],
         "world": ["connections", "market-regime"], "history": ["market-discoveries", "twins"], "proof": ["quant-research", "discoveries"], "you": ["priorities", "executive"]}
# the hour of the week a hub is for (New York time; Mon = 0). Schedules are public facts: CFTC reports Fridays 3:30 PM, NQ opens 9:30 AM and Sunday 6 PM
WEEK = {
    "opening": [{"wd": [0, 1, 2, 3, 4], "a": "09:00", "b": "10:15", "s": 84, "t": "The first 30 minutes decide a lot. See what each type became"}],
    "overnight": [{"wd": [0, 1, 2, 3, 4], "a": "05:00", "b": "09:00", "s": 66, "t": "Before the open: what days did after a night like this"}],
    "heartbeat": [{"wd": [0, 1, 2, 3, 4], "a": "10:15", "b": "16:00", "s": 50, "t": "NQ is open: is this minute fast or slow for the hour?"}],
    "bigmoney": [{"wd": [4], "a": "15:45", "b": "23:59", "s": 64, "t": "The weekly position report comes out Fridays at 3:30 PM"}, {"wd": [5, 6], "a": "00:00", "b": "23:59", "s": 58, "t": "Weekend read: who is long and who is short"}],
    "worldclock": [{"wd": [6], "a": "15:00", "b": "23:59", "s": 60, "t": "NQ opens at 6 PM ET. Asia trades first"}],
    "evals": [{"wd": [5, 6], "a": "00:00", "b": "23:59", "s": 48, "t": "Market closed: a quiet day to see what passing really takes"}],
    "graveyard": [{"wd": [5], "a": "00:00", "b": "23:59", "s": 40, "t": "Weekend read: ideas already paid for, so you never pay twice"}],
    "closemath": [{"wd": [0], "a": "07:00", "b": "12:00", "s": 47, "t": "Monday: how many calls this week make one client"}],
    "localmap": [{"wd": [5, 6], "a": "00:00", "b": "23:59", "s": 45, "t": "Market closed: see where next week's website clients are"}],
}


def load(*p):
    try:
        with open(os.path.join(*p), encoding="utf-8") as fh:
            return json.load(fh)
    except (OSError, ValueError):
        return None


def exists(hub_id):
    return os.path.isfile(os.path.join(HUBS, hub_id + ".html")) or (hub_id == "dataroom" and os.path.isfile(os.path.join(REN, "dataroom.html")))


def pages():
    """every hub page on disk: hubs/<id>.html + the Data room"""
    return sorted(f[:-5] for f in os.listdir(HUBS) if f.endswith(".html")) + (["dataroom"] if exists("dataroom") else [])


def day_of(s):
    m = re.match(r"\d{4}-\d{2}-\d{2}", str(s or ""))
    return m.group(0) if m else ""


def nice(d):
    try:
        x = date.fromisoformat(day_of(d))
        return x.strftime("%b ") + str(x.day)
    except ValueError:
        return ""


def short(text, n=104):
    """one clause that fits a tile; never cut inside a word or a number, never a half sentence with an ellipsis if a clause fits"""
    t = re.sub(r"\s+", " ", str(text or "")).strip()
    if len(t) <= n:
        return t.rstrip(".")
    cut = [m.start() for m in re.finditer(r"(?:[.;:] | \((?=[^)]*\))|, (?=and |but |so |or |\d))", t) if 24 <= m.start() <= n]
    whole = [k for k in cut if t[k] in ".;"]                       # a whole sentence beats a longer half one
    if cut:
        return t[:(whole or cut)[-1]]
    return t[:n].rsplit(" ", 1)[0].rstrip(",;:") + "\u2026"


def odd(values):
    """how unusual the newest value is among the ones before it: (points 30-90, how many it beats, how many there are)"""
    v = [float(x) for x in values if x is not None]
    if len(v) < 16:
        return None
    x, rest = v[-1], v[:-1]
    below, above = sum(y < x for y in rest), sum(y > x for y in rest)
    far = max(below, above) / len(rest)
    return 30 + round(60 * max(0.0, (far - 0.7) / 0.3)), below, above, len(rest)


def beats(o, high, low):
    """'lower than 27 of the 29 sessions before' in the direction it is unusual"""
    n, word = (o[1], high) if o[1] >= o[2] else (o[2], low)
    return f"{word} than every one of the {o[3]}" if n == o[3] else f"{word} than {n} of the {o[3]}"


# ------------------------------------------------------------------------------------------------ what each hub says (fact, date, line, signals)
def f_terrain():
    d, th = load(DATA, "terrain.json"), load(WEB, "nq", "threads.json")
    r = [round(x["h"] - x["l"], 2) for x in th["days"]]
    o, last = odd(r), th["days"][-1]
    wd = date.fromisoformat(last["d"]).strftime("%A")
    out = {"fact": f"{d['latest']['wd']} moved {d['latest']['range']:,.0f} points", "d": d["latest"]["d"], "spark": r[-40:], "sparkOf": "NQ points a day"}
    if o:
        out["sig"] = [{"s": o[0], "d": last["d"], "t": f"NQ moved {r[-1]:,.0f} points {wd}, {beats(o, 'more', 'less')} sessions before"}]
    return out


def f_vol():
    d = load(DATA, "vol.json")
    v = [x[1] for x in d["rings"]["vxn"]]
    o = odd(v)
    return {"fact": f"VXN {v[-1]:.1f}, {d['level']['word']}: about \u00b1{d['expected']['pts']:,.0f} points a day", "d": d["latest"]["vxn"][0], "spark": v, "sparkOf": "VXN",
            "sig": [{"s": o[0], "d": d["latest"]["vxn"][0], "t": f"Fear on the Nasdaq is {v[-1]:.1f}, {beats(o, 'higher', 'lower')} days before"}] if o else []}


def f_gamma():
    d = load(DATA, "gamma.json")
    c = d["cols"].index("gex")
    g = [r[c] for r in d["rows"]]
    n, sign = d["streak"]["days"], d["last"]["sign"]
    neg = sign == "negative"
    s = 90 if n <= 2 else 76 if neg else 34
    t = f"Dealers flipped to {sign} gamma" if n <= 2 else "Dealers push moves further right now" if neg else f"Dealers calm the moves, {n} days in a row"
    return {"fact": f"{sign.capitalize()}, {n} day{'' if n == 1 else 's'} in a row", "d": d["last"]["date"], "spark": g[-60:], "sparkOf": "Dealer gamma, $bn", "sig": [{"s": s, "d": d["last"]["date"], "t": t}]}


def f_rates():
    d = load(DATA, "rates.json")
    i = d["mats"].index("10 Yr") + 1
    y = [r[i] for r in d["curve"]]
    wk = [abs(b - a) for a, b in zip(y, y[5:])]
    o, bp = odd(wk), round((y[-1] - y[-6]) * 100)
    sig = [{"at": d["fomc"]["next_at"], "base": 86, "t": "The Fed decides {in}"}] if d["fomc"].get("next_at") else []
    if o and o[1] >= o[2]:
        sig.append({"s": o[0], "d": d["summary"]["d"], "t": f"The 10-year yield went {'up' if bp > 0 else 'down'} {abs(bp)} basis points in a week, more than {round(100 * o[1] / o[3])}% of weeks this year"})
    return {"fact": f"10-year at {y[-1]:.2f}%", "d": d["summary"]["d"], "spark": y[-60:], "sparkOf": "10-year yield, %", "sig": sig}


def f_calendar():
    d = load(WEB, "nq", "news_week.json")
    ev = [e for e in d["events"] if e.get("impact") == "high" and re.match(r"\d\d:\d\d$", e.get("time") or "")][:8]
    name = {"FOMC minutes": "Fed minutes", "Non-Farm Payrolls": "Jobs report", "FOMC rate decision": "Fed decision"}
    sig = []
    for e in ev:
        t = re.sub(r"\s*\(.*?\)", "", e["title"]).strip()
        sig.append({"at": f"{e['date']}T{e['time']}:00", "base": 92, "t": name.get(t, t) + " {in}"})
    return {"fact": "", "next": True, "d": day_of(d.get("built")), "sig": sig}


def f_earnings():
    d = load(DATA, "earnings.json")
    n = d["summary"]["next"]
    who = next((c["name"] for c in d["cos"] if c["tick"] == n["tick"]), n["tick"])
    about = "around " if n.get("label") == "expected" else ""
    return {"fact": f"{who} next, {about}{nice(n['d'])}", "d": day_of(d["asof"]), "sig": [{"at": n["d"] + "T16:05:00", "base": 88, "t": who + " reports {in}" + (" (expected)" if about else "")}]}


def f_liquidity():
    d = load(DATA, "liquidity.json")
    draw = next(x["v"] for x in d["today"] if x["k"] == "Draw")
    m = re.search(r"to ([\d,.]+).*?(\d+)%", draw)
    if not m:
        return {"fact": short(d["headline"]), "d": day_of(d["asof"])}
    px = f"{float(m.group(1).replace(',', '')):,.0f}"
    return {"fact": f"{px} is the likeliest visit, {m.group(2)}%", "d": day_of(d["asof"]), "sig": [{"s": 38, "d": d["for_session"], "t": f"{px} is the likeliest level NQ visits next, {m.group(2)}%"}]}


def f_twins():
    d = load(DATA, "twin_days.json")
    v = d["verdict"]
    lean = abs(v["up"] / v["n"] - 0.5)
    return {"fact": f"{v['up']} of {v['n']} look-alike days rose next", "d": day_of(d.get("asof")), "sig": [{"s": 32 + round(30 * lean), "d": day_of(d.get("asof")), "t": f"After the {v['n']} days most like the last one, NQ rose {v['up']} times"}]}


def f_scout():
    d = load(DATA, "crawler.json")
    first = sorted(day_of(m.get("first")) for m in d["memory"] if m.get("first"))
    last = first[-1] if first else ""
    n = first.count(last)
    ok = sum(str(x).startswith("ok") for x in d["sources"].values())
    return {"fact": f"{ok} of {len(d['sources'])} sources read", "d": day_of(d["asof"]), "sig": [{"s": 42, "d": last, "t": f"Scout brought in {n} new finding{'' if n == 1 else 's'} on {nice(last)}"}] if n else []}


def f_brain():
    c, b = load(DATA, "research.json")["counts"], load(DATA, "brain_summary.json")
    new = sum(a.get("new7") or 0 for a in b["areas"])
    return {"fact": f"{c['kept']} ideas kept, {c['rejected']} rejected", "d": day_of(b["asof"]), "sig": [{"s": 36, "d": day_of(b["asof"]), "t": f"{new} notes were written this week"}] if new else []}


def f_dataroom():
    th = load(WEB, "nq", "threads.json")
    c = [x["c"] for x in th["days"]]
    return {"fact": f"NQ last on file {c[-1]:,.0f}", "d": th["days"][-1]["d"], "spark": c[-60:], "sparkOf": "NQ, daily"}


def f_bigmoney():
    d = load(DATA, "bigmoney.json")
    g = {x["k"]: x for x in d["groups"]}
    far = max(d["groups"], key=lambda x: abs(x["rank"] - 50))
    am, sig = g["am"], []
    if far["rank"] >= 90 or far["rank"] <= 10:
        side = "more long" if far["rank"] >= 90 else "more short"
        n = far["rank"] if far["rank"] >= 90 else 100 - far["rank"]
        sig.append({"s": 74, "d": d["asof"], "t": f"{far['name']} are {side} Nasdaq futures than in {n}% of the last three years"})
    return {"fact": f"{am['name']} net {'long' if am['net'] > 0 else 'short'} {abs(am['net']):,} contracts", "d": d["asof"], "spark": [w[2] - w[3] for w in d["weeks"]][-60:], "sparkOf": "Asset managers, net contracts", "sig": sig}


def f_auctions():
    d = load(DATA, "auctions.json")
    sig = []
    for a in d.get("next") or []:                                  # the 10 and 30-year move rates most; a 2-year sale is a quiet one
        m = re.match(r"(\d+):(\d\d) (AM|PM)", a["at"])
        hh = int(m.group(1)) % 12 + (12 if m.group(3) == "PM" else 0)
        sig.append({"at": f"{a['d']}T{hh:02d}:{m.group(2)}:00", "base": 80 if a["t"] in ("10-Year", "30-Year") else 62, "k": 10, "t": f"The Treasury sells ${a['size']:,.0f}bn of {a['t'].lower()} debt {{in}}"})
    out = f_any("auctions")
    n = (d.get("next") or [None])[0]
    if n:
        out["fact"] = f"Next: {n['t'].lower()}, {nice(n['d'])}"
    return {**out, "sig": sig}


HIT = re.compile(r"\d+ (?:in|of) (?:100|\d+)|\d+ times|\d+%")
BASE = re.compile(r"any day|coin|chance|luck|no more|usual|\bbase\b", re.I)


def honest(text):
    """a hit rate never stands without what it is measured against: when that part does not fit a tile, the hit rate goes too"""
    t = re.sub(r"\s+", " ", str(text or "")).strip()
    kept = short(t)
    if len(t) - len(kept) > 1 and HIT.search(kept) and BASE.search(t[len(kept):len(kept) + 40]):
        before = [m.start() for m in re.finditer(r"[.;] ", kept)]
        return kept[:before[-1]] if before and before[-1] >= 16 and not HIT.search(kept[:before[-1]]) else ""
    return kept


def f_shortside():
    d = load(DATA, "shortside.json")
    n = max((k for k in d["order"] if d["rk"].get(k) is not None and k in d["usual"]), key=lambda k: abs(d["rk"][k] - 50))
    now, rk, day = d["r"][n][-1] / 10, d["rk"][n], str(d["days"][-1])
    out = {"fact": f"{d['names'][n]}: {now:.0f}% of off-exchange trades were short, usual is {d['usual'][n] / 10:.0f}%", "d": d["asof"], "spark": [x for x in d["big"][-60:] if x is not None], "sparkOf": "Short share of the biggest names"}
    if rk >= 95 or rk <= 5:
        out["sig"] = [{"s": 66, "d": f"{day[:4]}-{day[4:6]}-{day[6:]}", "t": f"{n} off-exchange shorting: {'highest in a year' if rk == 100 else 'lowest in a year' if rk == 0 else f'top {100 - rk}% of the year' if rk >= 95 else f'bottom {rk}% of the year'}"}]
    return out


def f_insiders():
    d = load(DATA, "insiders.json")
    n = d["now30"]
    out = {"fact": f"{n['s']} insider sales reported in 30 days", "d": d["asof"]}
    if n.get("rank") is not None and (n["rank"] >= 90 or n["rank"] <= 10):
        out["sig"] = [{"s": 60, "d": n["to"], "t": f"{n['s']} insider sales in 30 days, {'more' if n['rank'] >= 90 else 'fewer'} than on {max(n['rank'], 100 - n['rank'])}% of days in the year before"}]
    return out


def f_mood():
    d = load(DATA, "mood.json")
    w = {"on": "Risk-on", "off": "Risk-off"}.get(d["state"], "Mixed")
    return {"fact": f"{w}, {d['streak']} day{'' if d['streak'] == 1 else 's'} in a row", "d": d["asof"]}


def f_storm():
    d = load(DATA, "storm.json")
    return {"fact": f"VIX {d['last']:.1f}, {d['band'].lower()}", "d": d["asof"]}


def f_margin():
    d = load(DATA, "margin.json")
    n = d["now"]
    return {"fact": f"Investors owe ${n['debt'] / 1000:.2f} trillion, {'up' if n['yoy'] >= 0 else 'down'} {abs(n['yoy']):.0f}% in a year", "d": d["asof_et"]}


def f_bubble():
    d = load(DATA, "bubble.json")
    return {"fact": f"The Nasdaq costs {d['now']['ratio']:.1f} times its average price for profits. In 2000 it was {d['then']['ratio']:.1f}", "d": d["asof"]}


def f_flood():
    d = load(DATA, "flood.json")
    n = d["now"]
    return {"fact": f"${n['trillion']:.1f} trillion of money, {'up' if n['g'] >= 0 else 'down'} {abs(n['g']):.1f}% in a year", "d": d["asof_et"]}


def f_newbiz():
    d = load(DATA, "newbiz.json")
    return {"fact": f"{d['us']['now']:,} new businesses filed in {d['weeks']} weeks, {d['us']['ago']:,} a year ago", "d": day_of(d.get("built"))}


def f_chips():
    d = load(DATA, "chips.json")
    n = d["last"]
    return {"fact": f"Ten chip makers sold ${n['sales']:,.0f} billion in {n['q'][5:]}, {'up' if n['yoy'] >= 0 else 'down'} {abs(n['yoy']):.0f}% in a year", "d": n["known"]}


def f_power():
    d = load(DATA, "power.json")
    return {"fact": f"${d['dc']['now']:,.0f} billion a year going into US data centers, ${d['dc']['ago']:,.0f} billion a year ago", "d": d["asof"]}


def f_any(hub_id):
    """a hub without its own reader here: its file says its finding itself (first of these keys that is a sentence)"""
    d = load(DATA, {"heartbeat": "nqbeat"}.get(hub_id, hub_id) + ".json")      # heartbeat.json is the PC's private file name
    if not isinstance(d, dict):
        return {}
    out = {"d": day_of(d.get("asof") or d.get("asof_et") or d.get("to") or d.get("updated") or d.get("built") or d.get("generated"))}
    if isinstance(d.get("asof"), dict):
        out["d"] = max([day_of(x) for x in d["asof"].values()] or [""])
    for k in ("fact", "finding", "headline", "one", "line", "say", "summary"):
        v = d.get(k)
        v = v.get("text") or v.get("title") if isinstance(v, dict) else v
        if isinstance(v, str) and 8 < len(v.strip()):
            v = honest(v)
            out["fact"] = "" if v.endswith("\u2026") else v       # half a sentence says less than the hub's own line
            break
    sp = d.get("spark")
    if isinstance(sp, list) and len(sp) > 7 and all(isinstance(x, (int, float)) for x in sp):
        out["spark"] = sp[-60:]
    sig = d.get("signals")
    if isinstance(sig, list):                                     # a hub may bring its own reasons, in the shape above
        out["sig"] = [x for x in sig if isinstance(x, dict) and isinstance(x.get("t"), str) and ("s" in x or "at" in x)][:4]
    return out


def f_one(i):
    d = load(DATA, i + ".json")
    return {"fact": re.split(r"(?<=\D)\. ", d["one"])[0].rstrip("."), "d": d["asof"]}


READ = {"cash": lambda: f_one("cash"), "smallacct": lambda: f_one("smallacct"), "btcclock": lambda: f_one("btcclock"), "metals": lambda: f_one("metals"),
        "terrain": f_terrain, "vol": f_vol, "gamma": f_gamma, "rates": f_rates, "calendar": f_calendar, "earnings": f_earnings, "liquidity": f_liquidity, "twins": f_twins,
        "bigmoney": f_bigmoney, "shortside": f_shortside, "insiders": f_insiders, "mood": f_mood, "storm": f_storm, "margin": f_margin, "bubble": f_bubble, "flood": f_flood, "newbiz": f_newbiz, "chips": f_chips, "power": f_power, "auctions": f_auctions, "scout": f_scout, "brain": f_brain, "dataroom": f_dataroom}


def own_colours(hub_id):
    """the two colours the page itself wears (--hub-acc / --hub-acc-l), so its tile and its page are the same thing"""
    try:
        with open(os.path.join(HUBS, hub_id + ".html"), encoding="utf-8") as fh:
            t = fh.read(9000)
    except OSError:
        return {}
    a, b = re.search(r"--hub-acc:\s*(#[0-9a-fA-F]{6})", t), re.search(r"--hub-acc-l:\s*(#[0-9a-fA-F]{6})", t)
    if a:                                                          # no gold anywhere: a colour that leans to it keeps the one in MAP
        r, g, bl = (int(a.group(1)[k:k + 2], 16) for k in (1, 3, 5))
        if r > bl and r >= g and (r - bl) > 40 and 0.42 < (g - bl) / max(1, r - bl) < 0.98:
            return {}
    return {**({"c": a.group(1)} if a else {}), **({"cl": b.group(1)} if b else {})}


def poster(hub_id):
    for rel in (f"hubs/poster-{hub_id}.jpg", f"{hub_id}/poster.webp", f"hubs/poster-{hub_id}.webp"):
        if os.path.isfile(os.path.join(REN, *rel.split("/"))):
            return rel
    return ""


def thumb(hub_id, src, write=True):
    """a 480 px picture of the poster for a tile (about 15 KB instead of up to 130); made again only when the poster is newer"""
    rel, a = f"hubs/thumb/{hub_id}.webp", os.path.join(REN, *src.split("/"))
    b = os.path.join(REN, *rel.split("/"))
    if not write:
        return rel if os.path.isfile(b) else src
    try:
        from PIL import Image
    except ImportError:
        return rel if os.path.isfile(b) else src
    im = Image.open(a).convert("RGB")
    h = round(THUMB_W * im.height / im.width)
    im = im.resize((THUMB_W, h), Image.LANCZOS)
    from io import BytesIO
    buf = BytesIO()
    im.save(buf, "WEBP", quality=74, method=6)
    old = open(b, "rb").read() if os.path.isfile(b) else b""
    if buf.getvalue() != old:
        os.makedirs(os.path.dirname(b), exist_ok=True)
        with open(b, "wb") as fh:
            fh.write(buf.getvalue())
    return rel


def write_registry(reg):
    """one category / hub a line, the way the file is kept"""
    def dump(x):
        return json.dumps(x, ensure_ascii=False, separators=(",", ":"))
    t = '{"v":%s,"about":%s,"categories":[\n%s],"hubs":[\n%s]}\n' % (dump(reg["v"]), dump(reg["about"]), ",\n".join(map(dump, reg["categories"])), ",\n".join(map(dump, reg["hubs"])))
    with open(REG, "w", encoding="utf-8", newline="\n") as fh:
        fh.write(t)


def row_of(reg, i):
    """a hub page's own registry row. By its link, not its id: 'economy' was already the name of a hub without a 3D page"""
    href = "renaissance/dataroom.html" if i == "dataroom" else f"renaissance/hubs/{i}.html"
    return next((h for h in reg["hubs"] if h.get("href") == href), None)


def sync(today):
    """a registry row for every hub page that has none, so search, favorites, the map and the Observatory know it"""
    reg = load(REG)
    have, n, new = {h["id"] for h in reg["hubs"]}, max(h["n"] for h in reg["hubs"]), []
    for i in pages():
        if row_of(reg, i):
            continue
        shelf, name, line, _c, _cl, words = MAP.get(i) or ("", i.replace("-", " ").capitalize(), "A new hub", "", "", "")
        n += 1
        row = {"id": i + "-3d" if i in have else i, "n": n, "cat": CATS.get(i, "market"), "name": name, "line": line, "layout": "film", "state": "partial" if i in PRIVATE else "live", "needs": "what you tick and type on this phone" if i in PRIVATE else "", "metrics": [], "areas": ["data"],
               "links": [x for x in LINKS.get(shelf, []) if x != i], "perm": "phone" if i in PRIVATE else "public", "words": words.split() + ["3d", "hub"], "href": f"renaissance/hubs/{i}.html"}
        if poster(i):
            row["img"] = "renaissance/" + poster(i)
        row["added"] = today
        reg["hubs"].append(row)
        new.append(i)
    more = 0
    for i in pages():                                                # the words he might type: "bitcoin", "apple", "yield" must find a hub
        h = row_of(reg, i)
        add = [w for w in (MAP.get(i) or [""] * 6)[5].split() if w not in h["words"]]
        if add and h.get("layout") == "film":
            h["words"], more = add + h["words"], more + 1
        if h.get("img") or not poster(i):
            continue
        h["img"], more = "renaissance/" + poster(i), more + 1       # the poster came after the row
    if new or more:
        write_registry(reg)
    return new


def coming(hubs):
    """every dated thing the hubs know, one list in time order: what, when (ET) and how far NQ usually went after it, only where that was measured"""
    out, on = [], {h["href"].split("/")[-1][:-5]: h["id"] for h in hubs}

    def add(hub, at, t, n="", big=0, **more):
        if hub in on:
            out.append({"at": at[:16], "t": t, **({"n": n} if n else {}), **({"big": 1} if big else {}), "hub": on[hub], **more})
    d = load(DATA, "events.json") or {}
    name = {"fomc_minutes": "Fed minutes", "nfp": "Jobs report", "cpi": "CPI, inflation", "ppi": "PPI, producer prices", "claims": "Jobless claims"}
    for e in d.get("events") or []:
        if e.get("impact") not in ("high", "medium") or not re.match(r"\d\d:\d\d$", e.get("time") or ""):
            continue
        r = (d.get("reactions") or {}).get(e.get("react") or "")
        t = {"fomc": "The Fed decides", "fomc_pc": "The Fed press conference"}.get(e.get("react")) or name.get(e.get("kind")) or re.sub(r"\s*\(.*?\)", "", e["title"]).strip()
        add("calendar", f"{e['date']}T{e['time']}", t, f"about {r['m5']} points in 5 minutes" if r and r.get("m5") else "", e["impact"] == "high")
    for a in (load(DATA, "auctions.json") or {}).get("next") or []:
        m = re.match(r"(\d+):(\d\d) (AM|PM)", a["at"])
        add("auctions", f"{a['d']}T{int(m.group(1)) % 12 + (12 if m.group(3) == 'PM' else 0):02d}:{m.group(2)}", f"{a['t'].lower()} debt sale, ${a['size']:,.0f}bn", "", a["t"] in ("10-Year", "30-Year"))
    for c in (load(DATA, "earnings.json") or {}).get("cos") or []:
        if c.get("next"):
            t = "16:05" if c.get("bell") == "after" else "08:00"
            add("earnings", f"{c['next']}T{t}", f"{c['name']} reports" + (", expected date" if c.get("next_label") == "expected" else ""), f"about {c['abs_pts']:,.0f} points the next day" if c.get("abs_pts") and c.get("prints") else "", 1)
    oil = (load(DATA, "barrel.json") or {}).get("next") or {}
    if oil.get("usual") and oil.get("d"):
        add("barrel", oil["d"] + "T10:30", "Oil storage report")
    for k, t in (("opex", "Options expire"), ("quad", "Quarterly expiry, futures and options")):
        x = ((load(DATA, "expiry.json") or {}).get("next") or {}).get(k)
        if x:
            add("expiry", x + "T00:00", t, "", 0, all=1)
    try:                                                           # the exchange's own closed and short days: one table, in nqline.js
        with open(os.path.join(REN, "nqline.js"), encoding="utf-8") as fh:
            js = fh.read()
    except OSError:
        js = ""
    shut, halt = re.search(r"SHUT = \[(.*?)\]", js), re.search(r"HALTS = \{(.*?)\}", js)
    for x in re.findall(r"\d{4}-\d\d-\d\d", shut.group(1) if shut else ""):
        add("calendar", x + "T00:00", "NQ is closed all day", "", 1, all=1)
    for x, m in re.findall(r"'(\d{4}-\d\d-\d\d)': (\d+)", halt.group(1) if halt else ""):
        add("calendar", f"{x}T{int(m) // 60:02d}:{int(m) % 60:02d}", "NQ stops early", "", 1)
    today = datetime.now().strftime("%Y-%m-%d")                    # a few weeks is a plan, more is a list nobody reads
    return [x for x in sorted(out, key=lambda x: (x["at"], x["t"])) if today <= x["at"][:10] <= (datetime.now() + timedelta(days=45)).strftime("%Y-%m-%d")]


def build(write=True):
    reg = load(REG)
    hubs, notes, newest = [], [], ""
    order = [i for i in MAP if exists(i)] + [i for i in pages() if i not in MAP]
    for i in order:
        shelf, name, line, c, cl, _w = MAP.get(i) or ("new", "", "", "#A9B8D4", "#3E4C68", "")
        row = row_of(reg, i) or {}
        try:
            say = READ[i]() if i in READ else f_any(i)
        except (KeyError, TypeError, ValueError, IndexError, AttributeError, StopIteration, ZeroDivisionError) as e:
            say = f_any(i)
            notes.append(f"{i}: its file changed shape ({type(e).__name__} {e}), the plain line stays")
        h = {"id": row.get("id") or i, "shelf": shelf, "name": row.get("name") or name or i, "line": row.get("line") or line, "href": "dataroom.html" if i == "dataroom" else f"hubs/{i}.html", "c": c, "cl": cl, **own_colours(i)}
        p = poster(i)
        if p:
            h["img"], h["big"] = thumb(i, p, write), p
        else:
            notes.append(f"{i}: no poster yet (hubs/poster-{i}.jpg)")
        if row.get("added"):
            h["added"] = row["added"]
        if row.get("perm") == "phone" or i in PRIVATE:
            h["private"] = 1
            say = {}                                               # his own numbers never leave the phone, so none can be in a public file
        for k in ("fact", "next", "d", "spark", "sparkOf"):
            if say.get(k):
                h[k] = [round(float(x), 2) for x in say[k]] if k == "spark" else say[k]
        sig = (say.get("sig") or []) + WEEK.get(i, [])
        if sig:
            h["sig"] = sig
        newest = max(newest, h.get("d") or "")
        hubs.append(h)
    used = {h["shelf"] for h in hubs}
    shelves = [{"id": a, "name": b, "line": c} for a, b, c in SHELVES if a in used] + ([{"id": "new", "name": "Just added", "line": "Not on a shelf yet"}] if "new" in used else [])
    return {"id": "wall", "v": 1, "asof": newest, "shelves": shelves, "hubs": hubs, "soon": coming(hubs), "src": "tools/hubs/wall_build.py, from the site's own published files"}, notes


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--sync", action="store_true")
    ap.add_argument("--check", action="store_true")
    ap.add_argument("--offline", action="store_true", help="accepted for the nightly's sake: this tool never uses the network")
    a = ap.parse_args(argv)
    if a.sync and not a.check:
        new = sync(datetime.now().strftime("%Y-%m-%d"))
        print("registry: " + (f"{len(new)} added: {', '.join(new)}" if new else "every hub page has a row"))
    d, notes = build(write=not a.check)
    if a.check:
        reg = load(REG)
        notes += [f"{i}: no registry row (run --sync)" for i in pages() if not row_of(reg, i)] + [f"{i}: no shelf in MAP" for i in pages() if i not in MAP]
        old = load(OUT)
        if not old or [h["id"] for h in old["hubs"]] != [h["id"] for h in d["hubs"]]:
            notes.append("wall.json does not list the same hubs as the disk (run the build)")
    else:
        with open(OUT, "w", encoding="utf-8", newline="\n") as fh:
            json.dump(d, fh, ensure_ascii=False, separators=(",", ":"))
            fh.write("\n")
    for n in notes:
        print("note: " + n)
    print(f"wall: {len(d['hubs'])} hubs on {len(d['shelves'])} shelves, {sum(1 for h in d['hubs'] if h.get('fact'))} with a live fact, data to {d['asof']}" + ("" if a.check else f", {os.path.getsize(OUT) / 1024:.0f} KB"))
    return 1 if a.check and notes else 0


if __name__ == "__main__":
    sys.exit(main())
