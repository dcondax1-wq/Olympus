"""The phone's PC control checklist + the four pillars' one line each (day-zerotouch2 2026-11-24).

Owner 2026-11-24: "after ONE last PC step everything runs with zero clicks or from my phone in under 30 seconds". The 15-minute
PC report (tools/pc_report.py) adds ONE small public block "ck" to its ext post; the phone page tools/web_public/pc/ reads it:

  pc   1 (the post itself is the sign of life; the page ages it)       srv  the bot server answers (1 / 0; 1 also when its own fresh
                                                                       heartbeat says running and only the port probe failed: then sp 0)
  nt   [running 1/0/None, connected 1/0/None, auto-connect 1/0/None]   acc  [[label, armed 1/0, auto-resume 1/0, keep-alive 1/0], ...]
  ka   [on, of] keep-alive switches of the armed real accounts         up   {"v": HEAD sha7, "p": pending sha7 | None, "b": blocked by [..]}
  tr   [tick days, study days, recorder on 1/0] | None                bz   BLITZ "on" / "paper" / "off"
  clk  [ok 1/0/None, drift s]                                          pl   [[pillar, state, words], ...] LIT / ATLAS / LAB / OF
  need the ONE thing the owner must do AT THE PC (None = nothing) as {"k": key, "t": plain words}
  og   POSEIDON's Sim lane + graduation progress (engine/of_grad.tiny: on, a, n, need, pf, usd, dd, gap, st, y, last, run, td)

Labels only (Zlarior 50K, ATLAS 25K, ...): never an account id, a name, a folder or a URL (the topic is public; the privacy pass
runs on top). Read-only: it never arms, starts, opens or changes anything. Every reader is soft: a missing piece is None.
  python -X utf8 -m engine.pc_checklist          this PC's block + the need line
Tests: python -X utf8 -m tests.test_pc_checklist
"""
from __future__ import annotations

import json
import os
import re
import sys
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
# e4-publabel 2026-12-02 (privacy rule for hidden lanes): ck rides a PUBLIC topic, so the hidden paper lane's pillar is "LAB", never its
# name. Readers use is_lane() (the new label + "BLITZ" in older posts still on the topic). tests.test_public_lane_label.
LANE_LABEL = "LAB"
PILLARS = ("LIT", "ATLAS", LANE_LABEL, "OF")


def is_lane(p) -> bool:
    """A ck.pl row of the hidden paper lane (the neutral label, or its old name in older posts)."""
    return isinstance(p, (list, tuple)) and bool(p) and p[0] in (LANE_LABEL, "BLITZ")
_AUTOCONNECT = re.compile(r"(?i)<(?:ConnectOnStartup|IsConnectOnStartup|AutoConnect|ConnectAtStartup)>\s*(true|false)\s*<")


def _i(v):
    return None if v is None else int(bool(v))


_AUTO_TAGS = ("connectonstartup", "isconnectonstartup", "autoconnect", "connectatstartup")   # = tools/pc_setup.AUTO_TAGS
_NAME_TAGS = ("name", "connectionname", "displayname")
_SKIP_CONN = re.compile(r"simulat|playback|replay", re.I)                                    # = tools/pc_setup.SKIP_CONN


def _xml_local(tag) -> str:
    return str(tag).rsplit("}", 1)[-1].lower() if isinstance(tag, str) else ""


