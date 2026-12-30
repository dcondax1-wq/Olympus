"""The lines JARVIS says most, made beforehand in his own voice: tools/web_public/jarvis/voices/lines.json + <voice>.mp3s (many small MP3s in one file).
They play at once, on any device, with no signal. The texts are below; fixed answers of core/ are picked up by themselves.

    python3 tools/voice_lines.py list                      every line, one per row
    python3 tools/voice_lines.py make <model folder> <voices folder> [whisper folder] [utmos.onnx]
        needs: pip install ptts soundfile (and faster-whisper, onnxruntime, scipy to pick the best of three takes)

Model: Phonon 31M (Gradium, Apache-2.0). Voices: Gradium's own catalogue, licensed for this use; nobody's voice is copied."""
import ast, json, pathlib, re, sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
OUT = ROOT / "tools/web_public/jarvis/voices"
SAMPLE = "Good evening. All systems are running, and nothing needs you right now."
# for every voice: hello, thinking, done, and what he says when something is missing
FIRST = """Good morning.|Good afternoon.|Good evening.|Welcome back.|At your service.|Yes?|I'm listening.|Go ahead.|One moment.|Let me check.|Still working on it.|On it.|Done.|Of course.|Understood.|Right away.
It is on your screen.|Here it is.|I did not catch that.|I could not do that.|Something went wrong there. Ask me again.|This is my voice now.|Good night.|Goodbye.|Okay. Tap me any time."""
MORE = """Good morning, sir.|Good afternoon, sir.|Good evening, sir.|Welcome back, sir.|Hello.|Hello again.|Late night.|You are up early.|Good to see you.|All systems are running.|JARVIS is online.|I am waking the PC.|Everything is quiet.|Nothing needs you right now.|There is one thing for you.|There are two things for you.|There are three things for you.|I am here.|I am ready.
Very good.|Very well.|Certainly.|Absolutely.|Yes.|No.|Right.|Right away, sir.|As you wish.|Consider it done.|All done.|That is done.|All set.|Good.|Noted.|I have made a note of that.|I will remember that.|I will take care of it.|I am on it.|Working on it.|Starting now.|Give me a second.|Let me look.|Let me see.|Let me think.|Looking at your files.|Checking your calendar.|Checking your accounts.|Reading the news.|Almost there.|This takes a minute.|I will tell you when it is ready.
Sent to your screen.|Here is what I found.|Here is the short version.|Here is your briefing.|Here is the plan.|Here is the draft.|The full report is on your screen.|That was the briefing.|That is all for now.|That is everything.|Shall I go on?|Shall I read the rest?|Shall I do it?|Is that right?|Anything else?|Do you want the details?|Which one do you mean?|Did you mean the first one?|Say yes, and I will do it.|I need your yes for that.|Nothing is sent without you.|It is ready for you.|The draft is ready for you.|I stopped.|Stopped.|Paused.|Going on.|Cancelled.|I have cancelled it.|I have put it back.|Undone.
Right now.|Today.|Tomorrow.|Next for you.|Your planner.|Your calendar.|Your accounts.|Your bots.|The markets.|The weather.|The news.|Next big news.|First payout.|Tightest account.|Your messages.|Your agency.|Your money.|Your day.|This week.|One more thing.|First.|Second.|Third.|And finally.
No open trade.|Trading is off, by your choice.|Trading is paused.|The bots are off, by your choice.|The PC is quiet.|The PC is on.|The market is open.|The market is closed.|Your planner is empty today.|Nothing on your calendar today.|No big news today.|No new messages.|Your accounts are safe.|I never place a trade. That stays with you.
I found nothing.|I am not sure.|I do not know that yet.|I do not have that number yet.|I could not reach your computer.|Your computer is asleep.|There is no signal right now.|That took too long. Ask me again.|The microphone is blocked.|I cannot hear you right now. Type to me.|Say that again, please.|I have not said anything yet.|I am using what I have on this device.|That stays on this device.|I need to be connected for that.|I will try again in a minute.|Slower it is.|A little faster.|I will be quiet now.|My voice is on.|I stopped listening. Tap when you need me.|I can read it to you."""


