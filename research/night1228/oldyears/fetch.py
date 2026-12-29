"""Buy NQ (and ES) 1-minute bars June 2010 - Dec 2021 from Databento, one contract at a time. Two steps on purpose:

    python -X utf8 fetch.py cost        # FREE. Prints the price of every plan and stops. Spends nothing.
    python -X utf8 fetch.py buy         # prices again, stops above the cap ($60 in all), then buys once and downloads. Safe to run again: nothing is bought twice.

No key is read, printed or written here. The environment's stored credential for hist.databento.com (HTTP basic, key as the user name, password empty) is added by the network proxy.
Files land in OLDYEARS_DATA (default ~/oldyears_data), outside git: the licence does not allow publishing the bars.

Why contract by contract and not the ready-made continuous symbol: our own bars change contract on Monday 18:00 New York of expiry week; Databento's volume roll changes on other days,
in the middle of our session, and hides the gap. With both contracts bought for the roll day the gap is measured on the same minutes. It costs about 2% more.
Why batch jobs and not a stream: a batch job is billed once and can be downloaded again free for 30 days; a stream is billed for every byte sent, each time."""
import datetime as dt, hashlib, json, os, sys, time, urllib.error, urllib.parse, urllib.request
from zoneinfo import ZoneInfo

NY = ZoneInfo("America/New_York"); GATE = os.environ.get("OLDYEARS_GATE", "https://hist.databento.com"); OUT = os.environ.get("OLDYEARS_DATA", os.path.expanduser("~/oldyears_data")); RAW = os.path.join(OUT, "raw"); LEDGER = os.path.join(RAW, "ledger.json")
DATASET, SCHEMA, CAP = "GLBX.MDP3", "ohlcv-1m", 60.0
FIRST, END = dt.datetime(2010, 6, 6, 18, tzinfo=NY), dt.datetime(2021, 12, 31, 17, tzinfo=NY)          # Databento starts 2010-06-06; Oct-Dec 2021 is the overlap with our own bars
PAUSE = float(os.environ.get("OLDYEARS_PAUSE", "3.1"))                                                  # seconds between orders


def windows(sym, year=2010):
    """[(contract, start, end, switch)] in time order. A contract is front until Monday 18:00 NY of its expiry week (third Friday); the next one is bought from one day earlier so both sides of the gap are there."""
    out, a = [], FIRST
    for y in range(2010, 2023):
        for mon, code in ((3, "H"), (6, "M"), (9, "U"), (12, "Z")):
            d = dt.date(y, mon, 1); fri = d + dt.timedelta(days=(4 - d.weekday()) % 7 + 14); sw = dt.datetime.combine(fri - dt.timedelta(days=4), dt.time(18), NY)
            if sw <= FIRST: continue
            if a >= END: return out
            if sw.year < year: a = (sw - dt.timedelta(days=1)).replace(hour=18); continue
            out.append((f"{sym}{code}{y % 10}", a, min(sw, END), sw)); a = (sw - dt.timedelta(days=1)).replace(hour=18) if sw < END else END
    return out


iso = lambda t: t.astimezone(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%S")


class Stop(SystemExit): pass


def call(path, form=None, tries=4):
    """one request -> parsed JSON. Free GET / price calls are tried again; an order never is (see order())."""
    url = f"{GATE}/v0/{path}"; data = urllib.parse.urlencode(form).encode() if form is not None else None
    for k in range(tries):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, data=data, headers={"accept": "application/json", "user-agent": "python-urllib"}), timeout=120) as r: return json.loads(r.read().decode())
        except urllib.error.HTTPError as e:
            body = e.read().decode(errors="replace")[:300]
            if e.code in (401, 403): raise Stop(f"STOP: Databento said {e.code}. The environment has no working credential for {urllib.parse.urlparse(GATE).hostname} yet (HTTP basic: key as user name, empty password).\n{body}")
            if e.code == 429 or (e.code >= 500 and k < tries - 1): time.sleep(float(e.headers.get("Retry-After") or 2 ** k)); continue
            raise Stop(f"STOP: Databento said {e.code} to {path}: {body}")
        except (urllib.error.URLError, ConnectionError, TimeoutError) as e:
            if k == tries - 1: raise Stop(f"STOP: no answer from Databento to {path}: {e}")
            time.sleep(2 ** k)
    raise Stop(f"STOP: Databento kept refusing {path}")


spec = lambda w: dict(dataset=DATASET, symbols=w[0], schema=SCHEMA, stype_in="raw_symbol", stype_out="instrument_id", start=iso(w[1]), end=iso(w[2]))
key = lambda w: f"{w[0]}_{w[1].astimezone(dt.timezone.utc):%Y%m%d}"


def price(ws):
    out = {}
    for w in ws: out[key(w)] = float(call("metadata.get_cost", spec(w)))
    return out


