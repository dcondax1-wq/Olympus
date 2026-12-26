"""Listed coins: daily bars for every meme coin we could tie to one clear source, dead and delisted ones kept, plus bitcoin / ether / solana to compare with.

The list below was typed by hand, coin by coin, because tickers are shared by strangers (PEPE, WOJAK, CAT, DOG ... each name 3+ coins).
Left out because no free source gave a series we could tie to the right coin: Hawk Tuah, Libra, Ben (all three crashed, so the listed set looks a bit BETTER than life).
Order of sources: Binance public data (longest), Coinbase, Kraken (last 720 days only), DefiLlama (one price a day, no high / low / volume).
"""
from __future__ import annotations

import csv
import datetime as dt
import json
import os
import time
from concurrent.futures import ThreadPoolExecutor

from memelab import loader
from memelab.data import net, store

DAY = 86400
# symbol: (name, {source: pair}); b Binance, c Coinbase, k Kraken, l DefiLlama (CoinGecko id)
MEMES = {
    "DOGE": ("Dogecoin", dict(b="DOGEUSDT", c="DOGE-USD")), "SHIB": ("Shiba Inu", dict(b="SHIBUSDT", c="SHIB-USD")),
    "PEPE": ("Pepe", dict(b="PEPEUSDT", c="PEPE-USD")), "BONK": ("Bonk", dict(b="BONKUSDT", c="BONK-USD")),
    "WIF": ("dogwifhat", dict(b="WIFUSDT", c="WIF-USD")), "FLOKI": ("Floki", dict(b="FLOKIUSDT", c="FLOKI-USD")),
    "BOME": ("Book of Meme", dict(b="BOMEUSDT")), "MEME": ("Memecoin", dict(b="MEMEUSDT")), "PEOPLE": ("ConstitutionDAO", dict(b="PEOPLEUSDT")),
    "TURBO": ("Turbo", dict(b="TURBOUSDT")), "NEIRO": ("Neiro", dict(b="NEIROUSDT")), "BABYDOGE": ("Baby Doge (per million)", dict(b="1MBABYDOGEUSDT")),
    "DOGS": ("Dogs", dict(b="DOGSUSDT")), "NOT": ("Notcoin", dict(b="NOTUSDT")), "HMSTR": ("Hamster Kombat", dict(b="HMSTRUSDT")),
    "PNUT": ("Peanut the Squirrel", dict(b="PNUTUSDT", c="PNUT-USD")), "ACT": ("Act I", dict(b="ACTUSDT")), "ORDI": ("Ordi", dict(b="ORDIUSDT")),
    "1000SATS": ("Sats (per thousand)", dict(b="1000SATSUSDT")), "CATI": ("Catizen", dict(b="CATIUSDT")), "TRUMP": ("Official Trump", dict(b="TRUMPUSDT", c="TRUMP-USD")),
    "PENGU": ("Pudgy Penguins", dict(b="PENGUUSDT", c="PENGU-USD")), "ANIME": ("Animecoin", dict(b="ANIMEUSDT")), "AIXBT": ("aixbt", dict(b="AIXBTUSDT")),
    "TST": ("Test token", dict(b="TSTUSDT")), "MUBARAK": ("Mubarak", dict(b="MUBARAKUSDT")), "BROCCOLI714": ("Broccoli 714", dict(b="BROCCOLI714USDT")),
    "TUT": ("Tutorial", dict(b="TUTUSDT")), "BANANAS31": ("Banana for Scale", dict(b="BANANAS31USDT")), "1000CAT": ("Simon's Cat (per thousand)", dict(b="1000CATUSDT")),
    "1000CHEEMS": ("Cheems (per thousand)", dict(b="1000CHEEMSUSDT")), "GIGGLE": ("Giggle Fund", dict(b="GIGGLEUSDT")), "PUMP": ("Pump.fun token", dict(b="PUMPUSDT", c="PUMP-USD")),
    "SPX": ("SPX6900", dict(c="SPX-USD", k="SPXUSD")), "FARTCOIN": ("Fartcoin", dict(c="FARTCOIN-USD", k="FARTCOINUSD")), "USELESS": ("Useless", dict(c="USELESS-USD")),
    "TOSHI": ("Toshi", dict(c="TOSHI-USD")), "MOODENG": ("Moo Deng", dict(c="MOODENG-USD", k="MOODENGUSD")), "POPCAT": ("Popcat", dict(c="POPCAT-USD", k="POPCATUSD")),
    "MOG": ("Mog Coin", dict(c="MOG-USD", k="MOGUSD")), "DEGEN": ("Degen", dict(c="DEGEN-USD")), "GIGA": ("Gigachad", dict(c="GIGA-USD", k="GIGAUSD")),
    "KEYCAT": ("Keyboard Cat", dict(c="KEYCAT-USD")), "DOGINME": ("doginme", dict(c="DOGINME-USD")), "GOAT": ("Goatseus Maximus", dict(k="GOATUSD")),
    "MELANIA": ("Melania Meme", dict(k="MELANIAUSD", l="melania-meme")), "MEW": ("cat in a dogs world", dict(k="MEWUSD", l="cat-in-a-dogs-world")),
    "PONKE": ("Ponke", dict(k="PONKEUSD", l="ponke")), "VINE": ("Vine", dict(k="VINEUSD")), "FWOG": ("Fwog", dict(k="FWOGUSD")), "ZEREBRO": ("Zerebro", dict(k="ZEREBROUSD")),
    "GRIFFAIN": ("Griffain", dict(k="GRIFFAINUSD")), "SAMO": ("Samoyedcoin", dict(l="samoyedcoin")), "BODEN": ("Jeo Boden", dict(l="jeo-boden")),
    "BRETT": ("Brett", dict(l="based-brett")), "SLERF": ("Slerf", dict(l="slerf")), "MYRO": ("Myro", dict(l="myro")), "ELON": ("Dogelon Mars", dict(l="dogelon-mars")),
    "KISHU": ("Kishu Inu", dict(l="kishu-inu")), "AKITA": ("Akita Inu", dict(l="akita-inu")), "HOGE": ("Hoge Finance", dict(l="hoge-finance")),
    "SAFEMOON": ("SafeMoon V2", dict(l="safemoon-2")), "SAFEMOON1": ("SafeMoon V1", dict(l="safemoon")), "SQUID": ("Squid Game", dict(l="squid-game")),
    "LADYS": ("Milady Meme Coin", dict(l="milady-meme-coin")), "AIDOGE": ("ArbDoge AI", dict(l="arbdoge-ai")), "BALD": ("Bald", dict(l="bald")),
    "WOJAK": ("Wojak", dict(l="wojak")), "BITCOIN": ("HarryPotterObamaSonic10Inu", dict(l="harrypotterobamasonic10in")), "CORGIAI": ("CorgiAI", dict(l="corgiai")), "COQ": ("Coq Inu", dict(l="coq-inu")), "SMOG": ("Smog", dict(l="smog")), "VOLT": ("Volt Inu", dict(l="volt-inu-2")),
    "DOBO": ("DogeBonk", dict(l="dogebonk")), "SAITAMA": ("Saitama", dict(l="saitama-inu")), "PIT": ("Pitbull", dict(l="pitbull")),
    "CHILLGUY": ("Just a chill guy", dict(l="chill-guy"))
}
BENCH = {"BTC": ("Bitcoin", dict(b="BTCUSDT", c="BTC-USD")), "ETH": ("Ether", dict(b="ETHUSDT", c="ETH-USD")), "SOL": ("Solana", dict(b="SOLUSDT", c="SOL-USD"))}
HOURLY = ["DOGE", "SHIB", "PEPE", "BONK", "WIF", "FLOKI", "BOME", "TRUMP", "PENGU", "PNUT", "NEIRO", "TURBO", "BTC", "SOL"]
HOURLY_DAYS = 180
NOTES = {}
START = int(dt.datetime(2019, 1, 1, tzinfo=dt.timezone.utc).timestamp())
FULL = dict(b="Binance", c="Coinbase", k="Kraken", l="DefiLlama")


