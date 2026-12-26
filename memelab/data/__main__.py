"""python -m memelab.data <nightly | listed | graduated | looks | now | launches | rates | poolbars | watch | again | summary>. Free public reads only; adds to memelab/store. See data/README.md."""
import sys


def main(a):
    what = a[0] if a else ""
    if what == "listed":
        from memelab.data import listed
        idx, gone = listed.run()
        print("listed:", len(idx), "coins, stopped:", [s for s, v in idx.items() if v["dead"]], "no data:", gone)
    elif what == "graduated":
        from memelab.data import chain
        print("new graduates:", chain.sample(int(a[1]) if len(a) > 1 else 40, int(a[2]) if len(a) > 2 else 10, budget=int(a[3]) if len(a) > 3 else 600))
    elif what == "looks":
        from memelab.data import chain
        print("looks added, not answered:", chain.looks(budget=int(a[1]) if len(a) > 1 else 600))
    elif what == "now":
        from memelab.data import chain
        print("accounts found:", chain.find_vaults(), "looks now:", chain.now_looks())
    elif what == "watch":
        from memelab.data import watch
        print("new coins met:", watch.run(float(a[1]) if len(a) > 1 else 30))
    elif what == "launches":                                # launches <how many> <from hours ago> <to hours ago> [seconds]
        import time
        from memelab.data import chain, launches
        n, far, near, sec = int(a[1]), float(a[2]), float(a[3]), float(a[4]) if len(a) > 4 else 600
        now = time.time()
        feed = chain.crawl(max(1, far / 24 + 0.1))
        print("launches drawn:", launches.draw(n, now - far * 3600, now - near * 3600, feed, int(now), budget=sec / 3), flush=True)
        print("looks added, not answered:", launches.looks(budget=sec), "now:", launches.now_looks())
    elif what == "rates":
        from memelab.data import rates
        print({k: v for k, v in rates.run().items() if k != "rows"})
    elif what == "summary":
        from memelab.data import summary
        for k, v in summary.run()["lists"].items():
            print(k, v["pools"], v["first_look"], *["\n   %s %s" % z for z in v["after"].items()])
    elif what == "poolbars":
        from memelab.data import poolbars
        print("pools with bars added, in file, no bars:", poolbars.run(float(a[1]) if len(a) > 1 else 600))
    elif what == "nightly":                                 # about 12 minutes; one source failing never stops the next
        import subprocess                                   # "nightly listed again" runs only those steps
        for step in (["listed"], ["again"], ["watch", "3"], ["graduated", "40", "2", "120"], ["now"], ["looks", "150"], ["launches", "40", "26", "2", "120"], ["base", "40", "2", "100"], ["summary"]):
            if len(a) > 1 and step[0] not in a[1:]:
                continue
            try:
                r = subprocess.run([sys.executable, "-m", "memelab.data"] + step, timeout=300, capture_output=True, text=True)
                print(step[0], "ok" if r.returncode == 0 else "FAILED: " + r.stderr.strip()[-200:], flush=True)
            except subprocess.TimeoutExpired:
                print(step[0], "stopped after 5 minutes, what it had is saved", flush=True)
    elif what == "base":
        from memelab.data import basechain
        print("new Base pairs:", basechain.sample(int(a[1]) if len(a) > 1 else 40, int(a[2]) if len(a) > 2 else 10, budget=float(a[3]) if len(a) > 3 else 300), flush=True)
        print("looks added, not answered:", basechain.looks(budget=float(a[3]) if len(a) > 3 else 300))
    elif what == "again":
        from memelab.data import watch
        print("looks added:", watch.again())
    else:
        print(__doc__)


main(sys.argv[1:])
