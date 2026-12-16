"""NET WATCH: the PC never stays silent for hours while it is ON (night-pcsilence 2026-12-15).

What happened (2026-12-14): every PC post (the public ntfy status topic) stopped 19:15-22:03 ET while the PC was on, awake (no
sleep event in the power log between 19:15 and the owner's restart at 22:01) and flat. It came back only after a manual restart.
Nothing local noticed: engine/report_keeper.py re-runs the report when its last RUN is late, but the report kept running and only
its POSTS failed (a run writes data/pc_report/last.json "t" even when every post fails), and the hang guard / dead-man only look
at the bot server, which answered. The Windows audit warns "nic" all day (Windows may power off the network adapter) - the
likeliest cause: the network went away under a running PC and nothing brought it back.

What this does (one step per call; called by the 15-minute report task after its run - outside the server, so it works when the
server is gone - and by the server's report keeper every 5 minutes; both share data/net_watch.json, at most one look per
CHECK_GAP_S):
  1. silence = the last SUCCESSFUL status post (last.json "status_t") is older than SILENT_S, or the last FAILS_N posts failed
     (last.json "post_fails", written by tools/pc_report.py). No silence -> nothing (an outage that just ended is summed up once:
     one phone line + one Board event "PC network was down HH:MM-HH:MM ET (offline): fixed by Wi-Fi reconnect").
  2. a probe that needs no admin rights and sends nothing: TCP connects to 3 public IPs (443), a DNS lookup of ntfy.sh (in a thread,
     getaddrinfo has no timeout of its own) and a TCP connect to ntfy.sh:443 -> "ok" | "dns" | "ntfy" | "offline".
  3. one remedy, all with LIMITED rights (the bot cannot change admin settings):
       ok       internet and ntfy answer: the report itself is late -> run it now (tools/pc_report.py --by netwatch); else the posts
                are refused by ntfy (rate limit ...): nothing, the reason rides the next post ("dg" block)
       ntfy     internet answers, ntfy.sh does not: nothing local can fix it (recorded)
       dns      `ipconfig /flushdns`
       offline  `ipconfig /flushdns` + `ipconfig /renew` (soft: may need admin, then only recorded); on a Wi-Fi PC (Surface): an
                interface that is "disconnected" -> `netsh wlan connect name=<the profile it last used>`; one that says "connected"
                but has no internet for 2 looks in a row -> `netsh wlan disconnect` + connect, ONLY when every account is flat
                (engine/deadman.flat_reason: a reset could cut a working broker link; with a trade open the stop and target sit at
                the broker and nothing is reset)
     At most one network remedy per NET_ACT_GAP_S, MAX_RESETS_DAY Wi-Fi resets per ET day.
Never: an order, arming, a start / stop of the bot, an admin prompt, an adapter disable. The Wi-Fi profile name stays in
data/net_watch.json on the PC (gitignored), never in a post. Off: LE_NET_WATCH=0. The remedies (flushdns / renew / Wi-Fi)
shipped OFF (botland red team 12-15); ON since the owner's 12-15 20:00 ET ask ("make something that will automatically keep it
running": the report went silent again from 19:17 ET with the PC on). Off: LE_NET_FIX=0 or data/net_watch_cfg.json {"fix": false}.
The Wi-Fi off/on keeps its flat rule. Network remedies on Windows only.
State: data/net_watch.json, log: logs/net_watch.log (both gitignored). Tests: tests/test_pcsilence.py.
"""
from __future__ import annotations

import datetime as dt
import json
import os
import re
import socket
import subprocess
import sys
import threading
import time
from zoneinfo import ZoneInfo

ET = ZoneInfo("America/New_York")
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
STATE_REL = os.path.join("data", "net_watch.json")
LOG_REL = os.path.join("logs", "net_watch.log")
LAST_REL = os.path.join("data", "pc_report", "last.json")
SILENT_S = 20 * 60             # the core posts every 10 (RTH) / 15 min: 20 min without a good post = silent
FAILS_N = 2                    # or 2 failed posts in a row (the fast tick posts every few minutes in RTH)
CHECK_GAP_S = 240              # one look per 4 min, whoever calls (keeper every 5 min, the task every 15)
NET_ACT_GAP_S = 9 * 60         # one network remedy per 9 min
REPORT_GAP_S = 10 * 60
MAX_RESETS_DAY = 8
KEEP_EP_S = 24 * 3600          # the last outage's summary rides the posts this long
PROBE_IPS = (("1.1.1.1", 443), ("8.8.8.8", 443), ("9.9.9.9", 443))
NTFY_HOST = "ntfy.sh"
PROBE_TIMEOUT_S = 4.0


