"""No-command-prompt pieces (engine/nocmd.py, night-nocmd 2026-12-03): /accounts, /remove (+ /removeyes), /keepalive, /alerts, /clock on
Telegram, and Remove + the Control list on the /add-account/ page.   python -X utf8 -m tests.test_nocmd   (~5 s)
Temp files, made-up names, stubs for every side effect: nothing armed, nothing sent, no order.
"""
from __future__ import annotations

import os
import shutil
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)
RESULTS = []


def check(name, cond, info=""):
    RESULTS.append(bool(cond))
    print(("PASS " if cond else "FAIL ") + name + ("" if cond else f"   -> {info!r}"[:400]))


class FakeRC:
    def __init__(self):
        self.got = []
        self.bot = None
        self.busy = False

    def run_external(self, cmds, now=None, reply=None, tg=None):
        self.got += cmds
        if reply:
            reply(f"did {cmds[0]['cmd']}")
        return [(cmds[0]["id"], cmds[0]["cmd"], "done", "ok")]


def main() -> int:
    from fastapi import FastAPI
    from fastapi.testclient import TestClient
    from engine import account_box as AB, account_cli as AC, go as G, live_site as LS, nocmd as N, rapid, tg_cmd as T
    from tests import test_accounts_cli as TC
    from tests import test_phone_safety as TPS
    tmp = tempfile.mkdtemp(prefix="nocmd_")
    keep = {k: getattr(G, k) for k in ("CFG", "SECOND_PATH", "ALLOW_PATH", "ACCOUNTS_PATH", "ANCHOR_PATH", "bot_running")}
    keep_rp, env_nt, env_cloud = rapid.PATH, os.environ.get("NINJATRADER_FOLDER"), os.environ.pop("LE_CLOUD", None)
    try:
        TC.world(tmp)
        G.bot_running = lambda: False
        NR = "MFFUEVRPD250000001"
        check("setup: a Rapid account added", AC.add("rapideod25", NR).get("ok"))
        inv = N.rows()
        v = N.accounts_view(inv)
        txt = N.accounts_text(inv)
        check("accounts: numbered, masked, no full Name", len(v) >= 2 and txt.startswith("1.") and NR not in txt and TC.L50 not in txt, txt)
        rn = next(x["n"] for x in v if x["id"].startswith("rapid"))
        check("resolve: by number, by last digits (ambiguous or 0001 is never row 1), by id; unknown / empty refused",
              N.resolve(rn, inv)[0]["name"] == NR and N.resolve(NR[-8:], inv)[0]["name"] == NR and N.resolve("..0001", inv)[0] is None and N.resolve("0001", inv)[0] is None
              and N.resolve("99", inv)[0] is None and N.resolve("", inv)[0] is None)

        # remove: refused while not flat, nothing changes; then ok
        r = N.remove(rn, flat_fn=lambda: "a trade is open")
        check("remove: refused while a position is open, account still there", not r["ok"] and "not flat" in r["say"]
              and any(x["name"] == NR for x in N.rows()), r)
        r = N.remove(rn, flat_fn=lambda: None)
        check("remove: ok when flat, account gone, Name masked in the reply", r["ok"] and NR not in r["say"]
              and not any(x["name"] == NR for x in N.rows()), r)
        check("remove: unknown account refused", not N.remove("99", flat_fn=lambda: None)["ok"])
        check("remove: a bot that cannot tell if flat blocks it", not N.remove(1, flat_fn=lambda: "cannot tell if flat (X)")["ok"])

        # keep-alive: ON needs the phrase, OFF never does; stub the engine call
        calls = []
        run = lambda a: (calls.append(a), print("keep-alive OFF for lit"), 0)[2]
        check("keepalive ON without the phrase: nothing runs", not N.keepalive_set(True, "yes", run=run)["ok"] and calls == [])
        check("keepalive ON with the phrase runs --on all --yes", N.keepalive_set(True, "keep  alive on", run=run)["ok"]
              and calls[-1] == ["--on", "all", "--yes"], calls)
        check("keepalive OFF runs --off all", N.keepalive_set(False, run=run)["ok"] and calls[-1] == ["--off", "all"])

        # control: remote_ctl commands only through run_external; no start / arm op exists
        rc = FakeRC()
        out = N.control("restart", rc=rc, now=1_800_000_000)
        check("control restart goes through run_external with a fresh pg- id", out["ok"] and rc.got[-1]["cmd"] == "restart"
              and rc.got[-1]["id"].startswith("pg-"), (out, rc.got))
        N.control("pause", rc=rc, now=1_800_000_001)
        N.control("stop", rc=rc, now=1_800_000_002)
        check("control pause = until tomorrow; stop = once flat (never now)", rc.got[-2] == {"cmd": "pause", "id": rc.got[-2]["id"], "ts": 1800000001, "until": "tomorrow"}
              and rc.got[-1].get("now") is False, rc.got[-2:])
        check("control: no start / arm / switch op, unknown op refused", not any(o in N.CONTROL_OPS for o in ("start", "arm", "switch", "add_account"))
              and not N.control("start", rc=rc)["ok"])
        check("control: keepalive_on over the page needs the phrase", not N.control("keepalive_on", {"phrase": ""}, rc=rc)["ok"])
        check("clock status words", "fine" in N.clock_status(drift=1.0)["say"] and "Sync" in N.clock_status(drift=9.0)["say"]
              and "behind" in N.clock_status(drift=9.0)["say"])
        check("clock sync reports go.sync_clock", N.clock_sync(lambda: {"ok": True, "say": "Clock synced."})["say"] == "Clock synced.")

        # telegram parse
        P = T.parse_text
        check("tg parse: new commands", P("/accounts")[0] == {"cmd": "accounts"} and P("/remove 2")[0] == {"cmd": "remove", "arg": "2"}
              and P("/removeyes")[0] == {"cmd": "removeyes"} and P("/keepalive off")[0]["arg"] == "off"
              and P("/alerts test")[0]["arg"] == "test" and P("/clock sync")[0]["arg"] == "sync")
        check("tg parse: bad shapes refused with a reason", P("/remove")[0] is None and P("/remove 1 2")[0] is None
              and P("/alerts maybe")[0] is None and P("/accounts now")[0] is None)
        check("tg: stop / start / flatten still never accepted", all(P(w)[0] is None for w in ("/stop", "/start now", "/flatten", "/kill", "/arm")))
        # telegram flow
        st = {}
        TC.world(tmp)
        AC.add("rapideod25", NR)
        G.bot_running = lambda: False
        r1 = T.nocmd_reply({"cmd": "remove", "arg": NR[-8:]}, st, 1000)
        check("tg /remove asks first and removes nothing", "/removeyes" in r1 and any(x["name"] == NR for x in N.rows()) and st.get("rm"), r1)
        late = T.nocmd_reply({"cmd": "removeyes"}, dict(st), 1000 + T.RM_TTL_S + 1)
        check("tg /removeyes after 2 minutes does nothing", "expires" in late and any(x["name"] == NR for x in N.rows()), late)
        r2 = T.nocmd_reply({"cmd": "removeyes"}, st, 1010)
        check("tg /removeyes removes it, once", "removed" in r2 and not any(x["name"] == NR for x in N.rows())
              and "Nothing to confirm" in T.nocmd_reply({"cmd": "removeyes"}, st, 1011), r2)
        check("tg /keepalive on is refused with the page pointer", "KEEP ALIVE ON" in T.nocmd_reply({"cmd": "keepalive", "arg": "on"}, {}, 1))

        # the page
        AC.add("rapideod25", NR)
        AB._S["log"] = os.path.join(tmp, "account_box.jsonl")
        AB._HITS.clear()
        AB._CHITS.clear()
        AB._S["rc"] = rc
        AB._S["flat_why"] = lambda: None
        app = FastAPI()
        LS.install(app)
        AB.install(app)
        link = dict(TPS.LINK_H)
        page_h = {"x-add-account": "1", "content-type": "application/json", "origin": "https://" + TPS.TS_HOST, "sec-fetch-site": "same-origin"}
        c = TestClient(app, follow_redirects=False, client=(TPS.LINK_C, 0), base_url="https://" + TPS.TS_HOST)
        wifi = TestClient(app, follow_redirects=False, client=("192.168.1.50", 50000), base_url="http://192.168.1.20:8766")
        s = c.get("/add-account/status", headers=link).json()
        check("page status: accounts carry an id, a control list, keep-alive line", s["accounts"] and all("id" in a for a in s["accounts"])
              and [x["op"] for x in s["control"]] == list(N.CONTROL_OPS) and s["keepalive"], s)
        page = c.get("/add-account/", headers=link).text
        check("page has Remove + Control", "Remove" in page and "id=\"ctl\"" in page and "KEEP ALIVE ON" in page)
        rid = next(a["id"] for a in s["accounts"] if a["id"].startswith("rapid"))
        check("page remove refused from the home WiFi", wifi.post("/add-account/remove", headers=page_h, json={"id": rid}).status_code == 403)
        AB._S["flat_why"] = lambda: "a trade is open"
        r = c.post("/add-account/remove", headers={**link, **page_h}, json={"id": rid}).json()
        check("page remove refused while a trade is open", r["ok"] is False and "not flat" in r["lines"][0], r)
        AB._S["flat_why"] = lambda: None
        r = c.post("/add-account/remove", headers={**link, **page_h}, json={"id": rid}).json()
        check("page remove ok when flat", r["ok"] and not any(x["name"] == NR for x in N.rows()), r)
        r = c.post("/add-account/control", headers={**link, **page_h}, json={"op": "status"}).json()
        check("page control status via the bot's control path", r["ok"] and rc.got[-1]["cmd"] == "status", r)
        r = c.post("/add-account/control", headers={**link, **page_h}, json={"op": "start"}).json()
        check("page control: start is not a control", r["ok"] is False, r)
        r = c.post("/add-account/control", headers={**link, **page_h}, json={"op": "keepalive_on", "phrase": "no"}).json()
        check("page control: keep-alive ON without the phrase refused", r["ok"] is False and "KEEP ALIVE ON" in r["lines"][0], r)
        for _ in range(12):
            c.post("/add-account/control", headers={**link, **page_h}, json={"op": "status"})
        check("control taps do not use up the Add rate limit",
              c.post("/add-account/add", headers={**link, **page_h}, json={"plan": "rapideod25", "name": "ZZZ"}).status_code != 429)
        log = open(AB._S["log"], encoding="utf-8").read()
        check("log has no typed phrase", '"phrase"' not in log and "I ACCEPT" not in log and "keep alive on" not in log.lower().replace("type keep alive on exactly", ""))
    finally:
        for k, v in keep.items():
            setattr(G, k, v)
        rapid.PATH = keep_rp
        for k, v in (("NINJATRADER_FOLDER", env_nt), ("LE_CLOUD", env_cloud)):
            if v is None:
                os.environ.pop(k, None)
            else:
                os.environ[k] = v
        AB._S["rc"] = AB._S["flat_why"] = None
        shutil.rmtree(tmp, ignore_errors=True)
    print(f"\n{sum(RESULTS)}/{len(RESULTS)} passed")
    return 0 if all(RESULTS) else 1


if __name__ == "__main__":
    raise SystemExit(main())
