"""THE APP-OPEN INTRO, one film (owner 12-18 14:12 ET; re-cut 12-18 PM): the opening film (intro 3) then the dashboards' intros, cut and
'popped' on the beat of his song, sized for his iPhone, data + design only (no accounts, no balances, no names of his accounts).

  "I'm gonna give you the song to have with it slowly fading in ... don't have any of my accounts through it, it just be data or
   design ... faded in and out sounding cool with the intro when I first click the app all the way through the end of the
   animations. Add more effects / animation, pops to it." + "the sizing is wrong".
  12-18 PM: "Fix the full intro one last time, it's glitchy sometimes with white bars on the top or bottom, to many Olympus intros, it
   should have the data intro too" -> ONE Olympus part (the opening film; intro 1 / 2 and the OLYMPUS core are out), THE DATA INTRO
   (the Data tab's reel: its market scenes, cut on the beat), no light sweep and no glitch strips (the white bars), a fade to black.

Output (all in tools/web_public/renaissance/assets):
  olympus-intro.mp4        36.5 s of picture, 1080 x 2348 (= iPhone 16 Pro 402 x 874 x 2.687: fills his screen with nothing cut), 60 fps,
                           WITH HIS SONG AS ITS OWN SOUND TRACK (owner 12-18 ~16:00 ET "I don't hear the sound": a video's own sound
                           plays on an iPhone even on silent, is in step with the picture by itself, and one touch turns it on):
                           AAC 192k, 40 s (the last picture holds while the song's own fade-out ends), a 3 s soft fade-in added.
                           add_song() makes it from the silent picture; --song-only <silent.mp4> redoes only that step.
  olympus-cascade.mp4      the opening film alone (7 s, same size; the classic Home's film)          (not with --intro-only)
  olympus-cascade-anim.webp the same film as an animated image (when the phone refuses video, e.g. Low Power Mode)   (not with --intro-only)

The song (his TikTok pick, from his screen recording; tools/films/song_cut.sh) runs 92.3 BPM: a beat = 0.6499 s, the first beat at
0.025 s, the bar's kick on beat 3 of the grid (bars at 1.325 + 2.5996 k s). The intro's clock IS the song's clock (0 s = the film's
first frame), so every cut lands on a bar line or a beat and every pop on a beat.

Clips (tools/films/rec.js frame by frame; ~0.6 s a frame at this size, run three at a time):
  i3.mp4                 the opening film (intro 3, real NQ1! bars) at ?h=2352
  j_link.mp4             JARVIS: the four areas link up (design): renaissance/intros/jarvis-c.html?rec=1&reel=1&theme=dark --secs 2.9
  j_orb.mp4              JARVIS's orb gathering, slow motion: renaissance/intros/jarvis-b.html?rec=1&reel=1&theme=dark
                         --secs 4.1 --from 0.2 --speed 0.268 (before its greeting shows)
  t_summit.mp4           NQ's day as a line that rises into a mountain: renaissance/intros/trading-a.html?rec=1&theme=dark --secs 4
  t_canyon.mp4           flying through NQ and ES candles: renaissance/intros/trading-b.html?rec=1&theme=dark --secs 4
  trading.mp4            NQ yesterday, every minute, as one line of light: renaissance/intros/trading-c.html?rec=1&reel=1&theme=dark
  d_<scene>.mp4          THE DATA INTRO's scenes as the Data tab's reel shows them (no words, the picture filling the phone), at the
                         phone's own size: node rec.js 'renaissance/dataroom.html?rec=1&look=reel&flash=0&seg=99&order=<scene>&lead=1.2'
                         d_<scene>.mp4 --secs <s> --root ../web_public --size 402x874 --scale 2.68657
                         pulse 4.5 s, signals 6, vortex 4.5, city 6; d_globe --secs 2.8 --speed 1.5.
                         MARKET SCENES ONLY: the ring, the confidence field, the feed, the trade tree, the tunnel and the brain show
                         account or bot names (or a bot's trades and P&L) in their panels, so they are not in this film.
  (all with --root ../web_public --size 402x874 --scale 2.68657 = 1080 x 2348.) Every clip is used ONCE (owner 12-18 PM: "Why does
  it repeat"); the planner intros are left out (a light page and a date that would be wrong the next day).

  python tools/films/reel2.py --clips <dir> [--intro-only]
  python tools/films/reel2.py --song-only <silent intro.mp4>     (the sound track step alone)
"""
import argparse, os, subprocess, sys
import numpy as np
from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
ASSETS = os.path.join(ROOT, 'tools', 'web_public', 'renaissance', 'assets')
W, H, FPS = 1080, 2348, 60
BEAT, B0 = 0.64990, 0.025                     # the song's beat grid (s)
BAR0, BAR = B0 + 2 * BEAT, 4 * BEAT           # bar lines: 1.325 + 2.5996 k
def bar(k): return BAR0 + k * BAR

