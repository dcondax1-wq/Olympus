"""s-combo universe U + screen S (PREREG a3f5f577). Reads only each row's 2021-10..2025-12 period."""
import glob, json, os
HERE = os.path.dirname(os.path.abspath(__file__)); FOUNDRY = os.path.dirname(HERE)
LANES = ["auction", "calendar", "ict", "orb", "revert", "trend", "xmarket", "s-atlasx", "s-calendar2", "s-dailyrev", "s-events",
         "s-leadlag", "s-momentum", "s-overnight", "s-raschke", "s-trend", "s-volbreak", "s-volume", "s-vwap"]
BAD_VERDICT = ("REFERENCE", "DIAGNOSTIC", "ES", "REPORT", "CHECK")


def rows():
    for lane in LANES:
        f = os.path.join(FOUNDRY, lane, "results.json")
        if not os.path.exists(f):
            continue
        d = json.load(open(f))
        L = d if isinstance(d, list) else d.get("results", d.get("rows", []))
        for r in L if isinstance(L, list) else []:
            if isinstance(r, dict):
                yield lane, r


def universe():
    U, out = [], []
    for lane, r in rows():
        ps = r.get("periods") or []
        p0 = next((p for p in ps if p.get("name") == "2021-10..2025-12"), None)
        v = str(r.get("verdict", "")).upper()
        data = str(r.get("data", ""))
        why = None
        if p0 is None:
            why = "no 2021-25 row"
        elif any(b in v for b in BAD_VERDICT) and v not in ("FAIL", "WATCH", "SURVIVOR", "STRONG"):
            why = f"verdict {v}"
        elif "order" in str(r.get("family", "")).lower() or lane == "orderflow":
            why = "order flow"
        elif str(r.get("id", "")).endswith("-1m") or "1m" == str(r.get("data", ""))[:2]:
            why = "1m only"
        elif data.startswith("ES") or str(r.get("id", "")).endswith("_ES"):
            why = "ES row"
        if why:
            out.append((lane, r.get("id"), why)); continue
        U.append({"lane": lane, "id": r["id"], "name": r.get("name", ""), "net": p0.get("net") or 0, "pf": p0.get("pf") or 0,
                  "trades": p0.get("trades") or 0})
    return U, out


def screen(U):
    return [u for u in U if u["net"] > 0 and u["pf"] >= 1.05 and u["trades"] >= 40]


if __name__ == "__main__":
    U, out = universe()
    S = screen(U)
    print(len(U), "in U;", len(S), "pass S")
    for u in S:
        print(u["lane"], u["id"], u["name"][:50], round(u["net"]), u["pf"], u["trades"])
    print("excluded:", out)