def autoconnect_from_xml(txt: str) -> bool | None:
    """config.xml text -> True / False for the REAL connections' 'Connect on startup', None = nothing to say. NinjaTrader's own
    'Simulation' / 'Playback' connections are left out (owner 2026-12-15 screenshot: MFFU runs on the Simulation connection,
    which comes up with NinjaTrader's login and has no Configure box, so a False there is not something he can tick).
    Unparsable XML: the old text scan, still without Simulation / Playback."""
    try:
        import xml.etree.ElementTree as ET
        root = ET.fromstring(txt.lstrip("\ufeff").encode("utf-8"))
    except Exception:  # noqa: BLE001
        vals = [m.group(1).lower() == "true" for m in _AUTOCONNECT.finditer(txt)]
        return (True if any(vals) else False) if vals and not _SKIP_CONN.search(txt) else None
    parents = {c: p for p in root.iter() for c in p}
    vals = []
    for el in root.iter():
        if _xml_local(el.tag) not in _AUTO_TAGS or (el.text or "").strip().lower() not in ("true", "false"):
            continue
        name = None
        node = parents.get(el)
        for nd in (node, parents.get(node) if node is not None else None):
            if nd is None or name:
                continue
            for ch in list(nd):
                if _xml_local(ch.tag) in _NAME_TAGS and (ch.text or "").strip():
                    name = ch.text.strip()
                    break
            if not name:
                for k, v in nd.attrib.items():
                    if _xml_local(k) in _NAME_TAGS and str(v).strip():
                        name = str(v).strip()
                        break
        if not name or _SKIP_CONN.search(name):
            continue
        vals.append(el.text.strip().lower() == "true")
    return (True if any(vals) else False) if vals else None


def nt_autoconnect(folder: str | None) -> bool | None:
    """NinjaTrader 8's 'Connect on startup' of the real (non-Simulation) connections from its config.xml (best effort:
    NinjaTrader keeps no documented key, so None = not readable or no such connection here)."""
    if not folder:
        return None
    try:
        with open(os.path.join(folder, "config.xml"), encoding="utf-8", errors="replace") as fh:
            txt = fh.read(4_000_000)
    except OSError:
        return None
    return autoconnect_from_xml(txt)


def _git(root):
    from .self_heal import make_git
    return make_git(root)


def version(root: str = ROOT, git=None) -> dict:
    """{"v": HEAD sha7, "p": the update source's newer sha7 (fetched by the hourly auto-update) | None}. Never raises."""
    git = git or _git(root)
    out = {"v": None, "p": None}
    try:
        c, head = git("rev-parse", "HEAD")
        head = head.strip() if c == 0 else ""
        out["v"] = head[:7] or None
        from . import autoupdate
        src = autoupdate.source(root)
        c, new = git("rev-parse", "--verify", "-q", f"{src['remote']}/{src['branch']}")
        new = new.strip() if c == 0 else ""
        if head and new and new != head and git("merge-base", "--is-ancestor", head, new)[0] == 0:
            out["p"] = new[:7]
    except Exception:  # noqa: BLE001
        pass
    return out


def local(root: str = ROOT, now=None, git=None) -> dict:
    """What only this PC can see (read from its own files): accounts + auto-resume + keep-alive, the version, NinjaTrader's
    connection + auto-connect, the clock. Never raises."""
    now = time.time() if now is None else now
    out = {"acc": [], "ka": None, "up": version(root, git), "nt_conn": None, "nt_auto": None, "clk": None}
    try:
        from . import go, keepalive
        from .ninjatrader import is_sim
        armed = [a for a in go.armed_accounts() if not is_sim(a[2])]
        on, _off = go.autoresume_rows(armed=armed)
        kc = keepalive.load_config(None, path=go._ka_path()).get("accounts") or {}
        for key, lbl, _name in armed:
            short = lbl.split(" ..")[0]
            out["acc"].append([short, 1, int(short in on), int(kc.get(key) is True)])
        out["ka"] = [sum(1 for r in out["acc"] if r[3]), len(out["acc"])]
    except Exception:  # noqa: BLE001
        pass
    try:                                    # D2 2026-12-03: the hedging guard blocked a keep-alive 2+ sessions in a row
        from . import keepalive as _ka
        out["kah"] = [str(x)[:20] for x in _ka.hedge_stuck(now=now)][:3] or None
    except Exception:  # noqa: BLE001
        pass
    try:
        from . import autoresume
        out["nt_conn"] = autoresume.nt_connected({"adapter": "ninjatrader"})
    except Exception:  # noqa: BLE001
        pass
    try:
        from .self_heal import CLOCK_MAX_S, clock_drift, nt_folder
        out["nt_auto"] = nt_autoconnect(nt_folder())
        d = clock_drift(root, now)
        out["clk"] = None if d is None else [int(abs(d) <= CLOCK_MAX_S), round(d, 1)]
    except Exception:  # noqa: BLE001
        pass
    return out


