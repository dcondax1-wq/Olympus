"""x-team: five accounts on ATLAS's one trade: together (A), in turns (B1, B2), or the weak one benched (C200/300/500). PREREG.md. Paper research only.

    python3 -X utf8 research/quant/x-team/run.py gate     # reproduce s-size-live/live_odds.json, stop when it does not
    python3 -X utf8 research/quant/x-team/run.py          # gate, then results.json; changes nothing live
Sizes come from the bot's own functions (account_b.qty, combo50k.atlas_qty, rapid.RapidAtlas.size); accounts and payouts from s-size/run.py.
"""
import importlib.util, json, os, sys
from functools import lru_cache
from multiprocessing import Pool
from types import SimpleNamespace

sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(HERE)))
SL = os.path.join(ROOT, "research", "foundry", "s-size-live")


def _mod(name, path):
    s = importlib.util.spec_from_file_location(name, path)
    m = importlib.util.module_from_spec(s); s.loader.exec_module(m)
    return m


EV = _mod("sl_evals", os.path.join(SL, "evals.py"))       # liveq for the Builder evals, COMBO, RR; also sets sys.path + cwd
P1 = _mod("sl_part1", os.path.join(SL, "run.py"))         # liveq for ATLAS's funded 25K, START, SPEC
import numpy as np  # noqa: E402
from engine import account_b as AB, combo50k as CB, rapid as RP  # noqa: E402

R = EV.R
SLIP, SEED, GAP = 2.0, 24, 5
NAMES = ["ATLAS funded", "Zlarior B50", "Rapid EOD 25K", "Rapid EOD 25K #2", "Zlarior 25K #2"]          # = B1's turn order
TEAMS = [{0, 2}, {1, 3, 4}]
PRICE = {"ATLAS funded": 63.0, "Zlarior B50": 91.80, "Rapid EOD 25K": 97.20, "Rapid EOD 25K #2": 97.20, "Zlarior 25K #2": 63.0}
VARIANTS = ["A", "B1", "B2", "C200", "C300", "C500"]
SPLITS = {**R.SPLITS, "2026": R.JAN_POOLS["2026"]}


# ---------------------------------------------------------------- the bot's own size functions
def _rapid(funded):
    blk = {"account": "SimR", "plan": "mffu_rapid_eod_25k", "eval_start": "2026-11-20", "stage": "funded" if funded else "eval"}
    if funded:
        blk["funded_start"] = "2026-11-20"
    spec = AB.normalize(RP.atlas_block(blk))
    P = RP.plan_info("mffu_rapid_eod_25k")
    return SimpleNamespace(rules=spec["rules"], P=P, funded=lambda: funded, clock=lambda: 1797950000)


RAP = {f: _rapid(f) for f in (False, True)}


@lru_cache(None)
def rapidq(funded, risk, tgt, room, cum, profit, best):
    s = RAP[funded]
    s.days = lambda today=None: {"2026-12-01": float(best), "2026-12-02": float(cum)}
    s.day_pnl = lambda day: float(cum)
    st = {"room": float(room), "cum": float(cum), "profit": float(profit)}
    return int(RP.RapidAtlas.size(s, {"risk_pts": risk, "tgt_pts": tgt}, st)["qty"])


@lru_cache(None)
def builder_fundedq(acc, risk, tgt, room, cum, streak):
    st = {"room": float(room), "cum": float(cum), "locked": False, "loss_streak": streak}
    return int(CB.atlas_qty(EV.COMBO[acc], {"risk_pts": risk, "tgt_pts": tgt}, st, "2026-11-20", base=EV.BASE, stage="funded")["qty"])


