"""Stream Nasdaq's free ITCH days through ./itch, never storing a day.
python fetch.py OUTROOT [--par 2] [--smoke] [file ...]   (resumes by byte range when the line drops)"""
import subprocess, sys, os, time, json, threading, queue
URL = "https://emi.nasdaq.com/ITCH/Nasdaq%20ITCH/"
FILES = ["S112825-v50.txt.gz", "S120825-v50.txt.gz", "S120925-v50.txt.gz", "S121125-v50.txt.gz", "S121025-v50.txt.gz",
         "S121225-v50.txt.gz", "S121625-v50.txt.gz", "S121825-v50.txt.gz", "S121725-v50.txt.gz", "itch50_05_15.gz",
         "itch50_05_18.gz", "S061226-v50.txt.gz"]
HERE = os.path.dirname(os.path.abspath(__file__))

def size(f):
    for k in range(8):  # the server now and then drops a request
        h = subprocess.run(["curl", "-sSI", "-m", "60", URL + f], capture_output=True, text=True).stdout.lower()
        n = [l for l in h.splitlines() if l.startswith("content-length")]
        if n: return int(n[-1].split(":")[1])
        time.sleep(5 * (k + 1))
    raise SystemExit("no size for " + f)

def one(f, root, limit=None):
    out = os.path.join(root, f.split(".")[0]); os.makedirs(out, exist_ok=True)
    if os.path.exists(out + "/meta.json"): return print("have", f, flush=True)
    total = size(f); end = min(total, limit or total); t0 = time.time(); pos = 0; bad = 0
    gz = subprocess.Popen(["gzip", "-dc"], stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
    ps = subprocess.Popen([os.path.join(root, "itch"), out], stdin=gz.stdout); gz.stdout.close()
    while pos < end and bad < 60:
        c = subprocess.Popen(["curl", "-sS", "--fail", "--speed-limit", "50000", "--speed-time", "60", "-r", f"{pos}-{end-1}", URL + f], stdout=subprocess.PIPE)
        p0 = pos
        while (b := c.stdout.read(1 << 20)):
            gz.stdin.write(b); pos += len(b)
        c.wait()
        if pos < end:
            bad = bad + 1 if pos == p0 else 0
            print(f, "resume at", pos, "curl", c.returncode, flush=True); time.sleep(min(60, 5 * (bad + 1)))
    gz.stdin.close(); gz.wait(); ps.wait()
    s = time.time() - t0
    print(f, f"done {pos/1e9:.2f} GB of {total/1e9:.2f} in {s/60:.1f} min, {pos/s/1e6:.1f} MB/s, gzip {gz.returncode}", open(out + "/meta.json").read().strip(), flush=True)

if __name__ == "__main__":
    a = sys.argv[1:]; par = int(a[a.index("--par") + 1]) if "--par" in a else 2
    root = a[0]; os.makedirs(root, exist_ok=True); smoke = "--smoke" in a
    os.path.exists(root + "/itch") or subprocess.check_call(["g++", "-O3", "-march=native", "-std=c++17", "-o", root + "/itch", HERE + "/itch.cpp"])
    fs = [x for x in a[1:] if x.endswith(".gz")] or (FILES[:1] if smoke else FILES)
    q = queue.Queue(); [q.put(f) for f in fs]
    def work():
        while True:
            try: f = q.get_nowait()
            except queue.Empty: return
            one(f, root, 300_000_000 if smoke else None)
    th = [threading.Thread(target=work) for _ in range(min(par, 2))]; [t.start() for t in th]; [t.join() for t in th]