def load(): return json.load(open(LEDGER)) if os.path.exists(LEDGER) else {}
def save(L):
    os.makedirs(RAW, exist_ok=True); tmp = LEDGER + ".tmp"
    with open(tmp, "w") as f: json.dump(L, f, indent=1); f.flush(); os.fsync(f.fileno())
    os.replace(tmp, LEDGER)


def when(x):
    """a time as Databento may write it (ISO text, nanoseconds, plain date) -> epoch seconds"""
    x = str(x).strip()
    if x.isdigit(): return int(x) // 10 ** max(0, len(x) - 10)
    return int(dt.datetime.fromisoformat(x.replace("Z", "+00:00").split(".")[0].split("+")[0]).replace(tzinfo=dt.timezone.utc).timestamp())


def which(job, ws):
    """the window an existing order belongs to, None for an order that is not ours. Anything in between stops the program: better no order than a second one."""
    s = job.get("symbols"); s = s if isinstance(s, str) else ",".join(map(str, s or []))
    if job.get("schema") not in (SCHEMA, None) or (s and s[:2] not in ("NQ", "ES")): return None
    try: a, b = when(job["start"]), when(job["end"])
    except (KeyError, ValueError, TypeError): a = b = None
    hit = [w for w in {key(w): w for w in ws}.values() if s == w[0] and a == int(w[1].timestamp()) and b == int(w[2].timestamp())]
    if len(hit) != 1: raise Stop(f"STOP: Databento already has an order this program cannot place: {json.dumps({k: job.get(k) for k in ('id', 'symbols', 'schema', 'start', 'end', 'state')})}. Nothing was ordered now. Look at it before buying.")
    return hit[0]


def known_jobs(since):
    jobs = call("batch.list_jobs?" + urllib.parse.urlencode(dict(states="queued,processing,done", since=iso(since)))); return [j if j.get("symbols") and j.get("start") else dict(call("batch.get_job_details?" + urllib.parse.urlencode(dict(job_id=j["id"]))), id=j["id"]) for j in jobs]


def adopt(L, ws, every):
    """orders Databento already has (a lost answer, a new machine) are taken over, never placed again"""
    since = dt.datetime.now(dt.timezone.utc) - dt.timedelta(days=29); n = 0
    for r in range(4):                                                                                  # an order whose answer was lost: give Databento a minute to show it before we call it "never arrived"
        have = {key(w): j for j in known_jobs(since) if (w := which(j, every))}
        if r == 3 or not [w for w in ws if L.get(key(w), {}).get("state") == "ordering" and key(w) not in have]: break
        time.sleep(20 * min(1, PAUSE))
    for w in ws:
        k = key(w)
        if L.get(k, {}).get("job"): continue
        if k in have: L[k] = dict(L.get(k, {}), job=have[k]["id"], state="ordered", billed=have[k].get("cost_usd")); n += 1
        else: L.pop(k, None)                                                                            # "ordering" but unknown to Databento: the order never arrived
    save(L); return n