r5 = lambda x: round(x / 5) * 5
f5 = lambda x: int(x // 5) * 5


# ---------------------------------------------------------------- one account over time
class Account:
    def __init__(self, name, legacy_rapid):
        self.name, self.legacy, self.gate = name, legacy_rapid and name.startswith("Rapid"), legacy_rapid
        self.g, self.V = R.Gate(), R.vparams("A30" if self.legacy else "LIVE")
        self.good = self.lost = self.done = False
        self.cash, self.wait, self.streak, self.k = 0.0, 0, 0, 0
        self.e = self.f = None
        self.passed = 0
        if name == "ATLAS funded":
            self.acc, S = "B25", P1.START
            f = self.f = R.Funded(R.ES.ACCTS["B25"], R.vparams("A20"), self.g, "B25")
            f.bal, f.peak, f.k, f.first_k = S["bal"], S["peak"], 30, 1
            f.cyc_pnl, f.cyc_best, f.cyc_days, f.since = S["bal"], S["best"], S["days"], S["bal"]
            self.streak, self.stuck = S["streak"], 100
        else:
            self.acc, st = R.NOW[name]
            self.e = R.Eval(self.acc, self.V, self.g, bal=st["bal"], peak=st["peak"], best=st["best"], days=5)
            self.stuck = 100 if self.acc == "R25" else 200
        self.A = R.ES.ACCTS[self.acc]

    def room0(self):
        c = self.e or self.f
        return c.bal - min(c.peak - self.A["mll"], 100.0)

    def begin(self, k, bench):
        """-> can this account take ATLAS's trades today"""
        self.k, self.nt, self.on = k, 0, False
        if self.lost or self.done:
            return
        if self.e is None and self.f is None:
            self.wait -= 1
            if self.wait > 0:
                return
            self.f, self.streak = R.Funded(self.A, self.V, self.g, self.acc), 0
        c = self.e or self.f
        c.begin(k // 5)
        self.on = not (bench and self.room0() < bench)

    def want(self, tr, risk, rr):
        c = self.e or self.f
        if not self.on or c.stop or (self.nt >= 2 and not self.legacy):
            return 0
        if self.legacy:
            return c.want(tr)
        room, tgt = c.bal + c.dp - c.floor, round(risk * rr, 1) if rr else None
        if self.f is not None:
            if room < 100:
                c.stop = True
                return 0
            if self.name == "ATLAS funded":
                q = P1.liveq(risk, tgt, r5(room), r5(c.dp), min(self.streak, 3))
            elif self.acc == "R25":
                q = rapidq(True, risk, tgt, r5(room), r5(c.dp), 0, 0)
            else:
                q = builder_fundedq(self.acc, risk, tgt, r5(room), r5(c.dp), min(self.streak, 3))
            return max(0, min(q, int((room - 1) / tr[1])))
        if room < self.stuck:
            return 0
        if self.acc == "R25":
            return rapidq(False, risk, tgt, r5(room), f5(c.dp), f5(c.bal), r5(c.best))
        return EV.liveq(self.acc, risk, tgt, r5(room), r5(c.dp), r5(c.bal), 20 + self.k)

    def book(self, tr, q):
        if q > 0:
            self.nt += 1
            self.streak = 0 if tr[2] > 0 else self.streak + 1
            (self.e or self.f).book(tr, q)

    def end(self):
        if self.lost or self.done or (self.e is None and self.f is None):
            return
        if self.e is not None:
            r = self.e.end()
            if r == "pass":
                self.good, self.passed, self.e, self.wait = True, 1, None, GAP
                self.done = self.gate                # live_odds.json stops counting an eval at its pass
            elif r in ("fail", "stuck") or self.room0() < self.stuck:
                self.lost = True
            return
        ev, x = self.f.end()
        self.cash += x
        self.good |= x > 0
        if ev is None and self.room0() < 100:
            ev = "lost"
        self.lost, self.done = ev == "lost", ev == "grad"


# ---------------------------------------------------------------- the fleet
def table(split, clean):
    t, sess, medw = R.load(True)
    days, ss = R.day_table(t, sess, *SPLITS[split], medw)
    info = {int(r.Index): (float(r.risk_pts), EV.RR.get(r.entry_t), int(r.entry_t), int(r.exit_t)) for r in t.itertuples() if r.bot == "atlas"}
    out = []
    for d in days:
        d = [x for x in d if x[0] == "atlas"]
        if clean:                                    # combo50k.atlas_pick: one ATLAS trade at a time, 2 a day
            keep, busy = [], -1
            for x in sorted(d, key=lambda x: info[x[8]][2]):
                if info[x[8]][2] >= busy and len(keep) < CB.MAX_PER_DAY:
                    keep.append(x); busy = info[x[8]][3]
            d = keep
        out.append(d)
    return out, len(ss), info


def job(a):
    split, var, H, n, gate, *raw_list = a                # a 6th item True = the raw trade list with the real Rapid function (check.py)
    days, ns, info = table(split, not (gate or (raw_list and raw_list[0])))
    rng = np.random.default_rng(SEED)
    bench = float(var[1:]) if var[0] == "C" else 0
    rows, per = [], {m: [0, 0, 0, 0.0] for m in NAMES}
    for _ in range(n):
        idx = R.block_indices(H, ns, rng, 5)
        F = [Account(m, gate) for m in NAMES]
        turn = 0
        for k, i in enumerate(idx):
            for x in F:
                x.begin(k, bench)
            for raw in days[i]:
                tr = (raw[0], raw[1], raw[2] - SLIP, *raw[3:7], raw[7] - SLIP, raw[8])
                risk, rr = info[raw[8]][:2]
                T = lambda x: raw if x.legacy else tr
                if var == "B1":
                    for j in range(5):
                        x = F[(turn + j) % 5]
                        q = x.want(tr, risk, rr)
                        if q > 0:
                            x.book(tr, q); turn = (turn + j + 1) % 5
                            break
                elif var == "B2":
                    took = False
                    for j in TEAMS[turn]:
                        q = F[j].want(tr, risk, rr)
                        F[j].book(tr, q); took |= q > 0
                    turn = (turn + took) % 2
                else:
                    for x in F:
                        x.book(T(x), x.want(T(x), risk, rr))
            for x in F:
                x.end()
        lost = [x for x in F if x.lost]
        cash = sum(x.cash for x in F)
        pk = [x for x in F if bench and not x.lost and not x.done and (x.e or x.f) and x.room0() < bench]
        parked = len(pk)
        rows.append((any(x.good for x in F), cash, cash - sum(PRICE[x.name] for x in lost), len(lost), parked, sum(x.passed for x in F),
                     cash - sum(PRICE[x.name] for x in lost + pk)))
        for x in F:
            p = per[x.name]; p[0] += x.good; p[1] += x.lost; p[2] += x.passed; p[3] += x.cash
    z = np.array(rows, float)
    return f"{split}|{var}|{H}", {"good": round(100 * z[:, 0].mean(), 1), "usd": round(z[:, 1].mean(), 1), "net": round(z[:, 2].mean(), 1),
        "net_se": round(z[:, 2].std() / n ** .5, 1), "lost2": round(100 * (z[:, 3] >= 2).mean(), 1), "lost": round(z[:, 3].mean(), 2),
        "parked": round(z[:, 4].mean(), 2), "passes": round(z[:, 5].mean(), 2),
        "out2": round(100 * (z[:, 3] + z[:, 4] >= 2).mean(), 1), "net_out": round(z[:, 6].mean(), 1),    # post-hoc: parked = out of play
        "each": {m: [round(100 * p[0] / n, 1), round(100 * p[1] / n, 1), round(100 * p[2] / n, 1), round(p[3] / n)] for m, p in per.items()}}


def gate(pool):
    want = json.load(open(os.path.join(SL, "live_odds.json"), encoding="utf-8"))["odds"]
    ok, rep = True, {}
    for k, v in pool.imap(job, [(s, "A", 18, 2000, True) for s in ("2026", "2021-25")]):
        s = k.split("|")[0]
        for m in NAMES:
            got, w = v["each"][m][:2], want[m][s]
            good = max(abs(got[0] - w[0]), abs(got[1] - w[1])) <= (1.0 if m.startswith("Rapid") else 0.1) + 1e-9
            ok &= good
            rep[f"{s}|{m}"] = {"live_odds": w, "here": got, "ok": good}
            print("GATE", s, m, "live_odds", w, "here", got, "OK" if good else "DIFF", flush=True)
    return ok, rep


if __name__ == "__main__":
    # EV.R and P1.R are one module (sys.modules['run'] = s-size/run.py)
    assert P1.R is EV.R and R.__file__.endswith(os.path.join("s-size", "run.py")), R.__file__
    with Pool(4) as p:
        ok, rep = gate(p)
        if not ok:
            sys.exit("GATE FAILED: nothing else is run")
        if "gate" in sys.argv:
            sys.exit(0)
        res = {}
        for k, v in p.imap(job, [(s, v, h, 2000, False) for h in (18, 126) for s in [*R.SPLITS, "2026"] if not (h == 126 and s == "2026") for v in VARIANTS]):
            res[k] = v
            print(k, {a: b for a, b in v.items() if a != "each"}, flush=True)
    json.dump({"gate": rep, "results": res}, open(os.path.join(HERE, "results.json"), "w", encoding="utf-8"), indent=1)
