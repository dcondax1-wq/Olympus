"""Night 1215 sessions: score the 7 pre-registered variants of DESIGN.md -> results.json. PAPER RESEARCH ONLY.
    FC_CACHE=<dir with L0 A0 V1..V7 .pkl> python -X utf8 research/night-1215/sessions/sessions.py
"""
import collections, json, math, os, pickle, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(os.path.dirname(os.path.dirname(HERE)))
sys.path.insert(0, os.path.join(ROOT, "research", "wave1211", "freq-c"))
import freqc as FQ  # noqa  (daily / evals / stream loaders, same rules as WAVE 1211)

FC = os.environ.get("FC_CACHE", "/tmp/fc")
SPANS = {"2021-25": ("2021-11-01", "2025-12-31"), "2026 H1": ("2026-01-01", "2026-06-30"), "2026 H2": ("2026-07-01", "2026-12-31")}
LIT_V, ATL_V = ("V1", "V2", "V3", "V4"), ("V5", "V6", "V7")
NAMES = {"V1": "LIT London slot 02:00-05:00", "V2": "LIT NY-afternoon slot 13:30-15:30", "V3": "LIT Asia slot 19:00-23:00",
         "V4": "LIT overnight-high/low sweep at the NY open", "V5": "ATLAS S/R in London 02:00-05:00",
         "V6": "ATLAS NY afternoon 13:30-15:45", "V7": "ATLAS Asia 19:00-23:00 (S/R only; EMA and MACD cannot be tested in the engine)"}


def lit(name):
    T, s = FQ.lit_stream(name)
    for t in T:
        t["m"] = "LIT"            # one key for every LIT run, so added / dropped match by entry time
    return T, s


def atlas_raw(name):
    """ATLAS trades with the measured cost as the main $ (DESIGN), no one-position merge yet."""
    A = pickle.load(open(os.path.join(FC, f"{name}.pkl"), "rb"))
    out = []
    for k, L in A.items():
        for t in L:
            u = float(t["usd"]); q = float(t.get("qty") or 0); um = u - FQ.ATLAS_MEAS * q
            worst = -abs(float(t.get("risk_usd") or 0)) if t.get("exit_kind") == "STOP" else min(0.0, u)
            out.append(dict(src="ATLAS", m=k, day=t["day"], et=int(t["entry_t"]), xt=int(t["exit_t"]), usd=um, usd_m=um,
                            worst=min(worst, um), R=float(t.get("r") or 0)))
    return out


def merge(base, slot):
    """One position at a time in time order; the live trade wins a tie; an identical entry counts once."""
    seen = {(t["m"], t["et"]) for t in base}
    allt = [(t["et"], 0, t) for t in base] + [(t["et"], 1, dict(t, slot=True)) for t in slot if (t["m"], t["et"]) not in seen]
    out, busy = [], 0
    for et, pr, t in sorted(allt, key=lambda x: (x[0], x[1])):
        if et >= busy:
            out.append(t); busy = t["xt"]
    return out


def score(T, sess, ev):
    dl, _ = FQ.daily(T)
    out = {}
    for nm, (a, z) in SPANS.items():
        ds = [d for d in sess if a <= d <= z]
        p = np.array([dl[d][0] if d in dl else 0.0 for d in ds]); lo = np.array([min(dl[d][1], 0) if d in dl else 0.0 for d in ds])
        tr = [t for t in T if a <= t["day"] <= z]
        g = sum(t["usd"] for t in tr if t["usd"] > 0); l = -sum(t["usd"] for t in tr if t["usd"] < 0)
        eq = np.cumsum(p); dd = float((eq - np.maximum.accumulate(np.r_[0, eq])[1:]).min()) if len(p) else 0.0
        out[nm] = {"trades": len(tr), "tpw": round(len(tr) / (len(ds) / 5), 2), "pf": round(g / l, 2) if l else None,
                   "net": round(float(p.sum())), "per_month": round(float(p.sum()) / (len(ds) / 21)), "max_dd": round(dd),
                   "eval": FQ.evals(p, lo, FQ.EVALS[ev]) if ev else None}
    return out


def daily_sum(*streams):
    d = collections.defaultdict(float)
    for T in streams:
        for t in T:
            d[t["day"]] += t["usd"]
    return d


def book(dsum, sess):
    out = {}
    for nm, (a, z) in SPANS.items():
        ds = [d for d in sess if a <= d <= z]
        p = np.array([dsum.get(d, 0.0) for d in ds]); eq = np.cumsum(p)
        dd = float((eq - np.maximum.accumulate(np.r_[0, eq])[1:]).min())
        out[nm] = {"net": round(float(p.sum())), "per_month": round(float(p.sum()) / (len(ds) / 21)), "max_dd": round(dd)}
    return out


