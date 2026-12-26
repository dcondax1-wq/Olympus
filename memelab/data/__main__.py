"""python -m memelab.data <listed | graduated | looks | watch [minutes] | all>. Free public reads only; adds to memelab/store."""
import sys


def main(a):
    what = a[0] if a else ""
    if what in ("listed", "all"):
        from memelab.data import listed
        idx, gone = listed.run()
        print("listed:", len(idx), "coins, stopped:", [s for s, v in idx.items() if v["dead"]], "no data:", gone)
    elif what == "graduated":
        from memelab.data import chain
        print("new graduates:", chain.sample(int(a[1]) if len(a) > 1 else 40, int(a[2]) if len(a) > 2 else 8, budget=int(a[3]) if len(a) > 3 else 600))
    elif what == "looks":
        from memelab.data import chain
        print("looks added, not answered:", chain.looks(budget=int(a[1]) if len(a) > 1 else 600))
    else:
        print(__doc__)


main(sys.argv[1:])