def _bots(glance) -> dict:
    return {str(b.get("id")): b for b in (glance or {}).get("bots") or [] if isinstance(b, dict) and b.get("id")}


def pillars(glance, blitz, tr, running, bp=None, bl=None, og=None) -> list:
    """[[pillar, state, words]] state: run (trading, armed) / on (running, not armed) / paper / off / wait."""
    bots = _bots(glance)
    out = []
    for pid, key in (("LIT", "lit"), ("ATLAS", "atlas")):
        b = bots.get(key)
        if not b:
            out.append([pid, "off" if running is False else "wait", "bot stopped" if running is False else "no word from the bot yet"])
        elif b.get("on") and b.get("armed"):
            out.append([pid, "run", "running, armed" + (f" ({b.get('mode')})" if b.get("mode") else "")])
        elif b.get("on"):
            out.append([pid, "on", "running, NOT armed" + (f": {str(b.get('nar'))[:50]}" if b.get("nar") else "")])
        else:
            out.append([pid, "off", "stopped"])
    bz = blitz if isinstance(blitz, dict) else {}
    pl = bp if isinstance(bp, dict) and bp.get("paper") and not bp.get("error") else None    # day-blitzready: the PAPER lane's own report
    sl = bl if isinstance(bl, dict) and bl.get("on") and bl.get("account") != "not Sim" else None   # day-blitz-sim: the Sim practice lane
    if sl:
        why0 = ""
        if not sl.get("n") and not sl.get("o"):          # night-blitz2: say WHY there are 0 trades (rule sat out / lane silent / missed)
            pr, m, age = sl.get("pr"), sl.get("m"), sl.get("age")
            if isinstance(age, int) and age > 30 and running is not False:
                why0 = f" (lane silent {age} min)"
            elif isinstance(pr, (int, float)) and pr < 0.8:
                why0 = " (quiet day: rule sits out)"
            elif isinstance(m, int) and m > int(sl.get("sk") or 0):
                why0 = f" ({m} model trades missed)"
        out.append([LANE_LABEL, "paper", f"practice on {sl.get('account')}: {sl.get('n', 0)} trades today{why0}, {sl.get('f') or 0} of "
                                      f"{sl.get('need') or 40} to graduate" + (" (GRADUATED: Decide card)" if sl.get("g") == "graduated" else
                                                                                " (shelved)" if sl.get("g") == "shelved" else
                                                                                " (backtest says no)" if sl.get("bt") == 0 else "")])
    elif pl and bp.get("fresh"):
        out.append([LANE_LABEL, "paper", f"paper lane: {bp.get('today_n', 0)} trades today"])
    elif bz and not bz.get("off"):
        out.append([LANE_LABEL, "paper" if "PAPER" in str(bz.get("badge") or "").upper() else "run", f"on ({str(bz.get('badge') or 'running').lower()})"])
    else:
        out.append([LANE_LABEL, "off", "off (hidden, paper only)"])
    t = tr if isinstance(tr, dict) else {}
    if t.get("on"):
        out.append(["OF", "run", f"recording ticks: {t.get('d', 0)} of {t.get('of', 60)} study days"])
    elif t:
        out.append(["OF", "off", f"recorder off ({t.get('d', 0)} days on disk)"])
    else:
        out.append(["OF", "wait", "tick recorder not set up yet"])
    try:                                    # day-of-ready: the POSEIDON Sim lane + its graduation progress (engine/of_grad, ck.og)
        from .of_grad import pillar_words
        lw = pillar_words(og)
        if lw:
            out[-1][2] = f"{out[-1][2]}; {lw}"
    except Exception:  # noqa: BLE001
        pass
    return out


