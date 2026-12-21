"""Addendum A (post-hoc): turn of month on NQ + every-day-long context. -> addendum_a.json / .md"""
import json, os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import tests as T  # noqa: E402
H = T.H

def main():
    cs = T.calendar_sets("NQ")
    a1 = T.score("A1NQ", "turn of month long on NQ (POST-HOC)", T.day_long("NQ", cs["tom"]), "NQ", 18)
    alld = T.H.simulate(T.day_long("NQ", [T.pd.Timestamp(d) for d in T.rth_days("NQ")]), "NQ")
    st = H.stats(alld)
    a2 = {"id": "A2NQ", "name": "every NQ day long 09:30-15:55 (context)", "stats": st.reset_index().to_dict("records")}
    json.dump([a1, a2], open(os.path.join(HERE, "addendum_a.json"), "w"), indent=1, default=str)
    md = [f"A1 TOM NQ: periods ok {a1['periods_ok']}, placebo {a1['placebo_dir']['p']} / {a1['placebo_time']['p']}, DSR {a1['dsr'].get('dsr')}, "
          f"corr {a1['corr_vs_bots']}, evals { {k: (v.get('pass'), v.get('med_days')) for k, v in a1['evals'].items()} }",
          "A1 per period:\n" + T.pd.DataFrame(a1["stats"]).set_index("period").to_string(),
          "A2 every-day long:\n" + st.to_string()]
    open(os.path.join(HERE, "addendum_a.md"), "w").write("\n\n".join(md) + "\n")
    print("\n\n".join(md))

if __name__ == "__main__":
    main()
