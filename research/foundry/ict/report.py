"""runs_all.json (+ runs_1m.json if newer) -> results.json (wave schema) + a printed table. Verdict = PREREG rules."""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import ict as I  # noqa: E402

PER = ["2021-10..2025-12", "2026H1", "2026Jul1-Oct16", "FRESH Oct17-Dec17"]


def load():
    runs = json.load(open(os.path.join(HERE, "runs_all.json")))
    p1 = os.path.join(HERE, "runs_1m.json")
    if os.path.exists(p1) and os.path.getmtime(p1) > os.path.getmtime(os.path.join(HERE, "runs_all.json")):
        one = json.load(open(p1))
        runs = [r for r in runs if r["key"] != "NQ1M"] + one
    return runs


def per(r, name):
    for p in r.get("periods", []):
        if p["name"] == name:
            return p
    return None


def main():
    runs = load()
    idx = {(r["id"], r["key"], r["val"]): r for r in runs}
    out = []
    for sid, (name, fn, pname, pmain, neigh, src) in I.STRATS.items():
        for key, label in (("NQ", "5m"), ("NQ1M", "1m")):
            m = idx.get((sid, key, pmain))
            if m is None or m.get("skipped"):
                out.append({"id": f"{sid}-{label}", "name": name, "source": src, "family": "ict", "data": label,
                            "params": {pname: pmain}, "verdict": "NOT RUN", "why": (m or {}).get("skipped", "no run"),
                            "variants": 3})
                continue
            have = [p for p in PER if per(m, p) and per(m, p)["trades"] > 0]
            nb = []
            for v in neigh:
                r = idx.get((sid, key, v), {})
                p21 = per(r, PER[0])
                nb.append({"params": {pname: v}, pname: v, "net_2021_25": p21["net"] if p21 and p21["trades"] else None,
                           "periods": [p for p in r.get("periods", []) if p["name"] in PER]})
            es = idx.get((sid, "ES", pmain)) if key == "NQ" else None
            es_p = per(es, PER[0]) if es else None
            rec = {"id": f"{sid}-{label}", "name": name, "source": src, "family": "ict",
                   "data": "NQ1! 5m 2021-10..2026-12-17" if key == "NQ" else "NQ1! 1m (2026 only until data/ltf/NQNT_1m.csv)",
                   "params": {pname: pmain}, "neighbours": nb, "variants": 3,
                   "periods": [p for p in m["periods"] if p["name"] in PER],
                   "es": ({"net_2021_25": es_p["net"], "pf": es_p["pf"], "trades": es_p["trades"], "periods": es["periods"]} if es_p else None),
                   "role": "standalone", "dsr_detail": m.get("dsr_detail"), "placebo_p_side": m.get("placebo_p_side"), "placebo_p_time": m.get("placebo_p_time"), "dsr": m.get("dsr"),
                   "month_share_max": m.get("month_share_max"), "eval": m.get("eval"), "corr_live": m.get("corr_live"),
                   "signals": m.get("signals"), "fills": m.get("fills")}
            why = []
            for p in PER:
                q = per(m, p)
                if q is None or q["trades"] == 0:
                    if key == "NQ" or p != PER[0]:
                        why.append(f"{p}: no trades")
                    continue
                if not (q["net"] > 0 and (q["pf"] or 0) >= 1.15):
                    why.append(f"{p}: net {q['net']:+.0f}, PF {q['pf']}")
            pending = key == "NQ1M" and PER[0] not in have
            if (m.get("placebo_p_side") or 1) >= 0.05:
                why.append(f"placebo side p {m.get('placebo_p_side')}")
            if (m.get("placebo_p_time") or 1) >= 0.05:
                why.append(f"placebo time p {m.get('placebo_p_time')}")
            if (m.get("dsr") or 0) < 0.95:
                why.append(f"DSR {m.get('dsr')}")
            if key == "NQ" and not (es_p and es_p["net"] > 0):
                why.append(f"ES 2025 net {es_p['net'] if es_p else None}")
            if not pending:
                for x in nb:
                    if x["net_2021_25"] is None or x["net_2021_25"] <= 0:
                        why.append(f"neighbour {pname}={x[pname]} 2021-25 net {x['net_2021_25']}")
            ms = m.get("month_share_max")
            if ms is None or ms > 0.4:
                why.append(f"month share {ms}")
            wk = [per(m, p)["per_week"] for p in have]
            if wk and not (2 <= min(wk) and max(wk) <= 4):
                why.append(f"trades/week {min(wk)}-{max(wk)}")
            period_fail = any(w.split(":")[0] in PER for w in why)
            if not why:
                rec["verdict"] = "PENDING-1M" if pending else "SURVIVOR"
            elif pending and not period_fail:
                rec["verdict"] = "PENDING-1M"
            else:
                rec["verdict"] = "FAIL"
            rec["why"] = "; ".join(why) if why else ("passes so far; needs 1m 2021-25" if pending else "all gates passed")
            out.append(rec)
    json.dump(out, open(os.path.join(HERE, "results.json"), "w"), indent=1)
    for r in out:
        ps = " | ".join(f"{p['name'][:7]} {p['trades']}t {p['per_week']}/wk PF {p['pf']} {p['usd_month']:+.0f}/mo"
                        for p in r.get("periods", []) if p["name"] in PER)
        print(f"{r['id']:8} {r['verdict']:10} {ps}\n         p {r.get('placebo_p_side')}/{r.get('placebo_p_time')} dsr {r.get('dsr')} es {(r.get('es') or {}).get('net_2021_25')} "
              f"nb {[x['net_2021_25'] for x in r.get('neighbours', [])]} eval {r.get('eval')} ms {r.get('month_share_max')}\n         why: {r['why']}")


if __name__ == "__main__":
    main()