def order(L, w, est):
    """one paid order. The intent is on disk before the call; if the answer is lost we stop, and the next run asks Databento what it has before it orders anything."""
    k = key(w); L[k] = dict(state="ordering", est=est, at=dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds")); save(L)
    form = dict(spec(w), encoding="csv", compression="zstd", pretty_px="false", pretty_ts="false", map_symbols="true", split_symbols="false", split_duration="none", delivery="download")
    for _ in range(6):
        try:
            with urllib.request.urlopen(urllib.request.Request(f"{GATE}/v0/batch.submit_job", data=urllib.parse.urlencode(form).encode(), headers={"accept": "application/json", "user-agent": "python-urllib"}), timeout=120) as r: j = json.loads(r.read().decode())
            L[k].update(state="ordered", job=j["id"], billed=j.get("cost_usd")); save(L); return
        except urllib.error.HTTPError as e:
            if e.code == 429: time.sleep(float(e.headers.get("Retry-After") or 20)); continue           # turned away at the door: nothing was ordered
            raise Stop(f"STOP: order {k} was refused ({e.code}): {e.read().decode(errors='replace')[:300]}\nRun the same command again: it first asks Databento which orders exist.")
        except Exception as e: raise Stop(f"STOP: no answer to order {k} ({e}). It may or may not exist. Run the same command again: it first asks Databento which orders exist, so nothing is bought twice.")
    raise Stop(f"STOP: Databento keeps saying 'too many requests' at {k}. Run the same command again later.")


def download(L, ws, wait=3600):
    t0 = time.time(); todo = [w for w in ws if not L[key(w)].get("file")]
    while todo:
        for w in list(todo):
            k = key(w); j = L[k]["job"]; files = None
            st = call("batch.get_job_details?" + urllib.parse.urlencode(dict(job_id=j))).get("state")
            if st == "expired": raise Stop(f"STOP: job {j} ({k}) has expired at Databento (30 days). Buying it again is a new decision.")
            if st != "done": continue
            files = call("batch.list_files?" + urllib.parse.urlencode(dict(job_id=j))); f = [x for x in files if ".csv" in x["filename"]]
            if len(f) != 1: raise Stop(f"STOP: job {j} ({k}) has {len(f)} data files, expected 1")
            f = f[0]; p = os.path.join(RAW, k + (".csv.zst" if f["filename"].endswith(".zst") else ".csv")); url = f["urls"]["https"]
            for t in range(6):                                                                          # free: the order is paid once
                try:
                    with urllib.request.urlopen(urllib.request.Request(url, headers={"user-agent": "python-urllib"}), timeout=300) as r, open(p + ".part", "wb") as o:
                        while c := r.read(1 << 20): o.write(c)
                    h = hashlib.sha256(open(p + ".part", "rb").read()).hexdigest()
                    if os.path.getsize(p + ".part") == f["size"] and f["hash"] in (h, "sha256:" + h): os.replace(p + ".part", p); L[k].update(file=os.path.basename(p), sha256=h, state="here"); save(L); todo.remove(w); break
                except (urllib.error.URLError, ConnectionError, TimeoutError): pass
                time.sleep(min(30, 2 ** t) * min(1, PAUSE))
            else: raise Stop(f"STOP: {k} does not download cleanly. Run the same command again (free).")
        if todo:
            if time.time() - t0 > wait: raise Stop(f"STOP: {len(todo)} jobs are still being prepared at Databento. Run the same command again later (free).")
            time.sleep(10 * min(1, PAUSE))


def main(cmd, plan="auto", cap=CAP, year=2010):
    if cap > CAP: raise Stop(f"STOP: the cap is ${CAP:.0f}")
    NQ, ES = windows("NQ", year), windows("ES", year); P = price(NQ + ES); nq, es = (sum(P[key(w)] for w in x) for x in (NQ, ES)); yr = {}
    for w in NQ: yr[w[1].year] = yr.get(w[1].year, 0) + P[key(w)]
    print(f"PRICE  NQ {len(NQ)} contracts ${nq:.2f}   ES {len(ES)} contracts ${es:.2f}   both ${nq + es:.2f}   cap ${cap:.0f}\n       NQ by year: " + ", ".join(f"{y} ${v:.2f}" for y, v in yr.items()))
    if plan == "auto": plan = "both" if nq + es <= cap else "nq"
    ws = NQ + ES if plan == "both" else NQ; need = sum(P[key(w)] for w in ws); print(f"PLAN   {'NQ + ES' if plan == 'both' else 'NQ only (ES is only a side check, no verdict needs it)'}: ${need:.2f}")
    if need > cap: raise Stop(f"STOP: ${need:.2f} is above the ${cap:.0f} cap. Nothing was bought. The lead decides (PREREG.md, 'If it costs too much').")
    if cmd == "cost": print("Free price check only. Nothing was bought. To buy: python -X utf8 fetch.py buy"); return
    L = load(); had = adopt(L, ws, windows("NQ") + windows("ES") + NQ + ES); print(f"ORDERS {sum(bool(L.get(key(w), {}).get('job')) for w in ws)} already exist at Databento ({had} taken over now)")
    for w in ws:
        k = key(w)
        if L.get(k, {}).get("job"): L[k].setdefault("est", P[k]); continue
        spent = sum(float(x.get("billed") or x.get("est") or 0) for x in L.values())
        if spent + P[k] > cap: raise Stop(f"STOP: ${spent:.2f} is ordered; {k} would pass the ${cap:.0f} cap")
        order(L, w, P[k]); time.sleep(PAUSE)
    save(L); print(f"PAID   ${sum(float(L[key(w)].get('billed') or L[key(w)].get('est') or 0) for w in ws):.2f} for {len(ws)} orders"); download(L, ws)
    try: cond = call("metadata.get_dataset_condition?" + urllib.parse.urlencode(dict(dataset=DATASET, start_date=str(FIRST.date()), end_date=str(END.date()))))
    except Stop as e: cond = str(e)
    json.dump(dict(kind=os.environ.get("OLDYEARS_KIND", "databento"), plan=plan, windows=[dict(sym=w[0][:2], contract=w[0], start=iso(w[1]), end=iso(w[2]), switch=iso(w[3]), file=L[key(w)]["file"]) for w in ws],
                   bad_days=[c for c in cond if c.get("condition") != "available"] if isinstance(cond, list) else cond), open(os.path.join(RAW, "manifest.json"), "w"), indent=1)
    print(f"HERE   {len(ws)} files in {RAW}")


if __name__ == "__main__":
    import argparse; p = argparse.ArgumentParser(); p.add_argument("cmd", choices=["cost", "buy"]); p.add_argument("--plan", choices=["auto", "both", "nq"], default="auto"); p.add_argument("--cap", type=float, default=CAP); p.add_argument("--from-year", type=int, default=2010, help="leave out the contracts before this year (only if NQ alone is above the cap; decided on the price, before any bar is seen)"); a = p.parse_args(); main(a.cmd, a.plan, a.cap, a.from_year)