def _now() -> float:
    return time.time()


def _hm(t) -> str:
    try:
        return dt.datetime.fromtimestamp(float(t), ET).strftime("%H:%M")
    except Exception:  # noqa: BLE001
        return "?"


def _day(t) -> str:
    return dt.datetime.fromtimestamp(float(t), ET).strftime("%Y-%m-%d")


def _read_json(p, default=None):
    try:
        with open(p, encoding="utf-8") as fh:
            return json.load(fh)
    except Exception:  # noqa: BLE001
        return default


def _write_json(p, obj) -> None:
    try:
        os.makedirs(os.path.dirname(p), exist_ok=True)
        tmp = f"{p}.{os.getpid()}.tmp"
        with open(tmp, "w", encoding="utf-8") as fh:
            json.dump(obj, fh, separators=(",", ":"))
        from .fsutil import replace as _fs_replace   # retried: Windows / OneDrive lock the target a moment
        _fs_replace(tmp, p)
    except OSError:
        pass


def enabled(env=None) -> bool:
    e = os.environ if env is None else env
    return str(e.get("LE_NET_WATCH", "1")).strip().lower() not in ("0", "off", "false")


FIX_CFG_REL = os.path.join("data", "net_watch_cfg.json")


def fixes_on(root: str = ROOT, env=None) -> bool:
    """The network REMEDIES (ipconfig /flushdns, /renew, netsh wlan connect / off-on). botland red team 2026-12-15 shipped them
    OFF; the owner's 12-15 20:00 ET ask ("I'm tired of 'the PC hasn't reported': make something that keeps it running") turns them
    ON by default. Off: LE_NET_FIX=0, or data/net_watch_cfg.json {"fix": false} (PC-local). LE_NET_FIX=1 beats the file."""
    e = os.environ if env is None else env
    v = str(e.get("LE_NET_FIX", "")).strip().lower()
    if v in ("0", "off", "false"):
        return False
    if v in ("1", "on", "true"):
        return True
    c = _read_json(os.path.join(root, FIX_CFG_REL), {}) or {}
    return not (isinstance(c, dict) and c.get("fix") is False)


def _num(x):
    try:
        return float(x)
    except (TypeError, ValueError):
        return None


# ------------------------------------------------------------------------------------------------ probe (read only, no admin)
def tcp_ok(host: str, port: int, timeout: float = PROBE_TIMEOUT_S) -> bool:
    try:
        with socket.create_connection((host, port), timeout=timeout):
            return True
    except OSError:
        return False


def dns_ok(host: str, timeout: float = PROBE_TIMEOUT_S):
    """[ip] when the name resolves within timeout, else None. getaddrinfo has no timeout: it runs in a daemon thread."""
    box = {}

    def go():
        try:
            box["ips"] = [a[4][0] for a in socket.getaddrinfo(host, 443, type=socket.SOCK_STREAM)]
        except Exception:  # noqa: BLE001
            box["ips"] = None
    th = threading.Thread(target=go, name="net-watch-dns", daemon=True)
    th.start()
    th.join(timeout)
    ips = box.get("ips")
    return ips or None


def probe(tcp=tcp_ok, dns=dns_ok, clock=time.perf_counter) -> dict:
    t0 = clock()
    ip = sum(1 for h, p in PROBE_IPS if tcp(h, p))
    ips = dns(NTFY_HOST)
    ntfy = bool(ips) and any(tcp(a, 443) for a in ips[:2])
    return {"ip": ip, "dns": bool(ips), "ntfy": ntfy, "ms": int((clock() - t0) * 1000)}


def classify(p: dict) -> str:
    """'ok' | 'ntfy' (internet answers, ntfy.sh does not) | 'dns' (IPs answer, names do not) | 'offline'."""
    p = p or {}
    if p.get("ntfy"):
        return "ok"                                   # ntfy answers (a network that blocks the raw IPs is still fine)
    if int(p.get("ip") or 0) > 0:
        return "ntfy" if p.get("dns") else "dns"
    return "offline"


# ------------------------------------------------------------------------------------------------ Wi-Fi (netsh, no admin)
def parse_wlan(text: str) -> list:
    """`netsh wlan show interfaces` -> [{"name", "state", "profile"}]. English keys only (another language = [] = no Wi-Fi step)."""
    out, cur = [], None
    for raw in str(text or "").splitlines():
        m = re.match(r"^\s*([A-Za-z][A-Za-z ()]*?)\s*:\s?(.*)$", raw)
        if not m:
            continue
        k, v = m.group(1).strip().lower(), m.group(2).strip()
        if k == "name":
            cur = {"name": v, "state": None, "profile": None}
            out.append(cur)
        elif cur is not None and k == "state":
            cur["state"] = v.lower()
        elif cur is not None and k == "profile":
            cur["profile"] = v
    return [r for r in out if r.get("name")]