def binance(pair, tf, t0, t1):
    out, step = [], DAY if tf == "1d" else 3600
    while t0 < t1:
        r = net.fetch("https://data-api.binance.vision/api/v3/klines?symbol=%s&interval=%s&limit=1000&startTime=%d" % (pair, tf, t0 * 1000))
        if r is None:
            return None
        rows = [(int(x[0]) // 1000,) + tuple(float(v) for v in x[1:6]) for x in r]
        out += [x for x in rows if x[0] + step <= t1]
        if len(r) < 1000:
            break
        t0 = rows[-1][0] + step
    return out


def coinbase(pair, tf, t0, t1):
    out, step, empty = [], DAY if tf == "1d" else 3600, 0
    while t1 > t0 and empty < 3:                                   # newest first; three empty pages in a row = before it was listed
        a = max(t0, t1 - 299 * step)
        r = net.fetch("https://api.exchange.coinbase.com/products/%s/candles?granularity=%d&start=%s&end=%s" % (pair, step, _iso(a), _iso(t1)))
        if r is None:
            return None
        empty = 0 if r else empty + 1
        out += [(int(x[0]), float(x[3]), float(x[2]), float(x[1]), float(x[4]), float(x[5])) for x in r]
        t1 = a - step
    return out


def kraken(pair, tf, t0, t1):
    r = net.fetch("https://api.kraken.com/0/public/OHLC?pair=%s&interval=%d" % (pair, 1440 if tf == "1d" else 60))
    if not r or r.get("error"):
        return None
    rows = next(v for k, v in r["result"].items() if k != "last")
    return [(int(x[0]), float(x[1]), float(x[2]), float(x[3]), float(x[4]), float(x[6])) for x in rows if float(x[6]) > 0]


def llama(cg, tf, t0, t1):
    """One price near each midnight UTC = the close of the day before. No high, low or volume: open = high = low = close, volume 0, and the index says so."""
    key = cg if ":" in cg else "coingecko:" + cg                   # an address when the id names a different coin
    out, t, end = {}, max(t0, START + 730 * DAY), t1 // DAY * DAY
    while t < end:
        n = min(400, (end - t) // DAY)
        r = net.fetch("https://coins.llama.fi/chart/%s?start=%d&span=%d&period=1d&searchWidth=6h" % (key, t + DAY, n))
        if r is None:
            return None
        for x in (r.get("coins", {}).get(key) or {}).get("prices", []):
            if x["price"] > 0:
                day = int(round(x["timestamp"] / DAY)) * DAY - DAY
                out[day] = (day,) + (float(x["price"]),) * 4 + (0.0,)
        t += n * DAY
    return list(out.values())


def unglitch(rows):
    """DefiLlama only. A price 5x off the middle of the 11 days around it, both sides agreeing, is a bad print: dropped. A jump of 500x that stays is a change of
    units (a coin swap), not a gain: only the days after the last one are kept. Returns (rows, how many were dropped, cut day or None)."""
    keep = []
    for i, r in enumerate(rows):
        a, b = [x[4] for x in rows[max(0, i - 5):i]], [x[4] for x in rows[i + 1:i + 6]]
        if len(a) >= 3 and len(b) >= 3:
            ma, mb = sorted(a)[len(a) // 2], sorted(b)[len(b) // 2]
            if 1 / 3 < ma / mb < 3 and not 1 / 5 < r[4] / (ma * mb) ** .5 < 5:
                continue
        keep.append(r)
    cut = max((i for i in range(1, len(keep)) if not 1 / 500 < keep[i][4] / keep[i - 1][4] < 500), default=None)
    return (keep, len(rows) - len(keep), None) if cut is None else (keep[cut:], len(rows) - len(keep), keep[cut][0])


GET = dict(b=binance, c=coinbase, k=kraken, l=llama)


def _iso(t):
    return dt.datetime.fromtimestamp(t, dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def clean(rows, tf, now):
    """One line per bar, closed bars only, impossible bars dropped (counted by the caller through the length)."""
    step, d = DAY if tf == "1d" else 3600, {}
    for t, o, h, l, c, v in rows:
        if t % step == 0 and t + step <= now and min(o, h, l, c) > 0:
            d[t] = (t, o, max(o, h, l, c), min(o, h, l, c), c, v)
    return [d[t] for t in sorted(d)]


def write(sym, tf, rows):
    p = os.path.join(loader.root(), "listed", "%s_%s.csv" % (sym, tf))
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p + ".tmp", "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow("tohlcv")
        for r in rows:
            w.writerow([r[0]] + ["%.5g" % x if x < 1e5 else "%d" % x for x in r[1:]])
    os.replace(p + ".tmp", p)


def one(sym, tf="1d", t0=START, now=None):
    """The first source with an answer wins, unless it is Kraken cut off at 720 days and the next one goes back further. (source letter, pair, rows) or None."""
    now, best = now or int(time.time()), None
    pairs = (MEMES.get(sym) or BENCH[sym])[1]
    for s, pair in pairs.items():
        rows = GET[s](pair, tf, t0, now)
        rows = clean(rows, tf, now) if rows else []
        if s == "l":
            rows, dropped, cut = unglitch(rows)
            NOTES[sym] = (" %d bad prints dropped." % dropped if dropped else "") + (" Starts %s: the coin changed units that day." % _iso(cut)[:10] if cut else "")
        if rows and (best is None or rows[0][0] < best[2][0][0] - 5 * DAY):
            best = (s, pair, rows)
        elif rows and best[2][-1][0] < now - 8 * DAY < rows[-1][0]:   # delisted there, still trading here: carry on with the second source
            best = (best[0] + s, best[1] + " then " + pair, best[2] + [r for r in rows if r[0] > best[2][-1][0]])
        if best and best[2][-1][0] >= now - 8 * DAY and not (best[0] == "k" and len(best[2]) > 700):
            break
    return best


def entry(sym, got, now):
    s, pair, rows = got
    hi = max(r[2] for r in rows)
    stopped = rows[-1][0] < now - 8 * DAY
    note = {"b": "priced in USDT", "c": "", "k": "Kraken shows the last 720 days only: the coin may be older", "l": "one price a day: no high, low or volume"}[s[-1]]
    if len(s) > 1:
        note = "delisted on %s, carried on with %s. %s" % (FULL[s[0]], FULL[s[-1]], note)
    if stopped:
        note = ("trading stopped here on " + _iso(rows[-1][0])[:10] + ". " + note).strip()
    note += NOTES.get(sym, "") if "l" in s else ""
    return dict(name=(MEMES.get(sym) or BENCH[sym])[0], source=" then ".join(FULL[x] for x in s), pair=pair, first=rows[0][0], last=rows[-1][0], dead=stopped, note=note,
                kind="bench" if sym in BENCH else "meme", days=len(rows), close_only="l" in s, from_high=round(rows[-1][4] / hi - 1, 4))


def run(hourly=True, only=None):
    now, idx, missing = int(time.time()), {}, []
    todo = only or list(MEMES) + list(BENCH)
    with ThreadPoolExecutor(8) as ex:
        for sym, got in zip(todo, ex.map(lambda x: one(x, now=now), todo)):
            if not got:
                missing.append(sym)
                continue
            old = loader.bars(sym)
            if got[0] != "l" and len(got[2]) < len(old) * 0.9:                       # a source that suddenly forgets does not erase what we have
                got = (got[0], got[1], clean(list(old) + got[2], "1d", now))
            write(sym, "1d", got[2])
            idx[sym] = entry(sym, got, now)
        keep = loader.listed()
        idx = {**keep, **idx}                                      # not answered today: the last good line stays
    with open(os.path.join(loader.root(), "listed", "index.json"), "w", encoding="utf-8", newline="\n") as f:
        json.dump(idx, f, indent=0, ensure_ascii=False)
    gone = [s for s in missing if s not in idx]
    store.note_source("listed", "https://data-api.binance.vision", bool(idx),
                      "%d coins, %d stopped trading. The list was typed by hand from coins we could find in Dec 2026, so it leans to coins that got famous. No data found for: %s"
                      % (len(idx), sum(v["dead"] for v in idx.values()), ", ".join(gone) or "none"))
    if hourly:
        with ThreadPoolExecutor(4) as ex:
            for sym, got in zip(HOURLY, ex.map(lambda x: one(x, "1h", now - HOURLY_DAYS * DAY, now), HOURLY)):
                if got:
                    write(sym, "1h", got[2])
    return idx, gone