def core_lines():
    """the fixed answers of core/: every {"say": "..."} without a number or a name in it"""
    out = set()
    for f in sorted((ROOT / "core").rglob("*.py")):
        for n in ast.walk(ast.parse(f.read_text(encoding="utf-8"))):
            if isinstance(n, ast.Dict):
                for k, v in zip(n.keys, n.values):
                    if isinstance(k, ast.Constant) and k.value == "say" and isinstance(v, ast.Constant) and isinstance(v.value, str) and re.fullmatch(r"[A-Z][a-zA-Z',.;: ]{3,110}[.?!]", v.value): out.add(v.value)
    return sorted(out)


def lines(voice, default="edwin"):
    a = [SAMPLE] + [x for l in FIRST.splitlines() for x in l.split("|")]
    if voice == default: a += [x for l in MORE.splitlines() for x in l.split("|")] + core_lines()
    return list(dict.fromkeys(p.strip() for x in a for p in re.split(r"(?<=[.?!])\s+", x)))          # say.js looks a line up sentence by sentence


bare = lambda t: re.sub(r"[^a-z0-9']+", " ", t.lower().replace("’", "'")).strip()          # the same key as say.js


def make(model, voices, whisper="", utmos=""):
    import io, numpy as np, ptts, soundfile as sf
    t = ptts.TTS(model, lang="en", quant="q8"); judge = None
    if whisper and utmos:
        import onnxruntime as ort; from faster_whisper import WhisperModel; from scipy.signal import resample_poly
        W = WhisperModel(whisper, device="cpu", compute_type="int8", cpu_threads=2); M = ort.InferenceSession(utmos)
        def judge(y, text):
            z = resample_poly(y, 2, 3).astype(np.float32); heard = bare(" ".join(s.text for s in W.transcribe(np.pad(z, 4000), language="en", beam_size=1)[0])); mos = float(M.run(None, {"wave": (z / (np.abs(z).max() + 1e-9) * .7)[None]})[0].ravel()[0])
            return (bare(heard) == bare(text), mos)
    index = {}; report = []; was = json.loads((OUT / "lines.json").read_text(encoding="utf-8")) if (OUT / "lines.json").is_file() else {}      # a line that is there stays as it is; delete the files to make all of them again
    for v, name in {"edwin": "Edwin", "reuben": "Reuben", "hugh": "Hugh", "bryony": "Bryony"}.items():
        t.add_voice(name, f"{voices}/{name}.safetensors"); blob = b""; L = {}; have = was.get(v, {}).get("lines", {}); old = (OUT / f"{v}.mp3s").read_bytes() if have else b""
        for text in lines(v):
            if len(bare(text)) > 160: continue
            if bare(text) in have: a, n = have[bare(text)]; L[bare(text)] = [len(blob), n]; blob += old[a:a + n]; continue
            takes = []
            for seed in ((7, 21, 42) if judge else (7,)):
                y = np.asarray(t.synth(text, voice=name, seed=seed), np.float32); loud = np.where(np.abs(y) > .006)[0]
                if len(loud): y = y[max(0, loud[0] - 480): loud[-1] + 1200]; takes.append(((judge(y, text) if judge else (True, 0)), y))
            (heard, mos), y = max(takes, key=lambda x: x[0]); report.append((v, text, heard, mos)); f = io.BytesIO()
            sf.write(f, y, t.sample_rate, format="MP3", subtype="MPEG_LAYER_III", bitrate_mode="CONSTANT", compression_level=.6); b = f.getvalue(); L[bare(text)] = [len(blob), len(b)]; blob += b
        (OUT / f"{v}.mp3s").write_bytes(blob); index[v] = {"file": f"{v}.mp3s", "lines": L}; print(v, len(L), "lines", len(blob), "bytes", flush=True)
    (OUT / "lines.json").write_text(json.dumps(index, separators=(",", ":")), encoding="utf-8")
    if judge:
        for v in index: r = [x for x in report if x[0] == v]; r and print(v, "naturalness", round(float(np.mean([x[3] for x in r])), 2), "understood word for word", sum(x[2] for x in r), "of", len(r))
        for x in report:
            if not x[2]: print("  not word for word:", x[0], x[1])


if __name__ == "__main__":
    if sys.argv[1:2] == ["make"]: make(*sys.argv[2:])
    else: print("\n".join(lines("edwin"))); print(len(lines("edwin")), "lines", file=sys.stderr)
