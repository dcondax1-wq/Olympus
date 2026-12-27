"""The pause file attacked: python -X utf8 research/wave26/rt-bot-monday/pause_attack.py. True = trading stays off."""
import datetime as dt, json, os, sys, tempfile
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))); sys.path.insert(0, ROOT)
from engine import entry_pause as E
ts = lambda *a: dt.datetime(*a, tzinfo=E.ET).timestamp()
MON = ts(2026, 12, 28, 11); WORD = json.dumps({"set": "2026-12-22T05:30", "until": "2027-01-05", "keepalive": True})
class B: pass
def case(name, fn, now=MON, want=True):
    with tempfile.TemporaryDirectory() as t:
        d = os.path.join(t, "data"); os.makedirs(d); p = os.path.join(d, E.NAME); off = os.path.join(t, "trading_off.json"); open(off, "w").write(WORD)
        keep = E._REAL, E.OFF_PATH; E._REAL, E.OFF_PATH = p, off; b = B(); b.state_path = os.path.join(d, "live_state.json")
        try: 
            x = fn(p, off, d); now = x if isinstance(x, float) else now
            E.time = type("T", (), {"time": staticmethod(lambda: now), "sleep": staticmethod(lambda s: None)})
            try: got = E.problem(b, now) is not None
            except Exception as e: got = f"RAISED {e.__class__.__name__} (guards let the entry through)"
            print(f"{'ok  ' if got is want else 'HOLE'} {name}: trading off = {got}, keep-alive let through = {E.allows_keepalive(p, now)}")
            return got is want
        finally: E._REAL, E.OFF_PATH = keep
def w(path, b): open(path, "wb").write(b)
def resumed_then_paused(p, off, d):
    E.clear(p, MON - 86400); E.set_pause("2027-01-05", MON - 86000, p, keepalive=True); os.remove(p)
def resumed_then_short(p, off, d):
    E.clear(p, MON - 7200); E.set_pause("09:30", MON - 7100, p); 
full = lambda u, **k: json.dumps({"until": u, "label": "x", **k})
def readonly(p, off, d):
    real = open
    E.open = lambda f, m="r", **k: (_ for _ in ()).throw(PermissionError(13, "denied")) if "w" in m else real(f, m, **k)
    try: print("     clear says", E.clear(p, MON - 60))
    finally: del E.open
def locked(p, off, d):
    w(p, full(int(ts(2027, 1, 5)), keepalive=True).encode()); real = os.remove
    def rm(f): raise PermissionError(13, "in use")
    os.remove = rm
    try: print("     clear says", E.clear(p, MON - 60))
    except Exception as e: print("     clear RAISED", repr(e))
    finally: os.remove = real
C = [("file missing", lambda p, o, d: None), ("wrong encoding (UTF-16)", lambda p, o, d: w(p, WORD.encode("utf-16"))), ("a folder in its place", lambda p, o, d: os.makedirs(p)),
 ("until = NaN", lambda p, o, d: w(p, b'{"until": NaN}')), ("until = a 400-digit number", lambda p, o, d: w(p, b'{"until": 1' + b"0" * 400 + b"}")), ("until true", lambda p, o, d: w(p, b'{"until": true}')),
 ("pause file with a BOM", lambda p, o, d: w(p, b"\xef\xbb\xbf" + full(int(ts(2027, 1, 5))).encode())),
 ("trading_off.json saved by Notepad (BOM), pause file lost", lambda p, o, d: w(o, b"\xef\xbb\xbf" + WORD.encode())), ("trading_off.json cut, pause file lost", lambda p, o, d: w(o, WORD[:40].encode())),
 ("trading_off.json zero bytes (same power cut), pause file lost", lambda p, o, d: w(o, b"\0" * 90)),
 ("he resumed, paused again to Jan 5, then that file is lost", resumed_then_paused),
 ("PC clock back in 2020 after the power cut, file lost", lambda p, o, d: float(ts(2020, 1, 1, 9))), ("PC clock 1 day behind his word, file lost", lambda p, o, d: float(ts(2026, 12, 21, 9)))]
if __name__ == "__main__":
    r = [case(*c) for c in C]
    r += [case("he resumed, then paused until 9:30: at 11:00 he trades again", resumed_then_short, want=False), case("his resume with data/ not writable", readonly, want=False), case("his resume with the file locked", locked, want=False)]
    r += [case("Jan 4 23:59:59 ET", lambda *a: float(ts(2027, 1, 5) - 1)), case("Jan 5 00:00 ET with no word from him", lambda *a: float(ts(2027, 1, 5)), want=False)]
    print(sum(r), "of", len(r))
