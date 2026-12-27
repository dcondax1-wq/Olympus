"""Is the calm favourite one lucky hour?  Same rule, other decision hours, other spreads, lows, and a placebo (another day's outcome in the same city).  Description, not selection.  python robust_g.py"""
from lib import *
ST = stations()


def main(final=False):
    ev = events(load(final)); T = {}
    for h in (-9, -7, -5, -3, 0, 4, 8):
        for k in "xn":
            C = collections.defaultdict(list)
            for e, v in ev.items():
                m = v[0]
                if m["kind"] != k: continue
                t = day0(m["stn"], m["day"]) + h * 3600; b = ST[m["stn"]].blend(k, m["day"], t)
                qs = [quote(x, t, 4 * 3600) for x in v]
                if not b or b[1] != b[1] or any(q is None for q in qs): continue
                i = int(np.argmax([q[0] + q[1] for q in qs])); r = bet(v[i], "yes", qs[i], t, "G")
                if r: r["rank"] = i; r["n"] = len(v); C[int(min(b[1], 4))].append(r)
            for x, B in sorted(C.items()): s = stat(B, 2000); T[f"{'high' if k == 'x' else 'low'} {h:+d}h spread {x}{'+' if x == 4 else ''}F"] = [s["n"], s["price"], s["won"], s["cents"], s["ci"]]
    return T, ev


if __name__ == "__main__":
    T, ev = main(len(sys.argv) > 1); json.dump(T, open(f"{HERE}/robust_g{'_final' if len(sys.argv) > 1 else ''}.json", "w"), indent=0)
    for k, v in T.items(): print(k, v)
