"""day-autotruth 2026-12-01: Web Push on the PC failed at 16:05 ET ("the Olympus app FAILED (Web Push: bff155cafeb3: URLError)").
engine/push.send / app_send now: one retry on a network error / 429 / 5xx, the reason in the error text, a subscription that only
gets network errors DEAD_N sends in a row over DEAD_SPAN_S is dropped (the phone re-sends its live one on its next open), and a
Web Push failure never stops Telegram / ntfy in engine/alert_bus.deliver. No network: fake senders.

  python -X utf8 -m tests.test_push_retry
"""
from __future__ import annotations

import json
import os
import socket
import sys
import tempfile
import urllib.error

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from engine import push as P  # noqa: E402

RES = []


def check(name, cond, info=""):
    RES.append(bool(cond))
    print(("PASS " if cond else "FAIL ") + name + ("" if cond else f"   -> {str(info)[:400]}"))


def cfg(n=1):
    priv, pub = P.generate_keys()
    subs = [{"endpoint": f"https://web.push.apple.com/fake{i}", "keys": {"p256dh": "x", "auth": "y"}} for i in range(n)]
    return {"private": priv, "public": pub, "subs": subs, "source": "file", "error": None}


class Seq:
    """A sender answering from a script per endpoint: an int = HTTP status, an exception = raised."""

    def __init__(self, script):
        self.script, self.calls = {k: list(v) for k, v in script.items()}, []

    def __call__(self, sub, data, priv, pub):
        ep = sub["endpoint"]
        self.calls.append(ep)
        a = self.script[ep].pop(0) if len(self.script[ep]) > 1 else self.script[ep][0]
        if isinstance(a, BaseException):
            raise a
        return a


def url_err():
    return urllib.error.URLError(socket.timeout("timed out"))


