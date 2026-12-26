"""Raw bars for the 12 rules, kept OUTSIDE the repo. Public data, no key.

python -m memelab.strategies.fetch universe    who is in: every meme that has a USD / USDT pair (writes universe.json)
python -m memelab.strategies.fetch bars        hourly bars, daily made from them (Kraken: daily only, its free window is 720 days)

Who is in (a rule, not a taste): a coin on CoinGecko's meme list whose price today matches the pair's last price within 8%, plus EXTRA below, written by hand for
memes the list or the price check misses (dead, delisted, renamed). One source per coin, in this order: Binance public dumps (they keep delisted pairs), Coinbase, Kraken.
"""
from __future__ import annotations

import csv
import io
import json
import os
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
import zipfile
from concurrent.futures import ThreadPoolExecutor

HERE = os.path.dirname(os.path.abspath(__file__))
CACHE = os.environ.get("MEMELAB_BARS") or os.path.expanduser("~/.cache/memelab_tests")
END = 1798243200                    # 2026-12-26 00:00 UTC: the last bar used closed here
S3 = "https://s3-ap-northeast-1.amazonaws.com/data.binance.vision?prefix=%s&marker=%s"
DUMP = "https://data.binance.vision/"
CB = "https://api.exchange.coinbase.com/products/%s-USD/candles?granularity=%d&start=%d&end=%d"
KR = "https://api.kraken.com/0/public/OHLC?pair=%s&interval=1440"
# name on the exchange -> why it is here though the automatic check did not bring it
EXTRA = {
    "binance": {"1000SATS": "ordinals meme, not on the list any more", "BROCCOLI714": "named after a dog, Feb 2025", "PNUT": "delisted here 2026-12-16, so its price no longer matches"},
    "coinbase": {"MOG": "trading stopped 2026-12-19; longer history here than on Kraken"},
    "kraken": {"APU": "last trade Oct 2026", "NOBODY": "last trade Oct 2026", "SUNDOG": "last trade early Dec 2026", "M": "last trade Sep 2026",
               "JAILSTOOL": "Barstool joke coin, not on the list any more", "HPOS10I": "joke coin, other ticker on the list", "BABYSHARK": "meme, not on the list"},
}
WRONG = {"SBR": "Kraken's SBR is Saber, an exchange token (price matched to CoinGecko's saber on two dates), not the Strategic Bitcoin Reserve meme", "SC": "this pair is Siacoin (listed 2020), only the price was close to Shark Cat", "BABY": "this pair is Babylon (listed Apr 2025), only the price was close to a cat coin"}


def get(url, tries=5):
    """bytes, or None when the source says there is no such thing (404). Anything else is retried, then raised: a gap is never silent."""
    for a in range(tries):
        try:
            return urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"}), timeout=30).read()
        except urllib.error.HTTPError as e:
            if e.code == 404:
                return None
            if e.code == 403 or a == tries - 1:
                raise
        except Exception:
            if a == tries - 1:
                raise
        time.sleep(2.0 * (a + 1))


def keys(prefix):
    out, mark = [], ""
    while True:
        x = get(S3 % (urllib.parse.quote(prefix), urllib.parse.quote(mark))).decode()
        k = re.findall(r"<Key>([^<]+)</Key>", x)
        out += k
        if "<IsTruncated>true" not in x or not k:
            return [i for i in out if i.endswith(".zip")]
        mark = k[-1]


def binance_files(sym):
    """Whole months first, then single days after the last whole month."""
    p = sym + "USDT"
    m = keys("data/spot/monthly/klines/%s/1h/" % p)
    last = max((re.search(r"(\d{4}-\d\d)\.zip", k).group(1) for k in m), default="")
    return m, last


def day_files(sym, last):
    p, out = sym + "USDT", []
    for d in keys("data/spot/daily/klines/%s/1h/" % p):
        if re.search(r"(\d{4}-\d\d)-\d\d\.zip", d).group(1) > last:
            out.append(d)
    return out


def unzip(blob):
    z = zipfile.ZipFile(io.BytesIO(blob))
    for r in csv.reader(io.TextIOWrapper(z.open(z.namelist()[0]), "utf-8")):
        if not r or not r[0].isdigit():
            continue
        t = int(r[0])
        while t > 10 ** 11:         # the dumps moved from milliseconds to microseconds in 2025
            t //= 1000
        yield t, float(r[1]), float(r[2]), float(r[3]), float(r[4]), float(r[5])


