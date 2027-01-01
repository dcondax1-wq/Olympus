"""The hands on the PC (core/win/hands.py, dial.py, desk.py) against the REAL calls of Windows, as Wine has them: pretend programs with their true names open real windows, and every key that
arrives in them is written down. What Wine cannot show: Discord and Spotify themselves, the buttons in them (UI Automation), the microphone note is written by the pretend Discord.
   on Linux:   WINEPY=/folder/with/python.exe python3 -X utf8 -m tests.test_p0101_pchands_wine        (the "python" package of nuget.org, tools/; wine and Xvfb) ; without WINEPY it is skipped
This one file is all three: the Linux side that starts it, the driver inside Windows, and the pretend program."""
import json, os, pathlib, re, shutil, subprocess, sys, tempfile, threading, time


def program(name, title, log):
    """one window of a pretend program: keys go to the log; Discord knows its finder, its call key and its links"""
    import ctypes; from ctypes import wintypes as T
    u, k = ctypes.WinDLL("user32"), ctypes.WinDLL("kernel32"); V = ctypes.c_void_p; PROC = ctypes.WINFUNCTYPE(ctypes.c_ssize_t, V, T.UINT, V, ctypes.c_ssize_t); u.DefWindowProcW.argtypes, u.DefWindowProcW.restype = [V, T.UINT, V, ctypes.c_ssize_t], ctypes.c_ssize_t
    u.CreateWindowExW.restype, u.CreateWindowExW.argtypes = V, [T.DWORD, T.LPCWSTR, T.LPCWSTR, T.DWORD, *[ctypes.c_int] * 4, V, V, V, V]; u.SetWindowTextW.argtypes = [V, T.LPCWSTR]; u.GetKeyState.restype = ctypes.c_short; u.SetTimer.argtypes = [V, ctypes.c_size_t, T.UINT, V]; u.DestroyWindow.argtypes = [V]
    class C(ctypes.Structure): _fields_ = [("style", T.UINT), ("proc", PROC), ("a", ctypes.c_int), ("b", ctypes.c_int), ("inst", V), ("icon", V), ("cur", V), ("back", V), ("menu", T.LPCWSTR), ("name", T.LPCWSTR)]
    log = pathlib.Path(log); S = {"find": None, "on": False, "link": log.with_suffix(".link")}; FRIENDS = ["Nova_7", "K1 TRX9", "Kay"]
    def note(x): open(log, "a", encoding="utf-8").write(json.dumps(x) + "\n")
    def mic(on):
        import winreg
        with winreg.CreateKey(winreg.HKEY_CURRENT_USER, r"Software\Microsoft\Windows\CurrentVersion\CapabilityAccessManager\ConsentStore\microphone\NonPackaged\C:#Users#sam#AppData#Local#Discord#app-1.0#Discord.exe") as h: winreg.SetValueEx(h, "LastUsedTimeStart", 0, winreg.REG_QWORD, int((time.time() + 11644473600) * 1e7)); winreg.SetValueEx(h, "LastUsedTimeStop", 0, winreg.REG_QWORD, 0 if on else int((time.time() + 11644473601) * 1e7))
    def proc(h, m, w, l):
        w = w or 0; ctrl = u.GetKeyState(0x11) < 0
        if m == 0x0100:                                                                                               # a key goes down
            if w in (0x10, 0x11, 0x12): return 0
            note(["key", ("ctrl+" if ctrl else "") + hex(w)])
            if name == "Discord" and ctrl and w == 0x4B: S["find"] = ""
            elif name == "Discord" and ctrl and w == 0xDE and "@" in S["title"]: S["on"] = True; mic(True); note(["RING", S["title"]])
            elif name == "Discord" and w == 0x1B: S["find"] = None
            elif name == "Discord" and w == 0x0D and S["find"] is not None:
                q = re.sub(r"[^a-z0-9]", "", S["find"].lower()); f = next((f for f in FRIENDS if q and re.sub(r"[^a-z0-9]", "", f.lower()).startswith(q[:3])), None); S["find"] = None
                if f: S["title"] = f"Discord | @{f}"; u.SetWindowTextW(h, S["title"])
        elif m == 0x0102 and w >= 32:
            note(["char", chr(w)])
            if S["find"] is not None: S["find"] += chr(w)
        elif m == 0x0113 and S["link"].exists():
            i = re.sub(r"\D", "", S["link"].read_text()); S["link"].unlink(); S["title"] = {"111111111111111111": "(2) Discord | @Nova_7", "222222222222222222": "Discord | @xX_dark_Xx"}.get(i, S["title"]); u.SetWindowTextW(h, S["title"])
        elif m == 0x0010: note(["close"]); u.DestroyWindow(h); return 0
        elif m == 0x0002: u.PostQuitMessage(0); return 0
        return u.DefWindowProcW(h, m, w, l)
    S["title"] = title; p = PROC(proc); c = C(0, p, 0, 0, None, None, None, 6, None, "OLY" + name); u.RegisterClassW(ctypes.byref(c)); h = u.CreateWindowExW(0, "OLY" + name, title, 0x10CF0000, 60, 60, 700, 500, None, None, None, None); u.SetTimer(h, 1, 100, None)
    if name == "Discord": mic(False)
    note(["up", h]); m = T.MSG()
    while u.GetMessageW(ctypes.byref(m), None, 0, 0) > 0: u.TranslateMessage(ctypes.byref(m)); u.DispatchMessageW(ctypes.byref(m))


