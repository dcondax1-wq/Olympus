"""DESIGN.md account test: grade maps on each bot's own MFFU account (combo_account engine, every MFFU rule). PAPER ONLY.
LIT alone on the Builder 50K (frow "Z": live two_week, room_f 0.4 to session 80); ATLAS alone on the Builder 25K (R("b25","A")).
-> results_accounts.json"""
import json, math, os, pickle, sys
import numpy as np
ROOT = "/tmp/claude-0/-home-user/1c5df1a3-c52b-5e3b-a05e-7ae8d672b70d/scratchpad/research-night"
HERE = os.path.dirname(os.path.abspath(__file__))
for p in (ROOT, os.path.join(ROOT, "tools"), os.path.join(ROOT, "tools", "money")):
    sys.path.insert(0, p)
import logging; logging.getLogger("engine.sizing").setLevel(logging.ERROR)
import combo_account as C
P = pickle.load(open(os.path.join(HERE, "mult.pkl"), "rb"))
SMAP = {"Z": "LIT", "A": "ATLAS"}
CUR = {"m": None}
_size = C.Book.size
N = int(os.environ.get("NPATHS", "1000"))


def size(self, t, room, cum, st):
    q = _size(self, t, room, cum, st)
    if CUR["m"] is None or q <= 0:
        return q
    m = CUR["m"].get((t["day"], int(t["et"])), 1.0)
    return 0 if m <= 0 else min(self.maxq, max(1, int(math.floor(q * m + 1e-9))))


C.Book.size = size


def row(bot):
    return C.frow("Z") if bot == "LIT" else {**C.R("b25", "A"), "live": "live", "vid": "A25"}


def job(a):
    bot, key, mk = a
    C._patch_account_b()
    CUR["m"] = None if key == "live" else P["mult"][f"{bot}_{key}"]
    r = row(bot)
    De = C.combo_days(r["eval"]); cell = C.cell_of(r)
    res = []
    for seq in C.day_paths(mk, N, length=C.H_EVAL, seed=C.SEED_SLOT):
        e = C.Eval(cell, r["eval"]); o, u = "open", C.H_EVAL
        for k, si in enumerate(seq):
            x, _ = e.step(De[si])
            if x:
                o, u = ("pass" if x == "pass" else "fail"), k + 1
                break
        res.append((o, u))
    ps = [u for o, u in res if o == "pass"]
    sl = C.run_slot(r, C.day_paths(mk, N, seed=C.SEED_FUND))
    net = np.array([q[0] for q in sl]); fp = [q[7] for q in sl if q[7]]
    return bot, key, mk, {"pass2wk": round(100 * sum(1 for u in ps if u <= 10) / N, 1),
                          "fail2wk": round(100 * sum(1 for o, u in res if o == "fail" and u <= 10) / N, 1),
                          "pass60": round(100 * len(ps) / N, 1), "fail60": round(100 * sum(1 for o, _ in res if o == "fail") / N, 1),
                          "med_pass": float(np.median(ps)) if ps else None, "per_month": round(float(net.mean()) / C.MONTHS),
                          "first_pay_med": float(np.median(fp)) if fp else None}


def main():
    T = C.trades()
    # match rate of the grade multipliers onto the engine's store
    for bot, s in (("LIT", "Z"), ("ATLAS", "A")):
        M = P["mult"][f"{bot}_M1"]
        tot = [(t["day"], int(t["et"])) for ts in T for t in ts if t["s"] == s]
        print(bot, "store trades", len(tot), "matched", sum(1 for k in tot if k in M), flush=True)
    C.atlas_paths(); C._patch_account_b()
    jobs = [(b, k, m) for b in ("LIT", "ATLAS") for k in ("live", "M1", "M2") for m in ("H1", "H2", "REF")]
    import multiprocessing as mp
    out = {}
    with mp.get_context("fork").Pool(4) as pool:
        for b, k, m, o in pool.imap_unordered(job, jobs):
            out.setdefault(b, {}).setdefault(k, {})[m] = o
            print(b, k, m, o, flush=True)
    for b in out:
        L = out[b]["live"]
        for k in ("M1", "M2"):
            X = out[b][k]
            X["pass_rule"] = bool(X["H1"]["per_month"] > L["H1"]["per_month"] and X["H2"]["per_month"] > L["H2"]["per_month"]
                                  and X["H1"]["fail60"] <= L["H1"]["fail60"] + 3 and X["H2"]["fail60"] <= L["H2"]["fail60"] + 3
                                  and X["H2"]["pass2wk"] >= L["H2"]["pass2wk"])
    json.dump({"n_paths": N, "note": "H2 here = 2026-07-01..10-16 (the engine store's end)", **out},
              open(os.path.join(HERE, "results_accounts.json"), "w"), indent=1)


if __name__ == "__main__":
    main()
