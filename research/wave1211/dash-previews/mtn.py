"""Inline SVG mountains (no image files): the Olympus peak in gray with a gold summit."""

_n = [0]


def _uid():
    _n[0] += 1
    return "m%d" % _n[0]


def peak(w=390, h=360, px=195, tone="dark", glow=True, style=""):
    """A single tall peak (like the live Home/Trading photo), drawn in SVG.
    tone 'photo' = bright ridges (used where the old takes faded a photo with opacity),
    tone 'dark' = quiet gray layers for new designs."""
    u = _uid()
    if tone == "photo":
        back, mid, front, snow, sky = "#5d6168", "#8d9299", "#3a3d42", "#e9ecef", "#2a2c30"
    else:
        back, mid, front, snow, sky = "#1b1d21", "#26292e", "#141518", "#8c9199", "#101113"
    x = px
    pts_back = f"M0 260 L40 230 L90 245 L{x-80} 190 L{x-40} 150 L{x} 52 L{x+38} 132 L{x+70} 160 L{x+120} 150 L{x+170} 205 L390 190 V360 H0 Z"
    pts_mid = f"M0 300 L60 262 L{x-60} 230 L{x-20} 205 L{x+20} 220 L{x+90} 196 L{x+150} 236 L390 226 V360 H0 Z"
    pts_front = "M0 330 L70 300 L140 318 L210 290 L280 312 L340 296 L390 306 V360 H0 Z"
    snowp = (f"M{x} 52 L{x-12} 84 L{x-4} 88 L{x-22} 120 L{x-14} 122 L{x-34} 152 "
             f"M{x} 52 L{x+10} 80 L{x+3} 86 L{x+18} 110 L{x+10} 114 L{x+26} 136")
    g = ""
    if glow:
        g = (f'<radialGradient id="{u}g" cx="{x/390:.3f}" cy="0.15" r="0.35"><stop offset="0" stop-color="#f6e7bf" stop-opacity=".55"/>'
             f'<stop offset="1" stop-color="#f1c14b" stop-opacity="0"/></radialGradient>')
    return (
        f'<svg class="mtn" width="{w}" height="{h}" viewBox="0 0 390 360" preserveAspectRatio="xMidYMid slice" aria-hidden="true" style="{style}">'
        f'<defs>{g}<linearGradient id="{u}f" x1="0" y1="0" x2="0" y2="1"><stop offset=".55" stop-color="{sky}" stop-opacity="0"/>'
        f'<stop offset="1" stop-color="#101113"/></linearGradient>'
        f'<linearGradient id="{u}r" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="{mid}"/><stop offset=".5" stop-color="{back}"/></linearGradient></defs>'
        + (f'<rect width="390" height="360" fill="url(#{u}g)"/>' if glow else "")
        + f'<path d="{pts_back}" fill="url(#{u}r)"/>'
        f'<path d="{snowp}" fill="none" stroke="{snow}" stroke-width="1.4" stroke-linejoin="round" opacity=".7"/>'
        f'<path d="{pts_mid}" fill="{back}" opacity=".9"/>'
        f'<path d="{pts_front}" fill="{front}"/>'
        f'<rect width="390" height="360" fill="url(#{u}f)"/>'
        + (f'<circle cx="{x}" cy="52" r="3" fill="#f1c14b"/>' if glow else "")
        + "</svg>"
    )


def ridge(w=390, h=120, style="", fill="#17181b", line="#2c2f34"):
    """A low horizon ridge for the bottom of a screen."""
    return (f'<svg class="mtn" width="{w}" height="{h}" viewBox="0 0 390 120" preserveAspectRatio="none" aria-hidden="true" style="{style}">'
            f'<path d="M0 90 L40 70 L80 82 L130 40 L170 64 L205 18 L240 58 L290 44 L340 74 L390 60 V120 H0 Z" fill="{fill}" stroke="{line}"/>'
            f'<path d="M0 108 L60 92 L120 104 L190 86 L250 100 L320 88 L390 98 V120 H0 Z" fill="#131416"/>'
            f'<circle cx="205" cy="18" r="2.5" fill="#f1c14b"/></svg>')