def binance(sym):
    m, last = binance_files(sym)
    rows = {}
    for k in m + day_files(sym, last):
        b = get(DUMP + urllib.parse.quote(k))
        if b is None:
            raise RuntimeError("listed but missing: " + k)
        for r in unzip(b):
            rows[r[0]] = r
    return sorted(rows.values())


def coinbase(sym, step=3600):
    rows, end, empty = {}, END, 0
    most = 8 if step == 3600 else 2
    while end > 1500000000 and empty < most:          # that many empty pages in a row = before its first day; one empty page is only a gap
        st = end - 299 * step
        d = json.loads(get(CB % (sym, step, st, end)) or b"[]")
        for t, l, h, o, c, v in d:
            rows[t] = (int(t), float(o), float(h), float(l), float(c), float(v))
        empty = 0 if d else empty + 1
        end = st - step
        time.sleep(0.12)
    return sorted(rows.values())


def whole_period(days):
    """Days that are really a whole week or month: Coinbase fills an empty slot with the longer bar that starts there, and that bar holds the future."""
    bad, at = set(), {r[0]: r for r in days}
    for r in days:
        for n in (7, 28, 29, 30, 31):
            rest = [at[r[0] + i * 86400] for i in range(1, n) if r[0] + i * 86400 in at]
            if len(rest) > 1 and r[5] > 0 and abs(sum(x[5] for x in rest) / r[5] - 1) < 0.02 and r[2] * (1 + 1e-9) >= max(x[2] for x in rest) and r[3] * (1 - 1e-9) <= min(x[3] for x in rest):
                bad.add(r[0])
    return bad