FILM_END = bar(2)                             # 6.524 s: the opening film hands over on a bar line
END = bar(13) + 1.4                           # ~36.5 s
def bt(k, n): return bar(k) + n * BEAT        # beat n after bar line k
# (start, end, clip, clip_from, speed): the clip plays from clip_from at `speed`.
# Owner 12-18 PM: "Why does it repeat you can definitely do better be more creative": EVERY SHOT ONCE (no clip twice), each with its own
# camera move (MOVES) and its own way in (ENTER), the cuts glow neon purple instead of flashing white.
SEGS = [
    (0.0,       FILM_END,  'i3',        0.0, 1.0),   # the opening film (his pick, untouched): the ONLY Olympus part
    (bar(2),    bar(3),    'j_link',    0.0, 1.0),   # JARVIS: Trading, Money, Planner and Agency link up into one core
    # THE DATA INTRO (the Data tab's reel): each market scene once, a bar each
    (bar(3),    bar(4),    'd_pulse',   1.0, 1.0),   # the NQ starburst: the newest 24 h of 1-minute bars
    (bar(4),    bar(5),    'd_signals', 1.5, 1.0),   # the signal beams
    (bar(5),    bar(6),    'd_city',    2.0, 1.0),   # the last 20 sessions as a city
    (bar(6),    bar(7),    'd_vortex',  1.2, 1.0),   # order flow: the vortex
    (bar(7),    bar(8),    't_summit',  0.5, 1.0),   # NQ's day as a line of light that rises into a mountain
    (bar(8),    bt(9, 2),  't_canyon',  0.0, 1.0),   # THE LIFT: flying through the canyon of NQ and ES candles
    (bt(9, 2),  bar(11),   'trading',   0.0, 1.0),   # NQ yesterday, every minute, closing into a ring
    (bar(11),   bar(12),   'd_globe',   0.0, 1.0),   # the globe of arcs, turning
    (bar(12),   END,       'j_orb',     0.0, 1.0),   # JARVIS's orb gathers (slow motion), to black on the last note
]
DROP = bar(8)
GLOW = np.array([150, 70, 255], np.float32)      # the cut's glow: neon purple, never white (12-18 PM: no white flashes)


def ease_out(x): return 1 - (1 - x) ** 3


class Clip:
    """one segment's frames, read in order from ffmpeg (trimmed, re-timed, cropped to the phone shape)"""
    def __init__(self, path, start, speed, n):
        vf = (f'trim=start={start:.4f},setpts=(PTS-STARTPTS)/{speed},fps={FPS},'
              f'scale={W}:-2:flags=lanczos,crop={W}:{H},format=rgb24')
        self.p = subprocess.Popen(['ffmpeg', '-v', 'error', '-i', path, '-vf', vf, '-frames:v', str(n), '-f', 'rawvideo', '-'],
                                  stdout=subprocess.PIPE)
        self.last = None

    def next(self):
        b = self.p.stdout.read(W * H * 3)
        if len(b) == W * H * 3:
            self.last = np.frombuffer(b, np.uint8).reshape(H, W, 3)
        return self.last if self.last is not None else np.zeros((H, W, 3), np.uint8)

    def close(self):
        try: self.p.stdout.close(); self.p.wait(timeout=5)
        except Exception: self.p.kill()


