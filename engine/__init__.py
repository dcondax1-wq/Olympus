# night-noflash 2026-12-05: no black console flashes (the owner saw git.exe windows) from any BACKGROUND python process that
# imports engine: engine/nowindow.auto() gives every child CREATE_NO_WINDOW (Windows only, not in a visible console window).
try:
    from . import nowindow as _nowindow  # noqa: F401
except Exception:  # noqa: BLE001
    pass
