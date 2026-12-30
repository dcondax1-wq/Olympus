"""One class per market. To add a market: subclass Venue, fill in what differs, `add()` it. Nothing else in friday/ changes (Shares below is the worked example).

  parse(instrument)            -> {"group", "weight", ...} or None when the name is not one of ours. group = what moves together, weight = its size in that group
  money(instrument, d, q, a, b)-> $ before fees of q units from price a to b (d = +1 long, -1 short)
  fee(instrument, q, price)    -> $ for ONE fill
  good_price(instrument, p)    -> can this price exist?
  open_at(t)                   -> is the market open?
  settle_price(instrument, result) -> the price a finished event pays, None = still waiting"""
import datetime as dt, math, re
from core import store
from engine import cme_calendar
from engine.instruments import INSTRUMENTS

VENUES = {}


class Venue:
    name = ""
    def parse(self, i): return {"group": i, "weight": 1.0}
    def money(self, i, d, q, a, b): return d * q * (b - a)
    def fee(self, i, q, price): return 0.0
    def good_price(self, i, p): return p > 0
    def open_at(self, t): return True
    def settle_price(self, i, result): return None


def add(v): VENUES[v.name] = v; return v
def get(name):
    if name not in VENUES: raise KeyError(f"no market adapter called {name!r}: add one in friday/venues.py")
    return VENUES[name]


class Futures(Venue):
    """CME index futures: "MNQ 03-27", "ES 12-26"; "MNQ" alone = the front contract, not named by the record"""
    name = "futures"
    def parse(self, i):
        m = re.fullmatch(r"(M?)(NQ|ES)(?: (03|06|09|12)-(\d\d))?", str(i or ""))
        if not m: return None
        micro, root = bool(m[1]), m[2]; spec = INSTRUMENTS[root]
        return {"group": root, "weight": .1 if micro else 1.0, "mult": spec["micro_pv" if micro else "mini_pv"], "tick": spec["tick"], "micro": micro,
                "expires": (dt.date(2000 + int(m[4]), int(m[3]), 15) + dt.timedelta((4 - dt.date(2000 + int(m[4]), int(m[3]), 15).weekday()) % 7)).isoformat() if m[3] else None}      # the third Friday
    def money(self, i, d, q, a, b): return d * q * (b - a) * self.parse(i)["mult"]
    def fee(self, i, q, price):                                      # half of a round trip at the rate the accounts really pay ($1.90 a micro)
        from engine.sizing import LIVE_COMM
        p = self.parse(i); return q * (LIVE_COMM if p["micro"] else INSTRUMENTS[p["group"]]["mini_comm_rt"]) / 2
    def good_price(self, i, p): t = self.parse(i)["tick"]; return p > 0 and abs(p / t - round(p / t)) < 1e-6
    def open_at(self, t):
        """Sunday 18:00 to Friday 17:00 ET, closed 17:00 to 18:00 every day, and the exchange's holidays"""
        d = dt.datetime.fromtimestamp(t, cme_calendar.ET); w, h = d.weekday(), d.hour; return h != 17 and not (w == 5 or w == 4 and h > 17 or w == 6 and h < 17) and not cme_calendar.halted(t)


class Kalshi(Venue):
    """an event contract, "TICKER:yes" or "TICKER:no", priced 0 to 1; it pays 1 or 0 once the event is decided"""
    name = "kalshi"
    def parse(self, i):
        m = re.fullmatch(r"([A-Z0-9][A-Z0-9.\-]*):(yes|no)", str(i or ""))
        return m and {"group": m[1].rsplit("-", 1)[0], "weight": 1.0 if m[2] == "yes" else -1.0, "ticker": m[1], "side": m[2]}    # group = the event: its markets are decided together
    def fee(self, i, q, price): return math.ceil(.07 * q * price * (1 - price) * 100 - 1e-9) / 100
    def good_price(self, i, p): return 0 <= p <= 1
    def settle_price(self, i, result): return None if result not in ("yes", "no") else float(result == self.parse(i)["side"])


class Shares(Venue):
    """the worked example of a third market: plain shares or coins, no expiry, a flat fee per fill"""
    name = "shares"
    def fee(self, i, q, price): return 1.0


for _v in (Futures, Kalshi, Shares): add(_v())
def day(t): return cme_calendar.trading_date(int(t)).isoformat()
def when(t):
    if t is None: return "an unknown time"
    x = dt.datetime.fromtimestamp(t, cme_calendar.ET); return store.nice(x, "%a %b %d") + x.strftime(" %H:%M ET")
NAMES = {"z50k": "Zlarior 50K", "z25k2": "Zlarior 25K #2", "atlas25f": "ATLAS funded 25K", "atlas25e": "ATLAS 25K test (passed Nov 17)", "rapid25": "Rapid 25K", "rapid2": "Rapid 25K #2", "kalshi-clock": "Kalshi clock paper", "kalshi-lab": "Kalshi lab paper"}
def px(x): return f"{x:,.2f}"
def plain(s):
    """the short keys inside a sentence, as a person says them: z50k, MACD@1797930600"""
    return re.sub(r"\b[\w-]+\b", lambda m: NAMES.get(m[0], m[0]), re.sub(r"([\w/ ]+?)@(\d{10})\b", lambda m: f"{m[1]} of {when(int(m[2]))}", s))
def usd(x, sign=False): return f"{'-' if x < 0 else '+' if sign else ''}${abs(x):,.2f}"