def need(b: dict) -> dict | None:
    """The ONE thing that needs the owner AT THE PC, first match wins (None = nothing)."""
    nt = b.get("nt") or [None, None, None]
    if b.get("srv") == 0:
        return {"k": "server", "t": "Bot server is down: double-click tools/bat/BOTS_BACK.bat on the PC"}
    if nt[0] == 0:
        return {"k": "nt", "t": "NinjaTrader is closed: open it on the PC and log in (self-heal also tries within the hour)"}
    if nt[1] == 0:
        return {"k": "nt_conn", "t": "NinjaTrader is not connected: Connections > your MFFU connection (tick 'Connect on startup' once)"}
    acc = b.get("acc") or []
    bots = {p[0]: p for p in b.get("pl") or []}
    if any(bots.get(p, [None, None])[1] == "on" for p in ("LIT", "ATLAS")):
        return {"k": "arm", "t": "An account is running but NOT armed: START_BOT.bat on the PC and type I ACCEPT LIVE RISK"}
    if any(r[2] == 0 for r in acc):
        return {"k": "resume", "t": "Auto-resume is off for " + ", ".join(r[0] for r in acc if r[2] == 0)
                + ": START_BOT.bat once and type the phrase (it turns auto-resume on)"}
    blk = (b.get("up") or {}).get("b") or []
    if blk:
        return {"k": "update", "t": f"Update held back by {', '.join(blk[:2])} (a strategy / account file is never parked): send Claude this line"}
    clk = b.get("clk")
    if clk and clk[0] == 0:
        return {"k": "clock", "t": "PC clock is off: right-click FIX_CLOCK.bat > Run as administrator (once)"}
    kah = b.get("kah") or []
    if kah:
        return {"k": "ka_hedge", "t": "Keep-alive blocked 2+ days by the hedging guard on " + ", ".join(kah[:3]) + ": no hand trade? "
                                     "restart NinjaTrader (it rewrites its position files), or place 1 MNQ by hand"}
    if any(r[3] == 0 for r in acc):
        return {"k": "keepalive", "t": "Keep-alive is off for " + ", ".join(r[0] for r in acc if r[3] == 0) + ": KEEPALIVE_ON.bat on the PC"}
    if nt[2] == 0:
        # day-healthqa 2026-11-27: NinjaTrader's 'Connect on startup' read OFF (config.xml) and nothing above needed the owner. Today it is
        # connected, but after any restart (Windows Update, a crash, self-heal reopening NinjaTrader) it would sit DISCONNECTED: no trade,
        # and the 7-day keep-alive's order (MFFU closes an account after 7 days without a fill) would not reach MFFU. Last in the list:
        # only when nothing more urgent is open. None (not readable) says nothing.
        return {"k": "nt_auto", "t": "NinjaTrader 'Connect on startup' is OFF: Connections > Configure > your MFFU connection > tick "
                                     "'Connect on startup' > OK (once), so a restart reconnects by itself"}
    if b.get("sp") == 0:
        # f1-srvflag 2026-12-02: the port probe failed but the bot's own fresh heartbeat says it runs: nothing to do at the PC
        return {"k": "probe", "t": "PC report can't reach the bot's local page; the bot itself is running (nothing to do unless it stops reporting)"}
    return None


BZG_KEYS = ("f", "need", "pf", "net", "dd", "slip", "g", "pm", "since", "ga", "gs", "account")


