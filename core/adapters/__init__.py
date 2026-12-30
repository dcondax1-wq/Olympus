"""Adapters: how one outside service is read. Each is two plain functions named in the table of core/connections.py:

    check(conn)         one harmless read -> {"account": who answered, "missing": what it still cannot do (or "")}; raises Refused / Revoked
    read(conn, since)   yields pages {"items": [(kind, data), ...], "next": cursor or None, "whole": see connections.save}

They never write to a service, never keep a secret outside vault.py and never touch the store."""
import json, re, time, urllib.error, urllib.request
from ..tools import Refused


class Revoked(Refused):
    """the service no longer accepts the sign-in: its jobs pause until the owner signs in again"""
    def __init__(self, say): super().__init__(say, "not_ready")


class _Stay(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *a): return None          # a sign-in key never follows a redirect to another address


_web, WAITS = urllib.request.build_opener(_Stay), (1, 3, 9)


def clip(s, n=300): return re.sub(r"[\x00-\x1f\x7f\u200b-\u200f\u202a-\u202e\u2066-\u2069]+", " ", str(s or "")).strip()[:n]


def http(url, key=None, form=None, timeout=20):
    """GET (or POST a form) -> the JSON answer. Busy or broken answers are tried again; anything else is an urllib HTTPError whose .body is the answer"""
    for wait in (*WAITS, None):
        q = urllib.request.Request(url, data=form.encode() if form is not None else None, headers={"Accept": "application/json", "User-Agent": "olympus-core", **({"Authorization": f"Bearer {key}"} if key else {})})
        try:
            with _web.open(q, timeout=timeout) as r: return json.loads(r.read() or b"{}")
        except urllib.error.HTTPError as e:
            e.body = e.read(20000).decode("utf-8", "replace"); after = str(e.headers.get("Retry-After") or "")
            if wait is None or after.isdigit() and int(after) > 60 or not (e.code in (429, 500, 502, 503, 504) or e.code == 403 and "ateLimitExceeded" in e.body): raise
            wait = min(int(after), 30) if after.isdigit() else wait
        except (urllib.error.URLError, TimeoutError, ConnectionError):
            if wait is None: raise Refused("No answer from the internet. I will try again later.") from None
        time.sleep(wait)
