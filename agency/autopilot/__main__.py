import sys

try:  # no black console flashes from its git children on Windows (engine/nowindow.py, night-noflash)
    import engine.nowindow  # noqa: F401
except Exception:
    pass

from .run import main

sys.exit(main())
