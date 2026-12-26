"""Free official weather history from the Iowa Environmental Mesonet: NWS climate reports (CLI: the official daily high / low) and archived MOS
forecasts (GFS, National Blend, NAM) with their run times. python wx_fetch.py -> $KLAB_OUT/wx.json"""
import csv, datetime as dt, io, json, os, sys, time, urllib.request
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "kalshi_edge_C"))
from mos_fetch import STATIONS
OUT = os.environ.get("KLAB_OUT", "/tmp/klab_out")


def g(u):
    for k in range(5):
        try:
            time.sleep(1.2)
            return urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": "research-client"}), timeout=90).read().decode()
        except Exception as e:
            print("retry", repr(e)[:90], u[-90:], flush=True); time.sleep(4 * (k + 1))
    return ""


cli, mos = {}, {}
for st in sorted(set(STATIONS.values())):
    r = json.loads(g(f"https://mesonet.agron.iastate.edu/json/cli.py?station={st}&year=2026") or '{"results":[]}')["results"]
    cli[st] = {x["valid"]: [x["high"], x["low"]] for x in r if x["valid"] >= "2026-08-15"}
    days = {}
    for model in ("GFS", "NBS", "NAM"):
        txt = g(f"https://mesonet.agron.iastate.edu/cgi-bin/request/mos.py?station={st}&model={model}&sts=2026-10-25T00:00Z&ets=2026-12-26T00:00Z&format=csv")
        for x in csv.DictReader(io.StringIO(txt)):
            v = x.get("n_x") or x.get("txn")
            try: v = float(v)
            except (TypeError, ValueError): continue
            run = dt.datetime.strptime(x["runtime"][:16], "%Y-%m-%d %H:%M"); ft = dt.datetime.strptime(x["ftime"][:16], "%Y-%m-%d %H:%M")
            if ft.hour == 0: kind, day = "x", (ft - dt.timedelta(days=1)).date()
            elif ft.hour == 12: kind, day = "n", ft.date()
            else: continue
            lead = int((dt.datetime.combine(day, dt.time(0)) - run).total_seconds() / 3600)
            days.setdefault(str(day), {}).setdefault(kind, {}).setdefault(model, {})[str(lead)] = v
    mos[st] = days; print(st, len(cli[st]), len(days), flush=True)
    json.dump({"cli": cli, "mos": mos}, open(f"{OUT}/wx.json", "w"))
print("done")