def driver(folder):
    """inside Windows: the real engine and the real hands"""
    import winreg
    d = pathlib.Path(folder); here, me = pathlib.Path(sys.executable).parent, str(pathlib.Path(__file__)); good = bad = 0
    def ok(n, v, x=""):
        nonlocal good, bad; good, bad = good + bool(v), bad + (not v); print(f"[{'PASS' if v else 'FAIL'}] {n}" + ("" if v else f" | {str(x)[:400]}"), flush=True)
    def log(n): f = d / f"{n}.log"; return [json.loads(l) for l in f.read_text("utf-8").splitlines()] if f.exists() else []
    def typed(n): return "".join(x[1] for x in log(n) if x[0] == "char")
    def run(n, title): subprocess.Popen([str(here / f"{n}.exe"), "-X", "utf8", me, "--program", n, title, str(d / f"{n}.log")], stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    def wait(f, s=12):
        e = time.time() + s
        while time.time() < e:
            if f(): return True
            time.sleep(.1)
        return False
    with winreg.CreateKey(winreg.HKEY_CLASSES_ROOT, r"discord\shell\open\command") as h: winreg.SetValueEx(h, "", 0, winreg.REG_SZ, f'"{here / "Discord.exe"}" "{me}" --link "{d / "Discord.link"}" "%1"')
    with winreg.CreateKey(winreg.HKEY_CLASSES_ROOT, r"discord") as h: winreg.SetValueEx(h, "URL Protocol", 0, winreg.REG_SZ, "")
    from core import store, tools, tools_mac as M
    tools.load(); ok("every part of the engine starts on Windows", not tools.BROKEN, tools.BROKEN)
    from core.win import desk, dial, hands
    H = hands.now; say = lambda s: tools.call("pc_say", {"text": s}); W = lambda n: next((w for w in H.windows() if w["exe"] == n + ".exe"), None); M.apps = lambda: {}
    def field(want="", seconds=2):          # Wine has no PowerShell: what the pretend Discord knows itself
        x = False
        for k in log("Discord"): x = k[1] == "ctrl+0x4b" if k[0] == "key" and k[1] in ("ctrl+0x4b", "0xd", "0x1b") else x
        return "search" if x else "text"
    H.field = field
    for n, t in (("Notes", "letter.txt - Notes"), ("NinjaTrader", "Control Center"), ("Spotify", "Spotify Free"), ("Discord", "Discord | @Kay")): run(n, t); ok(f"{n} is seen, with its program and title", wait(lambda: W(n) and W(n)["title"] == t), H.windows())
    S = H.screens()[0]; ok("the screen", S["w"] == 1600 and S["main"], S)

    n = W("Notes"); ok("to the front", H.focus(n) and H.front()["id"] == n["id"], H.front()); ok("letters go into it, also an accent and a smile", H.type(n, "hello résumé 😀") == "ok" and wait(lambda: typed("Notes").startswith("hello résumé")), typed("Notes"))
    nt = W("NinjaTrader"); before = [x for x in log("NinjaTrader") if x[0] != "up"]
    ok("NinjaTrader: not focused, moved, closed, typed into", not H.focus(nt) and not H.place(nt, 0, 0, 300, 300) and not H.close(nt) and not H.show(nt, "min") and H.type(nt, "x") == "no" and not H.press(nt, "ctrl+k"))
    H._u().SetForegroundWindow(nt["id"]); wait(lambda: (H.front() or {}).get("id") == nt["id"]); ok("with NinjaTrader in front not one key leaves", H.front()["id"] == nt["id"] and not H.press(n, "ctrl+k") and H.type(n, "secret") == "moved", H.front())
    r = say("type hello there"); ok("\"type ...\" with NinjaTrader in front is refused", not r["ok"] and not r.get("approval") and "never type" in r["say"], r); time.sleep(.3); ok("nothing arrived in NinjaTrader", [x for x in log("NinjaTrader") if x[0] != "up"] == before, log("NinjaTrader"))

    r = say("put notes on the left and discord on the right"); time.sleep(.5); a, b = W("Notes"), W("Discord"); ok("side by side", r["ok"] and (a["x"], a["w"], b["x"], b["w"]) == (0, 800, 800, 800) and a["h"] == S["h"], (r, a, b))
    r = say("put the windows back"); time.sleep(.4); ok("and back", r["ok"] and (W("Notes")["x"], W("Notes")["w"]) == (60, 700), (r, W("Notes")))
    r = say("maximize notes"); ok("full", r["ok"] and wait(lambda: W("Notes")["max"], 3), r); r = say("minimize notes"); ok("down", r["ok"] and wait(lambda: W("Notes")["min"], 3), r)
    r = say("minimize everything"); time.sleep(.5); ok("all down but NinjaTrader", r["ok"] and W("Discord")["min"] and not W("NinjaTrader")["min"], (r, H.windows()))

    def off(): k = winreg.OpenKey(winreg.HKEY_CURRENT_USER, r"Software\Microsoft\Windows\CurrentVersion\CapabilityAccessManager\ConsentStore\microphone\NonPackaged\C:#Users#sam#AppData#Local#Discord#app-1.0#Discord.exe", 0, winreg.KEY_SET_VALUE); winreg.SetValueEx(k, "LastUsedTimeStop", 0, winreg.REG_QWORD, 7); k.Close()
    rings = lambda: [x[1] for x in log("Discord") if x[0] == "RING"]
    ok("a door for discord: links", H.knows("discord") and not H.knows("nosuchthing")); ok("no call on", H.mic("discord") is False, H.mic("discord"))
    def note(version, start, stop):
        with winreg.CreateKey(winreg.HKEY_CURRENT_USER, rf"Software\Microsoft\Windows\CurrentVersion\CapabilityAccessManager\ConsentStore\microphone\NonPackaged\C:#Users#sam#AppData#Local#Discord#{version}#Discord.exe") as k: winreg.SetValueEx(k, "LastUsedTimeStart", 0, winreg.REG_QWORD, start); winreg.SetValueEx(k, "LastUsedTimeStop", 0, winreg.REG_QWORD, stop)
    note("app-0.8", 133_000_000_000_000_000, 0); ok("a call a power cut left open long ago is no call", H.mic("discord") is False, H.mic("discord")); t0 = time.time()
    r = say("call Nova 7 on discord"); ok("the first call ever: the chat opens, one question, nothing rings", r.get("approval") and "Nova_7" in r["say"] and "Discord warns" in r["say"] and not [x for x in log("Discord") if x[0] == "RING"], (r, log("Discord")[-25:])); from core import server; server.approve(r["approval"], True); wait(lambda: rings()); off(); (d / "Discord.log").write_text(""); H.focus(W("Discord")); dial.chat("Kay"); t0 = time.time()
    r = say("call Nova 7 on discord"); ok("CALL by name: the finder, the chat, the key, and it rings the right one", r.get("rings") and [x for x in log("Discord") if x[0] == "RING"] == [["RING", "Discord | @Nova_7"]], (r, log("Discord")[-25:])); print(f"       that took {time.time() - t0:.1f} s", flush=True)
    r = say("call Kay on discord"); ok("while in a call nothing else rings", not r["ok"] and "already" in r["say"], r)
    off(); r = tools.call("pc_call", {"who": "D1", "id": "https://discord.com/channels/@me/222222222222222222"}); ok("a link whose chat has another name: one question, nothing rings", r.get("approval") and "xX_dark_Xx" in r["say"] and len(rings()) == 1, (r, rings()))
    r = server.approve(r["approval"], True); ok("his yes rings it", r.get("rings") and rings()[-1] == "Discord | @xX_dark_Xx", (r, rings())); off()
    r = tools.call("pc_call", {"who": "D1", "id": "222222222222222222"}); ok("and the next time it just rings", r.get("rings") and len(rings()) == 3, (r, rings())); off()
    r = tools.call("pc_call", {"who": "Zed Nobody"}); ok("nobody by that name: nothing rings", not r.get("rings") and not r["ok"] and len(rings()) == 3, (r, rings()))
    g = lambda job, **k: dial.hand({"job": job, **k}); u1, u2 = (f"discord://-/channels/@me/{x * 18}" for x in "12"); r = g("call", url=u1, expect=["Somebody"]); ok("the question of the CALLS team: a wrong title rings nobody", r == {"ok": False, "why": "who", "title": "Nova_7"} and len(rings()) == 3, (r, rings()))
    r = g("call", url=u1, expect=["Nova 7"]); ok("the right one rings", r == {"ok": True, "state": "rings", "title": "Nova_7"} and len(rings()) == 4, (r, rings())); r = g("call", url=u2, expect=["xX_dark_Xx"]); ok("in a call: busy", r["why"] == "busy" and len(rings()) == 4, r); off(); r = g("open", find="Kay"); ok("only open", r == {"ok": True, "state": "open", "title": "Kay"} and len(rings()) == 4, r)
    r = [g("call", url="discord://-/channels/@me/1;calc"), g("call", find="a&b"), g("call"), g("format")]; ok("anything that is no address is turned away", all(x["why"] == "address" for x in r), r); r = g("mute"); ok("mute in Discord", r["ok"], r)
    r = tools.call("pc_message", {"who": "Kay", "text": "running late"}); ok("a message stands in the box, Enter stays his", r["ok"] and wait(lambda: typed("Discord").endswith("running late"), 3) and [x for x in log("Discord") if x[0] in ("key", "char") and x[1] != "0xe7"][-1] == ["char", "e"], (r, log("Discord")[-5:]))

    say("open notes"); r = say("type see you at noon in notes"); ok("type: he sees what and where first", r.get("approval") and "see you at noon" in r["say"] and "Notes" in r["say"] and "noon" not in typed("Notes"), r)
    r = server.approve(r["approval"], True); ok("then it is typed", r["ok"] and wait(lambda: typed("Notes").endswith("see you at noon"), 3), (r, typed("Notes")))
    r = say("copy"); r = tools.call("pc_copy", {"text": "one\ntwo é"}); import ctypes; u = H._load()[0]; k = H._load()[1]; u.OpenClipboard(None); u.GetClipboardData.restype = ctypes.c_void_p; g = u.GetClipboardData(13); p = k.GlobalLock(g); got = ctypes.wstring_at(p); u.CloseClipboard(); ok("the clipboard", r["ok"] and got == "one\r\ntwo é", (r, got))
    v = H.volume(); print(f"       sound: {v}", flush=True)
    if v and not say("volume 40")["ok"]: ok("Wine's speaker takes no number, and he is told so", "did not take" in say("volume 40")["say"])
    elif v: r = say("volume 40"); ok("the sound to 40", r["ok"] and r["level"] == 40 and H.volume()[0] == 40, r); say("mute"); ok("silent", H.volume()[1] is True, H.volume()); r = say("unmute"); ok("and back", r["level"] == 40 and not H.volume()[1], r); r = say("turn it up a bit"); ok("louder", r["level"] == 52, r)
    ok("the play key is taken", say("next song")["ok"]); r = say("what windows are open on my pc"); ok("what is open", r["ok"] and "Discord" in r["say"] and "NinjaTrader" in r["say"], r); ok("who is busy", isinstance(H.busiest(.3), list)); r = say("what is slowing my pc"); ok("what slows it", r["ok"], r)
    r = say("close notes"); ok("closed the normal way", r["ok"] and "closed" in r["say"] and log("Notes")[-1] == ["close"], (r, log("Notes")[-2:])); r = say("close ninjatrader"); ok("NinjaTrader stays", W("NinjaTrader") and "yours" in r["say"], r)
    print(f"{good}/{good + bad}", flush=True)
    for n in ("NinjaTrader", "Spotify", "Discord"): w = W(n); w and H._load()[0].PostMessageW(w["id"], 0x0010, None, None)


def linux():
    py = pathlib.Path(os.environ.get("WINEPY") or "/nowhere")
    if not (py / "python.exe").is_file() or not shutil.which("wine") or not shutil.which("Xvfb"): print("SKIPPED: no Wine with a Windows Python here (see the first lines of this file)"); return 0
    for n in ("Discord", "Spotify", "NinjaTrader", "Notes"): shutil.copyfile(py / "python.exe", py / f"{n}.exe") if not (py / f"{n}.exe").exists() else None
    d = pathlib.Path(tempfile.mkdtemp(prefix="wine-")); pre = pathlib.Path(os.environ.get("WINEPREFIX") or d / "prefix"); (d / ".asoundrc").write_text("pcm.!default { type null }\nctl.!default { type null }\n"); X = subprocess.Popen(["Xvfb", ":78", "-screen", "0", "1600x900x24"], stderr=subprocess.DEVNULL); time.sleep(1)
    root = pathlib.Path(__file__).resolve().parents[1]; z = lambda p: "Z:" + str(p).replace("/", "\\"); env = {"PATH": "/usr/bin:/bin", "HOME": str(d), "WINEPREFIX": str(pre), "DISPLAY": ":78", "WINEDEBUG": "-all", "PYTHONPATH": z(root), "PYTHONDONTWRITEBYTECODE": "1", "OLYMPUS_TEST": "1", "OLYMPUS_HOME": z(d / "oly")}
    try:
        if not (pre / "system.reg").exists(): subprocess.run(["wineboot", "-i"], env=env, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=200)
        p, got = subprocess.Popen(["wine", str(py / "python.exe"), "-X", "utf8", z(pathlib.Path(__file__).resolve()), "--driver", z(d)], env=env, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.STDOUT), []
        t = threading.Thread(target=lambda: [got.append(l) for l in p.stdout], daemon=True); t.start(); end = time.time() + 75
        while p.poll() is None and time.time() < end: time.sleep(.3)
        t.join(1)          # Windows' Python starts only with a real pipe here; what hangs is cut, what it said so far is shown
        if p.poll() is None: p.kill(); got.append(b"FAIL too slow\n")
        r = b"".join(got).decode("utf-8", "replace")
        r = "\n".join(l for l in r.splitlines() if "ALSA" not in l); print(r); return 0 if re.search(r"^(\d+)/\1$", r, re.M) and "FAIL" not in r else 1
    finally: subprocess.run(["wineserver", "-k"], env=env, stderr=subprocess.DEVNULL); X.terminate(); shutil.rmtree(d, True)


if __name__ == "__main__":
    a = sys.argv[1:]
    if a[:1] == ["--program"]: program(*a[1:4])
    elif a[:1] == ["--link"]: pathlib.Path(a[1]).write_text(a[2])
    elif a[:1] == ["--driver"]:
        try: driver(a[1])
        except BaseException: import traceback; print("FAIL it stopped\n" + traceback.format_exc(), flush=True)
        os._exit(0)
    else: sys.exit(linux())