def added(var, base):
    bk = {(t["m"], t["et"]) for t in base}; vk = {(t["m"], t["et"]) for t in var}
    add = [t for t in var if (t["m"], t["et"]) not in bk]
    drop = [t for t in base if (t["m"], t["et"]) not in vk]
    out = {"added_n": len(add), "dropped_n": len(drop), "dropped_net": round(sum(t["usd"] for t in drop)), "by_span": {}}
    for nm, (a, z) in SPANS.items():
        x = [t["usd"] for t in add if a <= t["day"] <= z]
        g = sum(v for v in x if v > 0); l = -sum(v for v in x if v < 0)
        out["by_span"][nm] = {"n": len(x), "net": round(sum(x)), "pf": round(g / l, 2) if l else None,
                              "win": round(100 * sum(v > 0 for v in x) / len(x), 1) if x else None}
    x = np.array([t["usd"] for t in add])
    if len(x) >= 3 and x.std(ddof=1) > 0:
        tstat = x.mean() / (x.std(ddof=1) / math.sqrt(len(x)))
        out["mean"] = round(float(x.mean()), 1); out["t"] = round(float(tstat), 2)
        out["p"] = round(0.5 * math.erfc(tstat / math.sqrt(2)), 4)      # one-sided, normal approx
    else:
        out["mean"], out["t"], out["p"] = (round(float(x.mean()), 1) if len(x) else None), None, None
    out["entry_hours"] = dict(sorted(collections.Counter(
        __import__("datetime").datetime.fromtimestamp(t["et"], FQ.ET).strftime("%H") for t in add).items()))
    return out


def main():
    L0, sess = lit("L0"); A0 = FQ.one_pos(atlas_raw("A0"))
    res = {"design": "research/night-1215/sessions/DESIGN.md (commit 81a354a5)", "data_end": sess[-1], "variants": {}}
    res["live"] = {"LIT": score(L0, sess, "Builder 50K"), "ATLAS": score(A0, sess, "Builder 25K"), "book": book(daily_sum(L0, A0), sess)}
    for v in LIT_V + ATL_V:
        if v in LIT_V:
            Tv, _ = lit(v)
            if v == "V4":
                Tv = merge(L0, Tv)
            stream = {"variant": score(Tv, sess, "Builder 50K")}
            ad = added(Tv, L0); bk = book(daily_sum(Tv, A0), sess)
        else:
            raw = atlas_raw(v)
            if v == "V7":     # logged deviation (RESULT.md): MACD's evening trades exit FLAT on the entry bar (engine flat rule
                raw = [t for t in raw if t["m"] != "macd_sweep"]   # 15:55 has no evening session) = engine cannot test
            Tv = merge(A0, raw)
            stream = {"variant": score(Tv, sess, "Builder 25K")}
            ad = added(Tv, A0); bk = book(daily_sum(L0, Tv), sess)
        res["variants"][v] = {"name": NAMES[v], **stream, "added": ad, "book": bk}
    # Holm over 7 (one-sided p of the added trades' mean $, all spans)
    ps = sorted(((r["added"]["p"] if r["added"]["p"] is not None else 1.0), v) for v, r in res["variants"].items())
    m = len(ps); run = 0.0
    for i, (p, v) in enumerate(ps):
        run = max(run, min(1.0, p * (m - i))); res["variants"][v]["added"]["holm"] = round(run, 4)
    for v, r in res["variants"].items():
        lv = v in LIT_V; base = res["live"]["LIT" if lv else "ATLAS"]; why = []
        for s in SPANS:
            vn, bn = r["variant"][s]["net"], base[s]["net"]
            if s == "2021-25" and lv:
                if vn < bn: why.append(f"2021-25 net lower (${vn:,} vs ${bn:,})")
            elif vn <= bn:
                why.append(f"{s} net not higher (${vn:,} vs ${bn:,})")
            a = r["added"]["by_span"][s]
            if a["n"] and (a["pf"] is None and a["net"] < 0 or a["pf"] is not None and a["pf"] <= 1.0):
                why.append(f"added trades PF {a['pf']} in {s} (n {a['n']}, ${a['net']:,})")
            bb, vb = res["live"]["book"][s], r["book"][s]
            if vb["per_month"] <= bb["per_month"]:
                why.append(f"book $/month not higher in {s} ({vb['per_month']:,} vs {bb['per_month']:,})")
            if vb["max_dd"] < 1.2 * bb["max_dd"]:
                why.append(f"book max DD > 20% worse in {s} ({vb['max_dd']:,} vs {bb['max_dd']:,})")
            ve, be = r["variant"][s]["eval"], base[s]["eval"]
            if ve and be and ve["fail30"] > be["fail30"] + 5:
                why.append(f"eval fail +{ve['fail30'] - be['fail30']:.1f} pts in {s}")
            if lv and r["variant"][s]["tpw"] > 4.0:
                why.append(f"{r['variant'][s]['tpw']} trades/week in {s} (> 4)")
        if r["added"]["holm"] >= 0.05:
            why.append(f"added trades not proven (n {r['added']['added_n']}, mean ${r['added']['mean']}, Holm p {r['added']['holm']})")
        r["verdict"] = "PASS" if not why else "FAIL"; r["why"] = why
    json.dump(res, open(os.path.join(HERE, "results.json"), "w"), indent=1, default=float)
    for k in ("LIT", "ATLAS"):
        print("live", k, {s: (x["tpw"], x["pf"], x["net"], x["per_month"], x["max_dd"], x["eval"]["pass30"], x["eval"]["fail30"])
                          for s, x in res["live"][k].items()})
    print("live book", res["live"]["book"])
    for v, r in res["variants"].items():
        print("\n", v, r["name"], r["verdict"])
        print("  variant", {s: (x["tpw"], x["pf"], x["net"], x["per_month"], x["max_dd"], x["eval"]["pass30"], x["eval"]["fail30"],
                                x["eval"]["med_days_pass"]) for s, x in r["variant"].items()})
        print("  added", r["added"])
        print("  book", r["book"])
        print("  why", r["why"])


if __name__ == "__main__":
    main()
