"""How long until ATLAS's paper trades say 'works again' after a stop (the mirror test), and how often wrongly. -> restart.json"""
import json, os
import numpy as np
import core as C
from money import restart_line, M, PICK
SP = C.SP
if __name__ == "__main__":
    P = {k: C.pool(k)[0] for k in ("H1", "H2", "2026", "OLD")}
    up, out = restart_line(), {}
    for k, w, g in (("like Jan-Jun 2026", "GOOD", "H1"), ("like Jul-Dec 2026", "GOOD", "H2"), ("half as good", "HALF", "2026"), ("dead", "DEAD", "2026"), ("bad", "BAD", "2026")):
        R, U, S = C.paths(w, 252, 3000, 77, {"good": P[g], "old": P["OLD"]})
        at = C.ring(SP.stat(PICK, R, U, M, up=True), S, up)
        out[k] = {"in63": round(100 * float((at < 63).mean()), 1), "in126": round(100 * float((at < 126).mean()), 1), "in252": round(100 * float((at < 252).mean()), 1), "median_days": int(np.median(at)) if np.median(at) < 10 ** 5 else None}
    out["line"] = up
    json.dump(out, open(os.path.join(C.HERE, "restart.json"), "w"), indent=1); print(json.dumps(out, indent=0))
