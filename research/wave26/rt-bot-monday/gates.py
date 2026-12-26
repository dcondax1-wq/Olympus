"""An entry put to the real entry gate of every account of the simulated PC at 10:00: python -X utf8 gates.py [repo root]. Nothing is sent."""
import contextlib, io, os, sys, types
ROOT = os.path.abspath(sys.argv[1]) if len(sys.argv) > 1 else os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
sys.path.insert(0, ROOT); os.chdir(ROOT)
from tools import rehearse_monday as M
from tools.rehearse_monday import at, F
def ask(out, broken):
    def go(d):
        b, now = d.bot, int(d.rig.now); px = d.rig.fake.price
        ent = {"entry_t": now - 5, "dir": 1, "entry": px, "stop": px - 20, "target": px + 60, "qty": 1, "tf": "1m"}
        act = {"sym": "NQ", "side": "buy", "qty": 1, "entry": px, "stop": px - 20, "target": px + 60, "entry_t": now - 5}
        def t(n, f):
            try: r = f()
            except Exception as e: r = f"RAISED {e!r}"
            out.append((n, "paused" if "paused by you" in str(r) else "ENTRY GOES OUT" if r is None else str(r)[:110]))
        if broken: b.day_pnl_routed = lambda: (_ for _ in ()).throw(ValueError("a damaged ledger row"))
        t("50K (LIT)", lambda: b._guard_entry(ent, 1, "NQ", now))
        t("ATLAS 25K", lambda: b.acct_b.guard(act, now - 5, now))
        for ar in b._rapid_atlases(): t(f"ATLAS on {getattr(ar, 'label', 'a Rapid')}", lambda: ar.guard(act, now - 5, now))
        t("extra accounts (LIT copies)", lambda: b.accts.bot_block(ent, now))
    return go
for pause in (None, "cut"):
    for broken in (0, 1):
        out = []; e = io.StringIO()
        with contextlib.redirect_stderr(e), contextlib.redirect_stdout(io.StringIO()): r = M.Day("g", start=at(9, 40), until=at(10, 5), pause=pause, faults=[F(at(10), ask(out, broken))]).run()
        print(f"pause file {'cut by a power cut' if pause else 'none at all, no word'}, {'a broken guard' if broken else 'guards fine'}:", *out, sep="\n   ")