def main() -> int:
    P.RETRY_S = 0.0
    pay = P.text_payload("PC", "test", "t", "b", key="k1")
    c = cfg(1)
    ep = c["subs"][0]["endpoint"]
    sid = P.endpoint_id(ep)
    # a. one blip, then accepted = sent, retried 1
    s = Seq({ep: [url_err(), 201]})
    r = P.send(pay, cfg=c, sender=s)
    check("a. URLError then 201: sent on the retry", r["sent"] == 1 and r.get("retried") == 1 and not r["errors"] and len(s.calls) == 2, r)
    s = Seq({ep: [503, 201]})
    r = P.send(pay, cfg=c, sender=s)
    check("a. HTTP 503 then 201: sent on the retry", r["sent"] == 1 and len(s.calls) == 2, r)
    s = Seq({ep: [400]})
    r = P.send(pay, cfg=c, sender=s)
    check("a. HTTP 400: no retry (it would change nothing)", r["sent"] == 0 and len(s.calls) == 1 and r["errors"] == [f"{sid}: HTTP 400"], r)
    s = Seq({ep: [ZeroDivisionError()]})
    r = P.send(pay, cfg=c, sender=s)
    check("a. a fault of ours: no retry, never raises", r["sent"] == 0 and len(s.calls) == 1 and "ZeroDivisionError" in r["errors"][0], r)
    s = Seq({ep: [url_err()]})
    r = P.send(pay, cfg=c, sender=s)
    check("a. URLError twice: tried twice, the reason in the error", len(s.calls) == 2 and r["errors"] == [f"{sid}: URLError(timed out)"]
          and not r["gone"], r)
    check("a. no URL / host in the error text", "apple" not in json.dumps(r) and "http" not in json.dumps(r["errors"]), r)
    # b. the dead subscription: DEAD_N network failures in a row over >= DEAD_SPAN_S -> gone (app_send drops it from push.json)
    # (red team: only while ANOTHER phone gets an HTTP answer in the same send = the PC's own network is up)
    cb = cfg(2)
    cb["subs"][0] = c["subs"][0]
    ep1 = cb["subs"][1]["endpoint"]
    with tempfile.TemporaryDirectory() as td:
        fp = os.path.join(td, "push_fail.json")
        t0 = 1_796_000_000
        s = Seq({ep: [url_err()], ep1: [201]})
        outs = [P.send(pay, cfg=cb, sender=s, fail_path=fp, now=t0 + i * 3600) for i in range(P.DEAD_N)]
        check("b. DEAD_N failures inside DEAD_SPAN_S: not dropped yet", not any(o["gone"] for o in outs), outs)
        r = P.send(pay, cfg=cb, sender=s, fail_path=fp, now=t0 + P.DEAD_SPAN_S + 60)
        check("b. failing over DEAD_SPAN_S: gone + dead (dropped like a 410)", r["gone"] == [sid] and r.get("dead") == [sid], r)
        check("b. the fail memory forgets it once dropped", sid not in json.load(open(fp)), open(fp).read())
        s2 = Seq({ep: [url_err(), url_err(), 201], ep1: [201]})
        P.send(pay, cfg=cb, sender=s2, fail_path=fp, now=t0)                 # 2 tries, both fail: n 1
        r = P.send(pay, cfg=cb, sender=s2, fail_path=fp, now=t0 + P.DEAD_SPAN_S * 2)
        check("b. a success resets the count", r["sent"] == 2 and sid not in json.load(open(fp)), (r, open(fp).read()))
        s3 = Seq({ep: [url_err()], ep1: [201]})
        for i in range(P.DEAD_N - 1):
            P.send(pay, cfg=cb, sender=s3, fail_path=fp, now=t0 + i)
        r = P.send(pay, cfg=cb, sender=s3, fail_path=fp, now=t0 + P.DEAD_SPAN_S + 1)
        check("b. HTTP-less only: n counts sends, not tries", r["gone"] == [sid], r)
        # app_send: the phones' file loses the dead phone, the fail file sits next to it
        pj = os.path.join(td, "push.json")
        priv, pub = c["private"], c["public"]
        dev = {"id": sid, "sub": {"endpoint": ep, "keys": {"p256dh": "BPx", "auth": "ax"}}, "key": pub}
        json.dump({"vapid_private": priv, "devices": [dev]}, open(pj, "w"))
        check("b. fail file next to push.json", P.fail_path_for(pj) == os.path.join(td, "push_fail.json"))
        os.remove(fp)
        ok = True
        for i in range(P.DEAD_N):
            ok &= not P.app_send(pay, cfg=cb, sender=Seq({ep: [url_err()], ep1: [201]}), path=pj).get("gone")
        before = len(json.load(open(pj))["devices"])
        fj = json.load(open(fp))
        fj[sid]["first"] -= P.DEAD_SPAN_S + 5
        json.dump(fj, open(fp, "w"))
        r = P.app_send(pay, cfg=cb, sender=Seq({ep: [url_err()], ep1: [201]}), path=pj)
        check("b. app_send drops the dead phone from push.json (the app re-sends its live one)",
              ok and before == 1 and r.get("gone") == [sid] and json.load(open(pj))["devices"] == [], (ok, before, r, open(pj).read()))
    # b2. red team: the PC's OWN internet down (every phone a network error) for 6 h+ never drops a phone
    with tempfile.TemporaryDirectory() as td:
        fp = os.path.join(td, "push_fail.json")
        t0 = 1_796_000_000
        outs = [P.send(pay, cfg=c, sender=Seq({ep: [url_err()]}), fail_path=fp, now=t0 + i * 3600) for i in range(P.DEAD_N + 4)]
        check("b2. lone phone, network errors only for 10 h: never dropped (could be the PC offline)",
              not any(o["gone"] for o in outs) and json.load(open(fp))[sid]["n"] == P.DEAD_N + 4, outs[-1])
        c2b = cfg(2)
        outs = [P.send(pay, cfg=c2b, sender=Seq({x["endpoint"]: [url_err()] for x in c2b["subs"]}), fail_path=fp, now=t0 + i * 3600)
                for i in range(P.DEAD_N + 4)]
        check("b2. both phones network errors for 10 h: neither dropped", not any(o["gone"] for o in outs), outs[-1])
        r = P.send(pay, cfg=cb, sender=Seq({ep: [url_err()], ep1: [201]}), fail_path=fp, now=t0 + 11 * 3600)
        check("b2. network back, the long-failing phone still fails while the other answers: dropped then", r["gone"] == [sid], r)
    # c. one bad phone of two never stops the other
    c2 = cfg(2)
    e0, e1 = c2["subs"][0]["endpoint"], c2["subs"][1]["endpoint"]
    r = P.send(pay, cfg=c2, sender=Seq({e0: [url_err()], e1: [201]}))
    check("c. one phone's URLError, the other gets it", r["sent"] == 1 and len(r["errors"]) == 1, r)
    # d. the alert bus: a Web Push failure never stops Telegram / ntfy
    from engine import alert_bus as AB
    saved = AB._one
    seen = []

    def fake_one(ch, cfg_, ev, title, body, silent):
        seen.append(ch)
        if ch == "webpush":
            return None, "Web Push: x: URLError(timed out)"
        if ch == "telegram":
            raise RuntimeError("boom")             # even a raising channel never stops the next one
        return f"{ch}:1", "ok"
    AB._one = fake_one
    saved_sleep = AB._SLEEP
    AB._SLEEP = lambda s: None
    try:
        with tempfile.TemporaryDirectory() as td:
            res = AB.deliver({"kind": "remote", "key": "rt1", "title": "t", "body": "b", "need": 9, "only": ["webpush", "telegram", "ntfy"],
                              "backoff": []}, cfg={"telegram": {"x": 1}, "ntfy": True, "webpush": True},
                             path=os.path.join(td, "s.json"), log_path=os.path.join(td, "l.jsonl"))
    finally:
        AB._one, AB._SLEEP = saved, saved_sleep
    check("d. Web Push first and failing: ntfy still delivers", "ntfy" in res.get("receipts", {}) and "webpush" in res.get("failed", {})
          and seen[:3] == ["webpush", "telegram", "ntfy"], (res, seen))
    print(f"\n{sum(RES)}/{len(RES)} passed")
    return 0 if all(RES) else 1


if __name__ == "__main__":
    raise SystemExit(main())