def on_bar(x): return abs((x - BAR0) / BAR - round((x - BAR0) / BAR)) < 1e-6


def smooth(x): x = min(1.0, max(0.0, x)); return x * x * (3 - 2 * x)


# each shot's own camera move over its segment, p = 0 -> 1: (zoom, roll in degrees, shift x px, shift y px). A roll's zoom is set to
# cover its largest angle for the whole shot (no breathing), and place() raises the zoom anyway so no empty corner ever shows.
def MOVES(name, p):
    m = smooth(p)
    return {'j_link':    (1.0 + 0.08 * m, 0.0, 0.0, 0.0),                # push in on the network
            'd_pulse':   (1.0 + 0.12 * m, 0.0, 0.0, 0.0),                # push in on the starburst
            'd_signals': (1.08, -2.0 + 4.0 * m, 0.0, 0.0),               # a slow roll across the beams
            'd_city':    (1.07, 0.0, 0.0, 70.0 - 140.0 * m),             # crane up the towers
            'd_vortex':  (1.14 + 0.10 * m, 3.5 * m, 0.0, 0.0),           # spin into the vortex
            't_summit':  (1.0 + 0.05 * m, 0.0, 0.0, 0.0),
            't_canyon':  (1.0 + 0.04 * m, 0.0, 0.0, 0.0),
            'trading':   (1.06, -1.5 + 3.0 * m, 0.0, 0.0),               # the ring turns
            'd_globe':   (1.19 + 0.08 * m, 5.0 * m, 0.0, 0.0),           # the globe turns
            'j_orb':     (1.0 + 0.10 * m, 0.0, 0.0, 0.0)}.get(name, (1.0, 0.0, 0.0, 0.0))


# how each shot comes in (s = seconds since its cut): extra (zoom, roll, shift x, radial blur) on top of its move, easing to 0
def ENTER(name, s):
    def k(d): return 1 - ease_out(min(1.0, s / d))
    if name == 'j_link':    return 0.20 * k(0.45), 0.0, 0.0, 0.10 * k(0.45)          # out of the opening film: pull back from close
    if name == 'd_pulse':   return 0.18 * k(0.35), 0.0, 0.0, 0.16 * k(0.35)          # into the data: a light-speed zoom
    if name in WHIP:        return 0.04 * k(0.24), 0.0, WHIP[name] * 0.11 * W * k(0.24), 0.0   # whip in from the side
    if name == 't_summit':  return 0.10 * k(0.42), 0.0, 0.0, 0.05 * k(0.42)
    if name == 't_canyon':  return 0.16 * k(0.50), 0.0, 0.0, 0.22 * k(0.50)          # THE LIFT: the hardest hit
    if name == 'trading':   return 0.25 * k(0.40), 0.0, 0.0, 0.08 * k(0.40)          # pull back to the ring
    if name == 'd_globe':   return 0.08 * k(0.45), -14.0 * k(0.45), 0.0, 0.0          # spin in
    return 0.0, 0.0, 0.0, 0.0
WHIP = {'d_signals': 1, 'd_city': -1, 'd_vortex': 1}
GRADE = {'d_globe': 1.5}                              # the globe's arcs are faint: brighter by half


def place(img, z, rot, sx, sy):
    """one resample: zoom z, roll rot (deg), shift (px) about the centre; the zoom is raised so the frame never shows an empty corner"""
    th = np.radians(abs(rot)); co, si = np.cos(th), np.sin(th)
    need = max((W / 2 * co + H / 2 * si) / max(1.0, W / 2 - abs(sx)), (W / 2 * si + H / 2 * co) / max(1.0, H / 2 - abs(sy)))
    z = max(z, need)
    if z <= 1.0005 and not rot and not sx and not sy:
        return img
    t = np.radians(rot); c, s = np.cos(t) / z, np.sin(t) / z
    cx, cy = W / 2, H / 2
    data = (c, s, cx + sx - c * cx - s * cy, -s, c, cy + sy + s * cx - c * cy)
    return np.asarray(Image.fromarray(img).transform((W, H), Image.AFFINE, data, resample=Image.BILINEAR))


