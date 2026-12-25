"""Polite read-only Kalshi public client for research: at most 2 requests a second, back off on 429. Raw answers stay in
$KLAB_CACHE (outside the repo). No key, no order, ever."""
import hashlib, json, os, time, urllib.error, urllib.parse, urllib.request
B = os.environ.get("KLAB_BASE", "https://external-api-read.kalshi.com/trade-api/v2")
CACHE = os.environ.get("KLAB_CACHE", "/tmp/klab_cache")
os.makedirs(CACHE, exist_ok=True)
_last = [0.0]
STATS = {"net": 0, "cache": 0, "429": 0, "fail": 0}


def get(path, cache=True, tries=9, **params):
    url = (path if path.startswith("http") else B + path) + ("?" + urllib.parse.urlencode(params) if params else "")
    fn = os.path.join(CACHE, hashlib.md5(url.encode()).hexdigest() + ".json")
    if cache and os.path.exists(fn):
        STATS["cache"] += 1
        return json.load(open(fn))
    for k in range(tries):
        w = float(os.environ.get("KLAB_GAP", "0.52")) - (time.time() - _last[0])
        if w > 0:
            time.sleep(w)
        _last[0] = time.time()
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "research-client"}), timeout=40) as r:
                d = json.load(r)
            STATS["net"] += 1
            if cache:
                json.dump(d, open(fn + ".tmp", "w"))
                os.replace(fn + ".tmp", fn)
            return d
        except urllib.error.HTTPError as e:
            if e.code == 429:
                STATS["429"] += 1
                time.sleep(min(20, 1.5 * (k + 1)))
                continue
            if e.code in (400, 403, 404):
                STATS["fail"] += 1
                print("HTTP", e.code, url[:200], e.read()[:200], flush=True)
                return None
            time.sleep(2 + k)
        except Exception:
            time.sleep(2 + k)
    STATS["fail"] += 1
    return None