def clean_hours(hours, days):
    """Same trap in the hourly bars: a day, week or month bar sits on an hour without trades. Keep an hour only if it fits inside its own day."""
    at, sums = {r[0]: r for r in days}, {}
    for r in hours:
        sums[r[0] // 86400 * 86400] = sums.get(r[0] // 86400 * 86400, 0) + r[5]
    out = []
    for r in hours:
        d = at.get(r[0] // 86400 * 86400)
        if d is None or r[2] > d[2] * (1 + 1e-9) or r[3] < d[3] * (1 - 1e-9) or r[5] > d[5] * 1.10:
            continue
        if r[0] % 86400 == 0 and sums[d[0]] > 1.5 * d[5]:
            continue
        out.append(r)
    return out


def kraken(pair):
    d = json.loads(get(KR % pair))
    if d["error"]:
        raise RuntimeError(str(d["error"]))
    r = next(v for k, v in d["result"].items() if k != "last")
    time.sleep(1.2)
    return [(int(x[0]), float(x[1]), float(x[2]), float(x[3]), float(x[4]), float(x[6])) for x in r if float(x[6]) > 0]    # no trades that day = no bar


def daily(hours):
    out = {}
    for t, o, h, l, c, v in hours:
        d = t // 86400 * 86400
        if d not in out:
            out[d] = [d, o, h, l, c, v]
        else:
            r = out[d]
            r[2], r[3], r[4], r[5] = max(r[2], h), min(r[3], l), c, r[5] + v
    return [tuple(r) for _, r in sorted(out.items())]


def save(name, rows):
    os.makedirs(os.path.join(CACHE, "bars"), exist_ok=True)
    with open(os.path.join(CACHE, "bars", name + ".csv"), "w", newline="") as f:
        w = csv.writer(f)
        w.writerow("tohlcv")
        w.writerows(r for r in rows if r[0] < END)


def universe():
    memes = {}
    for p in range(1, 7):
        d = json.loads(get("https://api.coingecko.com/api/v3/coins/markets?vs_currency=usd&category=meme-token&per_page=250&page=%d" % p, 8))
        for c in d:
            memes.setdefault(c["symbol"].upper(), []).append((c["id"], c["current_price"]))
        time.sleep(15)
    names, mark = [], ""
    while True:
        x = get("https://s3-ap-northeast-1.amazonaws.com/data.binance.vision?delimiter=/&prefix=data/spot/monthly/klines/&marker=" + urllib.parse.quote(mark)).decode()
        k = re.findall(r"<Prefix>data/spot/monthly/klines/([^/<]+)/</Prefix>", x)
        names += k
        if "<IsTruncated>true" not in x:
            break
        mark = "data/spot/monthly/klines/" + k[-1] + "/"
    price = {"binance": {}, "coinbase": {}, "kraken": {}}
    for n in names:
        if n.endswith("USDT") and base(n[:-4])[0] in memes:
            ks = sorted(keys("data/spot/daily/klines/%s/1d/" % n))
            if ks:
                price["binance"][n[:-4]] = (list(unzip(get(DUMP + urllib.parse.quote(ks[-1]))))[-1][4], ks[-1][-14:-4])
    for p in json.loads(get("https://api.exchange.coinbase.com/products")):
        if p["quote_currency"] == "USD" and p["base_currency"] in memes:
            d = json.loads(get("https://api.exchange.coinbase.com/products/%s/candles?granularity=86400" % p["id"]))
            if d:
                price["coinbase"][p["base_currency"]] = (float(d[0][4]), time.strftime("%Y-%m-%d", time.gmtime(d[0][0])))
            time.sleep(0.15)
    pairs = {v["wsname"].split("/")[0]: k for k, v in json.loads(get("https://api.kraken.com/0/public/AssetPairs"))["result"].items() if v["wsname"].endswith("/USD")}
    tick = json.loads(get("https://api.kraken.com/0/public/Ticker"))["result"]
    for s, k in pairs.items():
        if s in memes and k in tick:
            price["kraken"][s] = (float(tick[k]["c"][0]), "2026-12-26")
    took, out, left = set(), [], []
    for src in ("binance", "coinbase", "kraken"):
        for s, (p, last) in sorted(price[src].items()):
            b, mult = base(s)
            hit = next((i for i, q in memes[b] if q and abs(p / mult / q - 1) < 0.08), None)
            if hit and hit not in took:
                took.add(hit)
                out.append(dict(coin=b, source=src, pair=pairs[s] if src == "kraken" else s, id=hit, why="meme list, price matches"))
            elif not hit:
                left.append(dict(name=s, source=src, last=last, price=p, listed=[(i, q) for i, q in memes[b]][:3]))
    out = by_hand(out)
    json.dump(dict(made="2026-12-26", coins=out, not_matched=left), open(os.path.join(HERE, "universe.json"), "w"), indent=1, ensure_ascii=False)
    print(len(out), [(c["source"][0], c["pair"]) for c in out])
    print("not matched:", *left, sep="\n")


def by_hand(out):
    """The hand list on top of the automatic one: EXTRA in (and first), WRONG out."""
    extra = [dict(coin=base(s)[0], source=src, pair=s + "USD" * (src == "kraken"), id=None, why=why) for src, d in EXTRA.items() for s, why in d.items()]
    names = {c["coin"] for c in extra}
    return [c for c in out if c["coin"] not in names and c["coin"] not in WRONG] + extra


def base(s):
    m = re.match(r"^(1000000|1000|1M)(?=[A-Z])", s)
    return (s[m.end():], {"1000000": 1e6, "1000": 1e3, "1M": 1e6}[m.group()]) if m else (s, 1.0)


def one(c):
    name = c["coin"]
    if c["source"] == "kraken":
        save(name + "_1d", kraken(c["pair"]))
        return name
    p = os.path.join(CACHE, "bars", name + "_1h.csv")
    if os.path.exists(p):
        with open(p) as f:
            h = [(int(r[0]),) + tuple(float(x) for x in r[1:]) for r in list(csv.reader(f))[1:]]
    else:
        h = (binance if c["source"] == "binance" else coinbase)(c["pair"])
    if c["source"] == "coinbase":
        d = coinbase(c["pair"], 86400)
        bad = whole_period(d)
        d = [r for r in d if r[0] not in bad]
        n = len(h)
        h = clean_hours(h, d)
        if n > len(h) or bad:
            print(name, "dropped", n - len(h), "hours and", len(bad), "days that were longer bars in disguise", flush=True)
    else:
        d = daily(h)
    save(name + "_1d", d)
    save(name + "_1h", h)
    return name


def bars():
    coins = json.load(open(os.path.join(HERE, "universe.json")))["coins"] + [dict(coin="BTC", source="binance", pair="BTC")]
    for src, n in (("kraken", 1), ("coinbase", 3), ("binance", 10)):
        with ThreadPoolExecutor(n) as ex:
            for name in ex.map(one, [c for c in coins if c["source"] == src]):
                print(src, name, flush=True)


if __name__ == "__main__":
    {"universe": universe, "bars": bars}[sys.argv[1]]()