def fx(img, t, i, rnd):
    """the look of every frame: t = the song clock (s), i = the segment. The shot's move + its way in, a small push on every beat,
    a hard hit on the lift (shake, colour split, a purple glow), a colour split on each cut, the last 0.9 s to black. No light sweep,
    no glitch strips and no white flash (12-18 PM: they read as glitchy white bars)."""
    if t < FILM_END:
        return img                                      # the opening film stays as he picked it
    st, en, name = SEGS[i][0], SEGS[i][1], SEGS[i][2]
    s = t - st
    if name in GRADE:                                   # a dim shot lifted to sit with the others
        img = np.minimum(img.astype(np.float32) * GRADE[name], 255).astype(np.uint8)
    beats_in = (t - B0) / BEAT
    since_beat = (beats_in - np.floor(beats_in)) * BEAT
    drop = abs(st - DROP) < 1e-6
    big = on_bar(st)
    z, rot, sx, sy = MOVES(name, s / max(1e-6, en - st))
    ez, erot, esx, blur = ENTER(name, s)
    z *= 1 + ez; rot += erot; sx += esx
    # a small push on every beat (on the lift's canyon a bigger one: it rides the beat)
    if since_beat < 0.22 and s > 0.3:
        z *= 1 + (0.045 if name == 't_canyon' else 0.022) * (1 - ease_out(since_beat / 0.22))
    if drop and s < 0.45:                               # shake on the lift (decays in 0.45 s)
        q = (1 - s / 0.45) ** 2
        sx += rnd.uniform(-14, 14) * q; sy += rnd.uniform(-14, 14) * q
    if blur > 0.004:                                    # radial blur: five copies pushed further in, averaged
        acc = np.zeros((H, W, 3), np.float32)
        for j in range(5):
            acc += place(img, z * (1 + blur * j / 4), rot, sx, sy)
        out = (acc / 5).astype(np.uint8)
    else:
        out = place(img, z, rot, sx, sy)
    # colour split on the cut (a bar 10 px -> 0 in 0.14 s, the lift 16), and on each beat of the canyon 4 px
    cs = 0
    if s < 0.14:
        cs = int(round((16 if drop else 10 if big else 6) * (1 - s / 0.14)))
    elif name == 't_canyon' and since_beat < 0.08:
        cs = int(round(4 * (1 - since_beat / 0.08)))
    if cs:
        out = out.copy()
        out[:, cs:, 0] = out[:, :-cs, 0].copy(); out[:, :-cs, 2] = out[:, cs:, 2].copy()
    # the glow: neon purple on the cut (a bar 0.30 -> 0 in 0.22 s, the lift 0.45 in 0.3 s), a breath on every beat
    a = 0.0
    gd = 0.30 if drop else 0.22
    if s < gd:
        a = (0.45 if drop else 0.30 if big else 0.18) * (1 - s / gd) ** 1.6
    elif since_beat < 0.12:
        a = 0.035 * (1 - since_beat / 0.12)
    if a > 0.004:
        f = out.astype(np.float32)
        f += (GLOW - f) * a
        out = f.astype(np.uint8)
    # the end: to black over the last 0.9 s
    if t > END - 0.9:
        k = max(0.0, (END - t) / 0.9) ** 1.4
        out = (out.astype(np.float32) * k).astype(np.uint8)
    return out


SONG = os.path.join(ASSETS, 'olympus-song.m4a')   # his song (40 s, tools/films/song_cut.sh): the source of the film's sound track


def add_song(silent, out):
    """the film + his song as ONE file: the picture copied as it is, the song from 0 s (the film's clock is the song's clock), a 3 s
    soft fade-in on top of its own start, its own fade-out at 37-40 s kept (the last picture holds), AAC 192k, moov first"""
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', silent, '-i', SONG, '-map', '0:v:0', '-map', '1:a:0', '-c:v', 'copy',
                    '-af', 'afade=t=in:st=0:d=3:curve=hsin', '-c:a', 'aac', '-b:a', '192k', '-ar', '44100', '-ac', '2',
                    '-movflags', '+faststart', out], check=True)


