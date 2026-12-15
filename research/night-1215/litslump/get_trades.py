"""Regenerate LIT trades (live settings, run lit_live reproduced) to the newest bars, via tools/edge_health (no live change)."""
import json, os, sys
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
sys.path.insert(0, ROOT)
from tools import edge_health as eh
hb = eh.heartbeat_bars(False); vix = eh.vix_frame(False)
xdir, sh = eh.extended_dir(hb, vix)
T, sess, base_end, fresh = eh.lit_trades(xdir)
out = os.path.join(os.path.dirname(os.path.abspath(__file__)), "lit_trades_to_1211.json")
json.dump({"shifts": sh, "base_end": base_end, "sessions": sess, "trades": T}, open(out, "w"), default=str)
print(len(T), len(sess), sess[0], sess[-1], base_end)