def default_run(argv, timeout: float = 30):
    """(rc, stdout) of a hidden child, stdout through a file (never a pipe a grandchild can hold). Never raises."""
    import tempfile
    kw = {}
    if os.name == "nt":
        kw["creationflags"] = getattr(subprocess, "CREATE_NO_WINDOW", 0)
    try:
        with tempfile.TemporaryFile() as out:
            r = subprocess.run(argv, stdout=out, stderr=subprocess.STDOUT, stdin=subprocess.DEVNULL, timeout=timeout, **kw)
            out.seek(0)
            return r.returncode, out.read(20000).decode("utf-8", "replace")
    except Exception as e:  # noqa: BLE001
        return -1, e.__class__.__name__


def _flat(root: str):
    try:
        from .deadman import flat_reason
        return flat_reason(root)
    except Exception as e:  # noqa: BLE001
        return f"cannot tell if flat ({e.__class__.__name__})"


def _notify(title: str, body: str, key: str) -> None:
    try:
        from .hang_guard import default_notify
        default_notify(title, body, key)
    except Exception:  # noqa: BLE001
        pass


def _board(text: str, meta: dict) -> None:
    try:
        from . import board_events
        board_events.emit("self_heal", "pc", text[:200], meta)
    except Exception:  # noqa: BLE001
        pass


def _report(root: str) -> bool:
    py = sys.executable or "python"
    rc, _ = default_run([py, "-X", "utf8", os.path.join(root, "tools", "pc_report.py"), "--by", "netwatch", "--quiet", "--force"], 300)
    return rc == 0


class Box:
    """Everything step() touches outside its state file (tests pass fakes)."""

    def __init__(self, root: str = ROOT, run=None, probe_fn=None, flat=None, notify=None, board=None, report=None,
                 is_windows: bool | None = None, wait=None, fix: bool | None = None):
        self.root = root
        self.fix = fixes_on(root) if fix is None else bool(fix)     # network remedies (ON by default since 12-15, see fixes_on)
        self.run = run or default_run
        self.probe = probe_fn or probe
        self.flat = flat or (lambda: _flat(root))
        self.notify = notify or _notify
        self.board = board or _board
        self.report = report or (lambda: _report(root))
        self.windows = (os.name == "nt") if is_windows is None else is_windows
        self.wait = wait or time.sleep

    def wlan(self) -> list:
        rc, out = self.run(["netsh", "wlan", "show", "interfaces"], 20)
        return parse_wlan(out) if rc == 0 else []


def _log(root: str, text: str) -> None:
    try:
        p = os.path.join(root, LOG_REL)
        os.makedirs(os.path.dirname(p), exist_ok=True)
        try:
            from .deadman import mask
            text = mask(text)
        except Exception:  # noqa: BLE001
            pass
        with open(p, "a", encoding="utf-8") as fh:
            fh.write(dt.datetime.now(ET).strftime("%Y-%m-%d %H:%M:%S ET ") + str(text)[:300] + "\n")
    except OSError:
        pass


def silence(last: dict, now: float) -> tuple:
    """(silent: bool, since: unix of the last good post or None, fails: int) from data/pc_report/last.json."""
    last = last if isinstance(last, dict) else {}
    ok_t = _num(last.get("status_t"))
    fails = int(_num(last.get("post_fails")) or 0)
    if not ok_t:
        return (bool(_num(last.get("t"))) and fails >= FAILS_N), None, fails   # never posted: only failures count
    return (now - ok_t >= SILENT_S or fails >= FAILS_N), ok_t, fails


ACT_WORDS = {"report": "ran the report again", "flushdns": "flushed DNS", "renew": "renewed the address",
             "wifi_connect": "Wi-Fi reconnect", "wifi_reset": "Wi-Fi off/on"}