def build(clips, out_dir, keep_master, intro_only=False):
    for _, _, name, _, _ in SEGS:
        if not os.path.exists(os.path.join(clips, name + '.mp4')):
            sys.exit(f'missing clip {name}.mp4 in {clips}')
    n_total = int(round(END * FPS))
    master = os.path.join(clips, 'intro_master.mp4')
    enc = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-',
                            '-c:v', 'libx264', '-preset', 'medium', '-crf', '14', '-pix_fmt', 'yuv420p', master], stdin=subprocess.PIPE)
    rnd = np.random.default_rng(7)
    seg_i, clip = -1, None
    for n in range(n_total):
        t = n / FPS
        i = max(j for j, s in enumerate(SEGS) if s[0] <= t + 1e-9)
        if i != seg_i:
            if clip: clip.close()
            st, en, name, frm, sp = SEGS[i]
            clip = Clip(os.path.join(clips, name + '.mp4'), frm, sp, int(round((en - st) * FPS)) + 2)
            seg_i = i
        frame = clip.next()
        enc.stdin.write(np.ascontiguousarray(fx(frame, t, i, rnd)).tobytes())
        if n % 300 == 0:
            print(f'frame {n}/{n_total}', flush=True)
    clip.close(); enc.stdin.close(); enc.wait()
    # the phone copy: light denoise, crf 30, faststart (plays while it downloads), then his song as its sound track. 12-18 PM: crf 30, not 27:
    # the shots are dense (the city's points, the vortex lines, the canyon, the globe); at 1:1 crops crf 30 looks the same as 27-29 on a
    # phone and keeps the file near 16 MB with the song (crf 29 made the every-shot-once cut 18.7 MB), so the first open streams without a stall
    out = os.path.join(out_dir, 'olympus-intro.mp4')
    silent = os.path.join(clips, 'intro_silent.mp4')
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', master, '-vf', 'hqdn3d=1.2:1.2:4:4', '-c:v', 'libx264', '-preset', 'slow',
                    '-crf', '30', '-profile:v', 'high', '-level', '5.1', '-pix_fmt', 'yuv420p', '-g', '120', '-an', '-movflags', '+faststart', silent],
                   check=True)
    add_song(silent, out)
    if intro_only:
        print(os.path.relpath(out, ROOT), os.path.getsize(out) // 1024, 'KB')
        if not keep_master:
            os.remove(master)
        return
    # the opening film alone (7 s) for the classic Home, and its animated-image copy (720 wide, 30 fps)
    film = os.path.join(out_dir, 'olympus-cascade.mp4')
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', os.path.join(clips, 'i3.mp4'), '-vf', f'crop={W}:{H},hqdn3d=1.2:1.2:4:4',
                    '-c:v', 'libx264', '-preset', 'slow', '-crf', '28', '-profile:v', 'high', '-level', '5.1', '-pix_fmt', 'yuv420p',
                    '-an', '-movflags', '+faststart', film], check=True)
    anim = os.path.join(out_dir, 'olympus-cascade-anim.webp')
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', os.path.join(clips, 'i3.mp4'), '-vf', f'crop={W}:{H},fps=30,scale=720:-2:flags=lanczos',
                    '-c:v', 'libwebp', '-lossless', '0', '-q:v', '48', '-compression_level', '6', '-loop', '1', '-an', anim], check=True)
    for p in (out, film, anim):
        print(os.path.relpath(p, ROOT), os.path.getsize(p) // 1024, 'KB')
    if not keep_master:
        os.remove(master)


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('--clips')
    ap.add_argument('--out', default=ASSETS)
    ap.add_argument('--keep-master', action='store_true')
    ap.add_argument('--intro-only', action='store_true', help='only the app-open film (the opening film copies stay as they are)')
    ap.add_argument('--song-only', metavar='SILENT_MP4', help='only put his song on an already built silent film')
    a = ap.parse_args()
    if a.song_only:
        add_song(a.song_only, os.path.join(a.out, 'olympus-intro.mp4'))
    elif a.clips:
        build(a.clips, a.out, a.keep_master, a.intro_only)
    else:
        ap.error('--clips or --song-only')
