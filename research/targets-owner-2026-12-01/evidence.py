"""Live-era MFE evidence (DESIGN.md, descriptive). Reads lit_results.json + atlas_results.json -> evidence.json + prints.
    python -X utf8 research/targets-owner-2026-12-01/evidence.py
"""
import collections
import datetime as dt
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
LV = (2.0, 2.5, 3.0, 4.0)
SPANS = {"Sep-Nov 2026 (live era)": ("2026-09-01", "2026-12-31"), "2026 all": ("2026-01-01", "2026-12-31"),
         "2021-25": ("2021-01-01", "2025-12-31")}


def et(ts):
    return (dt.datetime.utcfromtimestamp(ts) - dt.timedelta(hours=5)).strftime("%m-%d %H:%M")


def rows():
    L = json.load(open(os.path.join(HERE, "lit_results.json")))
    A = json.load(open(os.path.join(HERE, "atlas_results.json")))
    out = []
    for t in L["trades"]["live"]:
        tr = t["tgt"] / t["risk"]
        reach = max(t["mfe"], tr if t["exit"] == "TARGET" else 0.0)
        out.append({"bot": "LIT", "day": t["day"], "t": t["entry_t"], "dir": t["dir"], "entry": t["entry_px"], "stop": t["stop_px"],
                    "tgt_r": round(tr, 2), "exit": t["exit"], "R": t["R"], "mfe": round(reach, 2), "usd": t["usd"],
                    "usd_r": t["qty"] * t["risk"] * 2.0})
    for m, nm in (("EMA", "ATLAS EMA"), ("MD", "ATLAS MACD"), ("SR", "ATLAS S/R")):
        for t in A["trades"][f"{m} live"]:
            if t["usd500"] is None:
                continue
            tr = abs(t["target"] - t["entry"]) / t["risk"]
            reach = max(t["mfe_r"], tr if str(t["exit_kind"]).upper() == "TARGET" else 0.0)
            q = round(t["usd500"] / 1.0)
            out.append({"bot": nm, "day": t["day"], "t": t["entry_t"], "dir": t["dir"], "entry": t["entry"], "stop": t["stop"],
                        "tgt_r": round(tr, 2), "exit": str(t["exit_kind"]).upper(), "R": t["R"], "mfe": round(reach, 2),
                        "usd": t["usd500"], "usd_r": 500.0})
    return out


def table(R):
    res = {}
    for sp, (a, b) in SPANS.items():
        res[sp] = {}
        for bot in ("LIT", "ATLAS EMA", "ATLAS MACD", "ATLAS S/R", "ATLAS all"):
            T = [r for r in R if a <= r["day"] <= b and (r["bot"] == bot or (bot == "ATLAS all" and r["bot"].startswith("ATLAS")))]
            o = {"trades": len(T), "net_usd": round(sum(r["usd"] for r in T))}
            for L in LV:
                hit = [r for r in T if r["mfe"] >= L]
                gb = [r for r in hit if r["R"] <= 0.5]
                run = [r for r in hit if r["R"] > L]
                mid = [r for r in hit if 0.5 < r["R"] <= L]
                o[f"{L:g}R"] = {"reached": len(hit), "gave_back_to_<=0.5R": len(gb),
                                "gave_back_R": round(sum(L - r["R"] for r in gb), 1),
                                "gave_back_usd": round(sum((L - r["R"]) * r["usd_r"] for r in gb)),
                                "ran_past": len(run), "ran_past_extra_R": round(sum(r["R"] - L for r in run), 1),
                                "ran_past_extra_usd": round(sum((r["R"] - L) * r["usd_r"] for r in run)),
                                "between": len(mid), "between_R": round(sum(L - r["R"] for r in mid), 1),
                                "cap_at_L_net_R": round(sum(L - r["R"] for r in hit), 1),
                                "cap_at_L_net_usd": round(sum((L - r["R"]) * r["usd_r"] for r in hit))}
            res[sp][bot] = o
    return res


def main():
    R = rows()
    res = {"by_span": table(R), "live_era_trades": [r for r in R if r["day"] >= "2026-09-01"]}
    json.dump(res, open(os.path.join(HERE, "evidence.json"), "w"), indent=1)
    for r in sorted(res["live_era_trades"], key=lambda r: r["t"]):
        print(f"{r['bot']:11s} {r['day']} {et(r['t'])} {'L' if r['dir'] > 0 else 'S'} tgt {r['tgt_r']:4.1f}R MFE {r['mfe']:5.2f}R "
              f"-> {r['exit']:7s} {r['R']:6.2f}R ${r['usd']:8,.0f}")
    for sp, o in res["by_span"].items():
        print("==", sp)
        for bot, x in o.items():
            print(f"  {bot:11s} n {x['trades']:3d} net ${x['net_usd']:,} | " + " | ".join(
                f"{L}: hit {x[L]['reached']} gb {x[L]['gave_back_to_<=0.5R']} (-{x[L]['gave_back_R']}R ${x[L]['gave_back_usd']:,}) "
                f"run {x[L]['ran_past']} (+{x[L]['ran_past_extra_R']}R ${x[L]['ran_past_extra_usd']:,}) cap net {x[L]['cap_at_L_net_R']}R "
                f"${x[L]['cap_at_L_net_usd']:,}" for L in ("2R", "3R")))


if __name__ == "__main__":
    main()