def step(box: Box, by: str = "", now: float | None = None) -> dict:
    """One look -> {"act": ok | back | wait | report | post_fail | ntfy_down | flushdns | offline | wifi_connect | wifi_reset |
    renew | open | limit, "cls": ...}. Saves data/net_watch.json. Never raises."""
    now = _now() if now is None else float(now)
    sp = os.path.join(box.root, STATE_REL)
    st = _read_json(sp, {}) or {}
    st = st if isinstance(st, dict) else {}
    res = {"act": "ok", "cls": None}
    try:
        last = _read_json(os.path.join(box.root, LAST_REL), {}) or {}
        silent, ok_t, fails = silence(last, now)
        if not silent:
            if st.get("since"):
                ep = st.get("ep") or {}
                back = {"f": int(st["since"]), "b": int(now), "c": ep.get("c") or "?", "n": int(ep.get("n") or 0),
                        "a": ep.get("a"), "by": by}
                st["prev"] = back
                mins = int((now - st["since"]) // 60)
                fix = ACT_WORDS.get(str(back["a"]), "came back by itself") if back["a"] else "came back by itself"
                line = (f"PC posts were silent {_hm(st['since'])}-{_hm(now)} ET ({mins} min, {back['c']}): "
                        f"{fix}" + (f" after {back['n']} tries" if back["n"] > 1 else ""))
                _log(box.root, "BACK " + line)
                if mins * 60 >= SILENT_S:
                    box.board(line, {"fault": "pc_silent", "key": "net_watch", "cls": back["c"]})
                    box.notify("PC is posting again", line + ". Nothing was traded or armed by this.", f"net:back:{int(st['since'])}")
                res["act"] = "back"
            st.update(since=None, ep=None, off_n=0)
            if box.windows and now - float(st.get("wifi_t") or 0) >= 3600:   # remember the Wi-Fi profile while healthy (local only)
                st["wifi_t"] = int(now)
                for w in box.wlan():
                    if w.get("state") == "connected" and w.get("profile"):
                        st["wifi"] = {"name": w["name"], "profile": w["profile"]}
                        break
            _write_json(sp, st)
            return res
        if now - float(st.get("look") or 0) < CHECK_GAP_S and now >= float(st.get("look") or 0):
            res["act"] = "wait"
            return res
        st["look"] = int(now)
        if not st.get("since"):
            st["since"] = int(ok_t or now)
            st["ep"] = {"c": None, "n": 0, "a": None}
            _log(box.root, f"SILENT since {_hm(st['since'])} ET ({fails} failed posts; last error: {str(last.get('post_err') or '-')[:80]})")
        ep = st.setdefault("ep", {"c": None, "n": 0, "a": None})
        p = box.probe() or {}
        cls = classify(p)
        res["cls"] = ep["c"] = cls
        st["probe"] = {**{k: p.get(k) for k in ("ip", "dns", "ntfy", "ms")}, "t": int(now)}

        def done(act, why=""):
            res["act"] = act
            res["why"] = why
            st["res"] = {"t": int(now), "act": act, "cls": cls, "by": by}
            _log(box.root, f"{by or '-'}: {cls} (ip {p.get('ip')}/3, dns {int(bool(p.get('dns')))}, ntfy {int(bool(p.get('ntfy')))}) -> {act}"
                 + (f": {why}" if why else ""))
            _write_json(sp, st)
            return res

        def acted(act):
            ep["n"] = int(ep.get("n") or 0) + 1
            ep["a"] = act
            st["act_t"] = int(now)

        if cls != "offline":
            st["off_n"] = 0
        if cls == "ok":
            run_age = now - float(_num(last.get("t")) or 0)
            if run_age >= SILENT_S and now - float(st.get("rep_t") or 0) >= REPORT_GAP_S:
                st["rep_t"] = int(now)
                acted("report")
                _write_json(sp, st)                   # before the child report runs (it skips this watch: --by netwatch)
                ok = bool(box.report())
                return done("report", f"the report had not run for {int(run_age // 60)} min: ran it ({'ok' if ok else 'failed'})")
            return done("post_fail", f"internet and ntfy answer; posts fail: {str(last.get('post_err') or '?')[:80]}")
        if cls == "ntfy":
            return done("ntfy_down", "internet answers, ntfy.sh does not: nothing to fix on this PC")
        if not box.windows:
            return done(cls, "not Windows: no network remedy")
        if not getattr(box, "fix", False):
            return done("shadow", f"{cls}: network remedies are OFF (LE_NET_FIX=1 or data/net_watch_cfg.json {{\"fix\": true}})")
        if now - float(st.get("act_t") or 0) < NET_ACT_GAP_S:
            return done("wait", f"last remedy {int((now - float(st['act_t'])) // 60)} min ago")
        if cls == "dns":
            rc, _ = box.run(["ipconfig", "/flushdns"], 30)
            acted("flushdns")
            return done("flushdns", f"rc {rc}")
        # offline
        st["off_n"] = n = int(st.get("off_n") or 0) + 1
        box.run(["ipconfig", "/flushdns"], 30)
        wl = box.wlan()
        wifi = next((w for w in wl if w.get("state") not in (None, "")), None)
        known = st.get("wifi") if isinstance(st.get("wifi"), dict) else {}
        day = _day(now)
        resets = st.get("resets") if isinstance(st.get("resets"), dict) and st["resets"].get("d") == day else {"d": day, "n": 0}
        st["resets"] = resets
        if wifi and wifi.get("state") != "connected":
            prof = wifi.get("profile") or (known.get("profile") if known.get("name") == wifi.get("name") or not known.get("name") else None)
            if not prof:
                rc, _ = box.run(["ipconfig", "/renew"], 60)
                acted("renew")
                return done("renew", f"Wi-Fi {wifi.get('state')}, no known profile; renew rc {rc}")
            if resets["n"] >= MAX_RESETS_DAY:
                return done("limit", f"{resets['n']} Wi-Fi steps today")
            rc, _ = box.run(["netsh", "wlan", "connect", f"name={prof}", f"interface={wifi['name']}"], 30)
            resets["n"] += 1
            acted("wifi_connect")
            return done("wifi_connect", f"Wi-Fi was {wifi.get('state')}: connect rc {rc}")
        if wifi and n >= 2:
            why = box.flat()
            if why:
                rc, _ = box.run(["ipconfig", "/renew"], 60)
                acted("renew")
                return done("open", f"not flat ({str(why)[:60]}): no Wi-Fi reset; renew rc {rc}")
            if resets["n"] >= MAX_RESETS_DAY:
                return done("limit", f"{resets['n']} Wi-Fi steps today")
            prof = wifi.get("profile") or known.get("profile")
            box.run(["netsh", "wlan", "disconnect", f"interface={wifi['name']}"], 30)
            box.wait(4)
            rc = -1
            if prof:
                rc, _ = box.run(["netsh", "wlan", "connect", f"name={prof}", f"interface={wifi['name']}"], 30)
            resets["n"] += 1
            acted("wifi_reset")
            return done("wifi_reset", f"connected but offline {n} looks: off/on, connect rc {rc}")
        rc, _ = box.run(["ipconfig", "/renew"], 60)
        acted("renew")
        return done("renew", f"{'Wi-Fi connected, first offline look' if wifi else 'no Wi-Fi interface'}; renew rc {rc}")
    except Exception as e:  # noqa: BLE001
        res.update(act="error", why=f"{e.__class__.__name__}")
        _write_json(sp, st)
        return res


_LOCK = threading.Lock()


def maybe_run(by: str = "", root: str = ROOT, env=None, box=None, now=None) -> dict | None:
    """The entry point (report task + report keeper). None when off / busy."""
    e = os.environ if env is None else env
    if not enabled(e) or e.get("LE_SELFTEST_CHILD") == "1":
        return None
    if not _LOCK.acquire(blocking=False):
        return None
    try:
        return step(box or Box(root), by=by, now=now)
    finally:
        _LOCK.release()


def tiny(root: str = ROOT, now=None) -> dict | None:
    """For the post's "dg" block: the outage now (s = since, c = class, n = remedies, a = last remedy) or the last one that ended
    in KEEP_EP_S (f/b = from/back). No SSID, no text. None when there is nothing to say."""
    now = _now() if now is None else float(now)
    st = _read_json(os.path.join(root, STATE_REL), {}) or {}
    if not isinstance(st, dict):
        return None
    if st.get("since"):
        ep = st.get("ep") or {}
        return {"s": int(st["since"]), "c": ep.get("c"), "n": int(ep.get("n") or 0), "a": ep.get("a")}
    pv = st.get("prev")
    if isinstance(pv, dict) and now - float(pv.get("b") or 0) <= KEEP_EP_S:
        return {k: pv.get(k) for k in ("f", "b", "c", "n", "a")}
    return None


def main(argv=None) -> int:
    import argparse
    ap = argparse.ArgumentParser(description="NET WATCH: one look now (silent posts -> probe -> one no-admin remedy)")
    ap.add_argument("--probe", action="store_true", help="only probe the network and print the class")
    a = ap.parse_args(argv)
    if a.probe:
        p = probe()
        print(json.dumps({**p, "class": classify(p)}))
        return 0
    print(json.dumps(maybe_run(by="cli") or {"act": "off"}))
    return 0


if __name__ == "__main__":
    sys.exit(main())
