"""Olympus desktop wallpapers for the owner's PC (owner 2026-12-20: "I don't like the background ... make it look good").

    python tools/pc_look/make_wallpapers.py            # writes tools/pc_look/wallpapers/olympus-<look>.jpg (3840x2160)

Same look as the phone app: black, neon purple light, ice blue accent, no gold, no Greek, no text. The left third stays dark so
the desktop icons read; the light sits right of centre so any screen shape (16:9, 16:10, 21:9) crops safely with "Fill".
A little film grain stops colour banding on 8-bit screens. scripts/pc_makeover.ps1 sets one of these (default: aurora).
"""
import os

import numpy as np
from PIL import Image

W, H = 3840, 2160
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "wallpapers")
PURPLE = np.array([0.62, 0.27, 1.00])    # neon purple (Home / money accent)
VIOLET = np.array([0.36, 0.16, 0.78])
ICE = np.array([0.45, 0.78, 1.00])       # ice blue (trading accent)
BASE = np.array([0.012, 0.012, 0.022])   # near black, a touch of blue


def grid():
    y, x = np.mgrid[0:H, 0:W].astype(np.float32)
    return x / W, y / H


def glow(x, y, cx, cy, rx, ry, power=2.0):
    d = ((x - cx) / rx) ** 2 + ((y - cy) / ry) ** 2
    return np.exp(-d ** (power / 2.0))


def finish(img, name, seed):
    rng = np.random.default_rng(seed)
    x, y = grid()
    vign = 1.0 - 0.55 * np.clip(((x - 0.62) / 0.75) ** 2 + ((y - 0.55) / 0.85) ** 2, 0, 1)   # darker edges
    img = img * vign[..., None]
    img = 1.0 - np.exp(-img * 1.35)                                            # soft tone curve, no clipped highlights
    img = img + rng.normal(0, 0.006, img.shape)                                # grain = no banding
    img = np.clip(img, 0, 1) ** (1 / 1.08)
    os.makedirs(OUT, exist_ok=True)
    path = os.path.join(OUT, f"olympus-{name}.jpg")
    Image.fromarray((img * 255 + 0.5).astype(np.uint8), "RGB").save(path, quality=92, optimize=True, progressive=True,
                                                                     subsampling=0)
    return path


def aurora():
    """Two soft light curtains (purple below, ice blue above) sweeping up to the right."""
    x, y = grid()
    img = np.broadcast_to(BASE, (H, W, 3)).copy()
    for k, (col, off, amp, width, gain) in enumerate(((PURPLE, 0.70, 0.16, 0.050, 1.25), (VIOLET, 0.80, 0.12, 0.085, 0.80),
                                                      (ICE, 0.47, 0.10, 0.030, 0.55))):
        band_y = off - 0.38 * (x - 0.35) + amp * np.sin(x * (5.0 + k) + k * 1.7) * x       # curve rising to the right
        d = np.abs(y - band_y)
        curtain = np.exp(-(d / width) ** 2) + 0.35 * np.exp(-(d / (width * 4)) ** 2)
        rn = (np.sin(x * 37 + 1.3) + 0.7 * np.sin(x * 61 + k) + 0.5 * np.sin(x * 97 + 2.1 * k) + 0.4 * np.sin(x * 13))
        rays = 0.86 + 0.14 * np.tanh(rn)                                                    # soft, uneven rays
        fade = np.clip((x - 0.22) / 0.45, 0, 1) ** 1.6                                     # dark left third (icons)
        img += (curtain * rays * fade * gain)[..., None] * col * 0.55
    img += glow(x, y, 0.78, 0.78, 0.30, 0.30)[..., None] * PURPLE * 0.30
    img += glow(x, y, 0.92, 0.18, 0.20, 0.22)[..., None] * ICE * 0.10
    return finish(img, "aurora", 1)


def orbit():
    """Thin neon rings around a dark core, like a planet's orbit lines seen from above."""
    x, y = grid()
    ax = (x - 0.66) * (W / H)
    ay = (y - 0.52)
    img = np.broadcast_to(BASE, (H, W, 3)).copy()
    t = np.deg2rad(-18)
    u, v = ax * np.cos(t) - ay * np.sin(t), ax * np.sin(t) + ay * np.cos(t)
    for r, col, wdt, g in ((0.34, PURPLE, 0.0022, 1.0), (0.50, VIOLET, 0.0016, 0.7), (0.68, ICE, 0.0013, 0.55),
                           (0.86, PURPLE, 0.0012, 0.35)):
        e = np.sqrt((u / 1.55) ** 2 + v ** 2)                                     # ellipse distance
        ring = np.exp(-((e - r) / wdt) ** 2) + 0.25 * np.exp(-((e - r) / (wdt * 9)) ** 2)
        side = 0.55 + 0.45 * np.cos(np.arctan2(v, u) + 0.8)                       # one side brighter (light from top right)
        img += (ring * side * g)[..., None] * col * 0.9
    core = np.sqrt((ax * 1.0) ** 2 + ay ** 2)
    img += np.exp(-(core / 0.20) ** 2)[..., None] * PURPLE * 0.42
    img += np.exp(-(core / 0.06) ** 2)[..., None] * np.array([0.85, 0.75, 1.0]) * 0.35
    img *= np.clip((x - 0.10) / 0.45, 0.25, 1)[..., None] ** 0.8                   # icons side darker
    return finish(img, "orbit", 2)


def graphite():
    """The calm one for trading days: graphite black, a faint ice-blue contour field, one soft purple light."""
    x, y = grid()
    img = np.broadcast_to(BASE * 1.4, (H, W, 3)).copy()
    field = (np.sin(x * 7.0 + np.sin(y * 3.1) * 1.8) + np.sin(y * 9.0 + np.sin(x * 2.3) * 2.1)
             + 0.6 * np.sin((x + y) * 5.0))
    lines = np.exp(-((np.mod(field * 3.0, 1.0) - 0.5) / 0.035) ** 2)              # contour lines
    fade = np.clip((x - 0.30) / 0.5, 0, 1) * (0.35 + 0.65 * glow(x, y, 0.75, 0.55, 0.45, 0.55))
    img += (lines * fade)[..., None] * ICE * 0.085
    img += glow(x, y, 0.80, 0.70, 0.35, 0.32)[..., None] * VIOLET * 0.22
    return finish(img, "graphite", 3)


if __name__ == "__main__":
    for fn in (aurora, orbit, graphite):
        p = fn()
        print(f"{os.path.relpath(p)}  {os.path.getsize(p) / 1e6:.2f} MB")