def bzg(bl) -> dict | None:
    """wave-blitz 2026-12-02: the BLITZ Sim lane's graduation numbers (engine/blitz_lane.lane_tiny) for the cloud's Decide card
    (engine/blitz_grad.card_from_feed), only once graduated (~200 B, once). The "bzl" ext block is cut from trimmed posts (seen on the
    real feed 12-02), so the cloud job would never have seen a graduation. None while collecting / shelved."""
    if not isinstance(bl, dict) or bl.get("g") != "graduated":
        return None
    out = {k: (str(bl[k])[:60] if isinstance(bl[k], str) else bl[k]) for k in BZG_KEYS if bl.get(k) is not None}
    try:                                 # wave-blitz-rt: ck is public: an account id / email typed as grad_account never rides it
        from .blitz_grad import public_text, public_sim, DEFAULT_GA, DEFAULT_GS
        for k, dflt in (("ga", DEFAULT_GA), ("gs", DEFAULT_GS)):
            if k in out:
                out[k] = public_text(out[k], dflt)
        if "account" in out:
            out["account"] = public_sim(out["account"])
    except Exception:  # noqa: BLE001
        for k in ("ga", "gs", "account"):
            out.pop(k, None)
    return out


def block(loc: dict | None, glance=None, blitz=None, tr=None, sh=None, nt_running=None, server=None, running=None, bp=None, bl=None,
          og=None, hb_up=None) -> dict:
    """The public "ck" block from this PC's local view + what the report already holds. Pure. <= ~600 bytes."""
    loc = loc or {}
    up = dict(loc.get("up") or {})
    shd = sh if isinstance(sh, dict) else {}
    if "update_blocked" in (shd.get("need") or []) and shd.get("blk"):
        up["b"] = [str(x)[:40] for x in shd["blk"][:3]]
    if isinstance(shd.get("pk"), dict):
        up["k"] = shd["pk"]                           # the last auto-park (engine/self_heal.park_tiny)
    t = tr if isinstance(tr, dict) else {}
    probe_failed_hb_ok = server is not None and not server and bool(hb_up)   # f1-srvflag: the heartbeat's truth wins over the probe
    b = {"pc": 1, "srv": 1 if probe_failed_hb_ok else _i(server), "sp": 0 if probe_failed_hb_ok else None, "nt": [_i(nt_running), _i(loc.get("nt_conn")), _i(loc.get("nt_auto"))],
         "acc": [list(r) for r in (loc.get("acc") or [])][:8], "ka": loc.get("ka"), "up": {k: v for k, v in up.items() if v},
         "tr": [t.get("d", 0), t.get("of", 60), _i(t.get("on"))] if t else None,
         "clk": loc.get("clk"), "kah": loc.get("kah"), "pl": pillars(glance, blitz, tr, running, bp, bl, og),
         "og": og if isinstance(og, dict) else None,   # day-of-ready: POSEIDON graduation progress (engine/of_grad.tiny, <= ~160 B)
         "bzg": bzg(bl)}   # wave-blitz: BLITZ's graduation numbers ride ck (never cut) once graduated: "bzl" is cut from trimmed posts
    bz = next((p for p in b["pl"] if is_lane(p)), None)
    b["bz"] = bz[1] if bz else "off"
    b["need"] = need(b)
    return {k: v for k, v in b.items() if v is not None}


def pillar_lines(ck: dict | None) -> list:
    """One plain line per pillar (the PC post / the phone): 'LIT: running, armed'."""
    names = {"LIT": "LIT", "ATLAS": "ATLAS", LANE_LABEL: "Lab", "BLITZ": "Lab", "OF": "Order Flow"}
    return [f"{names.get(p[0], p[0])}: {p[2]}" for p in (ck or {}).get("pl") or []]


def main(argv=None) -> int:
    loc = local()
    b = block(loc)
    if "--json" in (argv or sys.argv[1:]):
        print(json.dumps(b, indent=1))
        return 0
    print(json.dumps(b, separators=(",", ":")))
    print("needs you at the PC: " + ((b.get("need") or {}).get("t") or "nothing"))
    return 0


if __name__ == "__main__":
    sys.exit(main())
