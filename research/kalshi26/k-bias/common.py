"""Shared bits of the k-bias study. Every request goes through the machine's shared clock (kx)."""
import calendar, json, os, re, sys, time
sys.path.insert(0, os.environ.get("KSHARE", "/home/user/kshare"))
OUT = os.environ.get("KBIAS_OUT", os.path.expanduser("~/.cache/kbias"))      # raw rows stay outside the repo
HERE = os.path.dirname(os.path.abspath(__file__))
f = lambda x: None if x in (None, "") else float(x)
ts = lambda s: calendar.timegm(time.strptime(s[:19], "%Y-%m-%dT%H:%M:%S")) if s else None
POL = ("TRUMP", "VANCE", "SECPRESS", "MAMDANI", "BERNIE", "FED", "LEAVITT", "NEWSOM", "RUBIO", "HEGSETH", "POWELL", "CONGRESS", "SENATE", "GOV", "PRES", "STARMER",
       "CARNEY", "MACRON", "ZELENSK", "PUTIN", "NETANYAHU", "SCOTUS", "JOHNSON", "SCHUMER", "HOCHUL", "KENNEDY", "RFK", "BESSENT", "WARSH", "HEARING", "DEBATE", "BIDEN", "OBAMA", "HARRIS", "AOC", "PRITZKER", "PRESSBRIEF")
SPT = ("NBA", "NFL", "MLB", "NHL", "WC", "FIGHT", "UFC", "NCAA", "CFB", "CBB", "SOCCER", "WNBA", "F1", "GOLF", "TENNIS", "MNF", "SNF", "TNF", "FOOTBALL", "NASCAR", "WWE", "UCL", "EPL", "SPORTS", "GAMEDAY", "BOXING", "MASTERS")


def kind(cat, ser):
    """fixed from the series name and Kalshi's own category, before any result was read"""
    if cat == "Mentions" or "MENTION" in ser or ser.startswith("KXTRUMPSAY"):
        if "EARN" in ser: return "say: earnings call"
        if any(p in ser for p in SPT) and "TRUMP" not in ser: return "say: sports broadcast"
        if any(p in ser for p in POL): return "say: politics"
        return "say: other"
    return {"Politics": "politics", "Elections": "politics", "World": "politics", "Social": "politics", "Entertainment": "entertainment", "Science and Technology": "science and tech",
            "Companies": "companies"}.get(cat, "other")


def slim(m, cat, ser):
    cs = m.get("custom_strike") or {}
    return dict(t=m["ticker"], e=m["event_ticker"], s=ser, cat=cat, k=kind(cat, ser), res=m["result"], ot=ts(m["open_time"]), ct=ts(m["close_time"]), early=bool(m.get("can_close_early")),
                xt=ts(m.get("expected_expiration_time")), lt=ts(m.get("latest_expiration_time")), sts=ts(m.get("settlement_ts")), vol=f(m.get("volume_fp")) or 0, oi=f(m.get("open_interest_fp")) or 0,
                word=(cs.get("Word") or m.get("yes_sub_title") or "")[:70], ttl=(m.get("title") or "")[:140])


MON = dict(zip("JAN FEB MAR APR MAY JUN JUL AUG SEP OCT NOV DEC".split(), range(1, 13)))
def tdate(e):
    """the date written in the event ticker (known when the market opens) -> 08:00 New York that day, or None"""
    m = re.search(r"-(\d\d)(JAN|FEB|MAR|APR|MAY|JUN|JUL|AUG|SEP|OCT|NOV|DEC)(\d\d)", e)
    if not m: return None
    y, mo, d = 2000 + int(m[1]), MON[m[2]], int(m[3])
    try: time.strptime(f"{y}-{mo}-{d}", "%Y-%m-%d")
    except ValueError: return None
    t = calendar.timegm((y, mo, d, 13, 0, 0))
    return t - 3600 if t < calendar.timegm((2026, 11, 1, 6, 0, 0)) and mo > 3 else t      # summer time before Nov 1 2026


def dec_times(m):
    """decision times, all fixed by what was public when the market opened"""
    o, out = m["ot"], {}
    out["1 h after it opened"] = o + 3600; out["1 day after it opened"] = o + 86400; out["7 days after it opened"] = o + 7 * 86400
    d = tdate(m["e"])
    if d: out["8 AM NY on the day in its name"] = d
    if d and m["k"].startswith("say"):
        for h, w in ((4, "12 PM"), (8, "4 PM"), (11, "7 PM")): out[f"{w} NY on the day in its name"] = d + h * 3600
    if not m["early"]: out["1 day before the fixed end"] = m["ct"] - 86400; out["6 h before the fixed end"] = m["ct"] - 6 * 3600
    return {k: t for k, t in out.items() if o + 3000 <= t < m["ct"]}


def life(m):
    """hours to fetch for a "say" market: from the open, at most 15 days, and the whole named day"""
    H = 3600; a = m["ot"] // H * H; d = tdate(m["e"]) or a
    return a, min(m["ct"] // H * H + H, max(a + 15 * 24 * H, 0) if d < a + 14 * 86400 else d + 14 * H)
