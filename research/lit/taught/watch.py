"""Google's Gemini watches the LIT videos (official YouTube-link feature, free, 8 hours of video a day) and answers one fixed question.
The key is the owner's, saved as a Network secret for generativelanguage.googleapis.com; this file never sees it (the header below is a dummy).
python -X utf8 watch.py key | run [OUT] [HOW_MANY] | table [OUT] | page     Answers stay in OUT (private, default /root/lit_videos), never in git."""
import concurrent.futures as cf, json, os, re, sys, time, urllib.error, urllib.request
HERE = os.path.dirname(os.path.abspath(__file__)); API = os.environ.get("LIT_WATCH_API", "https://generativelanguage.googleapis.com/v1beta"); WAIT = float(os.environ.get("LIT_WATCH_WAIT", "6"))
MODELS = ("gemini-helium", "gemini-3.8-flash")
FIELDS = {"build_up": "what counts as build-up / accumulation / liquidity", "inducement": "what counts as inducement, how big, how fast, which levels", "break": "which chart and what exactly confirms the real break (R-BoS) and what is a fake one",
          "entry": "where exactly the entry is and on which chart", "stop": "where the stop is", "target": "where the target is, partial closes, when the stop is moved", "risk": "how much is risked per trade, in percent or money, and whether it changes from trade to trade",
          "hours": "which hours or sessions, converted to New York time, with the time zone used on screen", "no_trade": "when they do NOT trade", "results": "results shown: number of trades, win rate, dates, account; or 'not said'", "market": "market and chart sizes shown",
          "examples": "list of every worked trade: {time in video, market, date if visible, side, entry, stop, target, outcome, live or after the fact}"}
ASK = ("Watch the whole video, picture and sound. I want the trading method LIT (Liquidity Inducement Theorem) as exact rules, not a summary. Answer only with one JSON object with these keys: "
       + "; ".join(f"{k}: {v}" for k, v in FIELDS.items()) + ". Use short plain English, quote every number exactly, add the time in the video (MM:SS) after each fact, and write 'not said' when the video does not say it. Never fill a gap from your own knowledge.")


def call(path, body=None):
    q = urllib.request.Request(API + path, data=json.dumps(body).encode() if body else None, headers={"x-goog-api-key": "set-by-the-network-secret", "Content-Type": "application/json"})
    with urllib.request.urlopen(q, timeout=120) as r: return json.load(r)


def text(x): return "".join(c.get("text", "") for s in x.get("steps", []) if s.get("type") == "model_output" for c in s.get("content", []) if c.get("type", "text") == "text") or x.get("output_text", "")
def videos(): return re.findall(r"\[(.+?)\]\(https://www\.youtube\.com/watch\?v=([\w-]{11})\)", open(os.path.join(HERE, "VIDEOS.md"), encoding="utf8").read())
def why(e):
    try: return f"{e.code} {json.loads(e.read())['error']['message'][:160]}"
    except Exception: return str(e)[:160]


def watch(title, vid, out):
    f = os.path.join(out, vid + ".json")
    if os.path.exists(f): return vid, "already done"
    err = "no answer"
    for m in MODELS:
        try:
            x = call("/interactions", {"model": m, "input": [{"type": "video", "uri": f"https://www.youtube.com/watch?v={vid}", "processing": "auto"}, {"type": "text", "text": ASK}], "background": True}); t = time.time()
            while x.get("status") == "in_progress" and time.time() - t < 900: time.sleep(WAIT); x = call(f"/interactions/{x['id']}")
            s = text(x); j = re.search(r"\{.*\}", s, re.S)
            if x.get("status") not in ("completed", "in_progress") and "RESOURCE_EXHAUSTED" in json.dumps(x): return vid, "LIMIT " + json.dumps(x.get("errors") or x.get("error") or "")[:160]     # a background job reports the limit here, not as a 429
            if not j: err = f"{m}: {x.get('status')}, no rules in the answer"; continue
            a = json.loads(j[0]); a = {k: a.get(k, "missing from the answer") for k in FIELDS}; json.dump(dict(id=vid, title=title, model=m, answer=a), open(f, "w", encoding="utf8"), ensure_ascii=False, indent=1); return vid, "watched"
        except urllib.error.HTTPError as e:
            err = why(e)
            if e.code == 429: return vid, "LIMIT " + err
        except Exception as e: err = str(e)[:160]
    return vid, "FAILED " + err


if __name__ == "__main__":
    what = sys.argv[1]; out = sys.argv[2] if len(sys.argv) > 2 else "/root/lit_videos"; os.makedirs(out, exist_ok=True)
    if what == "key":
        try: print("KEY WORKS:", ", ".join(m["name"].split("/")[-1] for m in call("/models?pageSize=200").get("models", []) if m["name"].split("/")[-1] in MODELS) or "but neither model is offered")
        except urllib.error.HTTPError as e: print("NO KEY YET:", why(e))
    elif what == "run":
        L = videos()[:int(sys.argv[3]) if len(sys.argv) > 3 else None]; stop = False
        with cf.ThreadPoolExecutor(3) as p:
            for g in range(0, len(L), 3):
                for v, s in p.map(lambda a: watch(*a, out), L[g:g + 3]): print(v, s, flush=True); stop |= s.startswith("LIMIT")
                if stop: print("daily limit reached: run again after 3 AM ET, finished videos are kept"); break
    elif what == "page":     # the phone page's copy of the question and the list (tools/web_public/videos/)
        json.dump(dict(ask=ASK, fields=list(FIELDS), videos=[dict(id=v, title=t) for t, v in videos()]), open(os.path.join(HERE, "../../../tools/web_public/videos/videos.json"), "w", encoding="utf8"), ensure_ascii=False, indent=1)
    else:
        A = [json.load(open(os.path.join(out, f), encoding="utf8")) for f in sorted(os.listdir(out)) if f.endswith(".json")]; print(len(A), "videos")
        for k in FIELDS: print("\n##", k, *[f"\n- {a['id']}: {json.dumps(a['answer'][k], ensure_ascii=False) if not isinstance(a['answer'][k], str) else a['answer'][k]}" for a in A if str(a["answer"][k]).strip().lower() not in ("not said", "missing from the answer")], sep="")
