"""Wikipedia daily views, free and keyless. One request at a time, a plain client name, and we wait as long as the site asks (Retry-After) when it says 429."""
from __future__ import annotations

import json
import time
import urllib.error
import urllib.parse
import urllib.request

UA = "attention-research/1.0"
API = "https://en.wikipedia.org/w/api.php?"
VIEWS = "https://wikimedia.org/api/rest_v1/metrics/pageviews/per-article/en.wikipedia/all-access/user/%s/daily/%s00/%s00"
PAUSE = 3.0


def get(url, tries=25):
    """JSON, or None when the page does not exist. Raises when the site keeps saying no: never a guess."""
    for _ in range(tries):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": UA}), timeout=40) as r:
                out = json.load(r)
            time.sleep(PAUSE)
            return out
        except urllib.error.HTTPError as e:
            if e.code == 404:
                time.sleep(PAUSE)
                return None
            if e.code not in (429, 500, 502, 503, 504):
                raise
            time.sleep(max(20, int(e.headers.get("Retry-After") or 0) + 5))
        except (urllib.error.URLError, TimeoutError):
            time.sleep(20)
    raise RuntimeError("no answer: " + url.split("?")[0])


def ask(**k):
    k.update(action="query", format="json", formatversion=2)
    return get(API + urllib.parse.urlencode(k))["query"]


def views(title, first, last):
    """{YYYYMMDD: views by people} for one page title. A day with no line had no counted view, or is not published yet."""
    d = get(VIEWS % (urllib.parse.quote(title.replace(" ", "_"), safe=""), first, last))
    return {x["timestamp"][:8]: x["views"] for x in (d or {}).get("items", [])}
