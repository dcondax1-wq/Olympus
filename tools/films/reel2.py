"""THE APP-OPEN INTRO, one film (owner 12-18 14:12 ET; re-cut 12-18 PM): the opening film (intro 3) then the dashboards' intros, cut on the
bar lines of his song (12-19: no pulse on the beat; soft light dissolves, a dive into the data, light trails), sized for his iPhone, data + design only (no accounts, no balances, no names of his accounts).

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
  h_<hub>.mp4            NEW 12-19: the Data hubs (renaissance/hubs/), which have no record mode, filmed in virtual time by
                         tools/films/rec_vt.js (the page's clock stepped 1/60 s a frame, so a slow software browser still films 60 fps):
                         node rec_vt.js 'renaissance/hubs/<hub>.html?oly-tier=full' h_<hub>.mp4 --secs 3.5 --from <s>
                         --hide '.hub-top,.hub-hint,.hub-sheet,.hub-tags,.hub-fallback,.thm-slot,.hub-scout' (the page's buttons and words off):
                         terrain --from 2, vol --from 1.5, brain --from 1 (saved as h_galaxy.mp4: research notes as stars, no names).
                         At most 2 at a time (3 browsers at once ran out of memory).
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
# Owner 12-18 PM: "Why does it repeat ... be more creative": EVERY SHOT ONCE, each with its own camera move (MOVES).
# Owner 12-19 ~01:05 ET: "the scene where it cuts to the data is kind of unsmooth, and I don't really like the beating it has. Like it's
# like a little bum, bum, bum constantly ... make everything smoother. The cuts between the data ports, add a few more slides, make
# everything a little cooler, add some effects" -> NO PULSE ON THE BEAT (no beat push, no beat glow, no beat colour split); every cut is
# a soft LIGHT DISSOLVE (the new shot's lights come through first, TRANS); into the data a slow DIVE through JARVIS's core; THREE NEW
# SLIDES = the Data hubs (h_terrain, h_vol, h_galaxy, filmed by tools/films/rec_vt.js); LIGHT TRAILS on the shots made of moving light.
SEGS = [
    (0.0,       FILM_END,  'i3',        0.0, 1.0),   # the opening film (his pick, untouched): the ONLY Olympus part
    (bar(2),    bar(3),    'j_link',    0.0, 0.75),  # JARVIS: the areas link up into one core (slowed: the core forms as we dive,
                                                     # and its greeting, typed in the clip's last 0.15 s, never shows)
    # THE DATA INTRO (the Data tab's reel + the Data hubs): each scene once
    (bar(3),    bar(4),    'd_pulse',   1.0, 1.0),   # the dive through the core into the NQ starburst (newest 24 h of 1-minute bars)
    (bar(4),    bt(4, 3),  'd_signals', 1.5, 1.0),   # the signal beams
    (bt(4, 3),  bt(5, 2),  'd_city',    2.0, 1.0),   # the last 20 sessions as a city
    (bt(5, 2),  bt(6, 1),  'h_terrain', 0.0, 1.0),   # NEW 12-19: Data hub 1, the last NQ sessions as a lit landscape
    (bt(6, 1),  bar(7),    'd_vortex',  1.2, 1.0),   # order flow: the vortex
    (bar(7),    bar(8),    't_summit',  0.5, 1.0),   # NQ's day as a line of light that rises into a mountain
    (bar(8),    bar(9),    't_canyon',  0.0, 1.0),   # THE LIFT (the song's drop): flying through the canyon of NQ and ES candles
    (bar(9),    bar(10),   'trading',   0.0, 1.0),   # NQ yesterday, every minute, closing into a ring
    (bar(10),   bt(10, 3), 'h_vol',     0.0, 1.0),   # NEW 12-19: Data hub 2, VIX and VXN as a storm in a glass globe
    (bt(10, 3), bt(11, 2), 'h_galaxy',  0.0, 1.0),   # NEW 12-19: Data hub 4, every research note as a star
    (bt(11, 2), bt(12, 1), 'd_globe',   0.0, 1.0),   # the globe of arcs, turning
    (bt(12, 1), END,       'j_orb',     0.0, 1.0),   # JARVIS's orb gathers (slow motion), to black on the last note
]
DROP = bar(8)
GLOW = np.array([150, 70, 255], np.float32)      # the cuts' glow: neon purple, never white (12-18 PM: no white flashes)
# how long each cut's light dissolve takes (s, the cut INTO that shot): the dive into the data the longest, the drop the shortest
TRANS = {'j_link': 0.55, 'd_pulse': 0.95, 't_canyon': 0.40, 'j_orb': 0.70}
TRANS_DEFAULT = 0.55
# light trails (12-19 "add some effects"): shots made of moving light keep a fading copy of their last frames (decay per frame)
TRAIL = {'d_signals': 0.80, 'd_vortex': 0.84, 't_canyon': 0.74, 'trading': 0.88, 'd_globe': 0.86, 'h_galaxy': 0.90}


def ease_out(x): return 1 - (1 - x) ** 3


class Clip:
    """one segment's frames, read in order from ffmpeg (trimmed, re-timed, cropped to the phone shape); past the clip's end the last
    frame is held (the dive keeps it moving)"""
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


def smooth(x): x = min(1.0, max(0.0, x)); return x * x * (3 - 2 * x)


# each shot's own camera move over its segment, p = 0 -> 1 (past 1 during the cut out of it: the move keeps going, no stop):
# (zoom, roll in degrees, shift x px, shift y px). place() raises the zoom so no empty corner ever shows.
def MOVES(name, p):
    m = smooth(p) + max(0.0, p - 1.0) * 0.6
    return {'j_link':    (1.0 + 0.08 * m, 0.0, 0.0, 0.0),                # push in on the network
            'd_pulse':   (1.0 + 0.12 * m, 0.0, 0.0, 0.0),                # push in on the starburst
            'd_signals': (1.08, -2.0 + 4.0 * m, 0.0, 0.0),               # a slow roll across the beams
            'd_city':    (1.07, 0.0, 0.0, 70.0 - 140.0 * m),             # crane up the towers
            'h_terrain': (1.06 + 0.07 * m, 0.0, 0.0, 40.0 - 80.0 * m),   # glide over the landscape
            'd_vortex':  (1.14 + 0.10 * m, 3.5 * m, 0.0, 0.0),           # spin into the vortex
            't_summit':  (1.0 + 0.05 * m, 0.0, 0.0, 0.0),
            't_canyon':  (1.0 + 0.04 * m, 0.0, 0.0, 0.0),
            'trading':   (1.06, -1.5 + 3.0 * m, 0.0, 0.0),               # the ring turns
            'h_vol':     (1.04 + 0.09 * m, 1.5 * m, 0.0, 0.0),           # drift in on the storm globe
            'h_galaxy':  (1.55 + 0.25 * m, -6.0 * m, 0.0, 0.0),          # fall into the galaxy, turning
            'd_globe':   (1.19 + 0.08 * m, 5.0 * m, 0.0, 0.0),           # the globe turns
            'j_orb':     (1.0 + 0.10 * m, 0.0, 0.0, 0.0)}.get(name, (1.0, 0.0, 0.0, 0.0))


# how each shot settles in after its cut (s = seconds since the cut): a small extra zoom easing to 0 (no blur, no whip: 12-19 smoother)
def ENTER(name, s):
    def k(d): return 1 - ease_out(min(1.0, s / d))
    if name == 'j_link':    return 0.10 * k(0.70)          # out of the opening film: a soft pull back
    if name == 'd_pulse':   return 0.0                      # the dive: the core zooms past, the starburst is already there
    if name == 't_canyon':  return 0.06 * k(0.50)          # the lift: a short settle, no shake
    return 0.04 * k(0.60)
GRADE = {'d_globe': 1.5, 'h_terrain': 1.4}            # the globe's arcs and the terrain's ridges are faint: lifted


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


def shot(img, t, i, trails, extra_zoom=0.0):
    """segment i's frame at song time t: its grade, its camera move + settle, an extra zoom (the dive), its light trail"""
    st, en, name = SEGS[i][0], SEGS[i][1], SEGS[i][2]
    if name == 'i3':
        return img                                      # the opening film stays as he picked it
    if name in GRADE:                                   # a dim shot lifted to sit with the others
        img = np.minimum(img.astype(np.float32) * GRADE[name], 255).astype(np.uint8)
    s = t - st
    z, rot, sx, sy = MOVES(name, s / max(1e-6, en - st))
    z *= (1 + ENTER(name, s)) * (1 + extra_zoom)
    out = place(img, z, rot, sx, sy)
    if name in TRAIL:                                   # light trails: the brightest of now and the fading last frames
        prev = trails.get(i)
        cur = out.astype(np.float32)
        tr = cur if prev is None else np.maximum(cur, prev * TRAIL[name])
        trails[i] = tr
        out = tr.astype(np.uint8)
    return out


def dissolve(a, b, w):
    """the light dissolve (12-19): the new shot's bright parts come through first, its dark parts last; w = 0 -> 1 eased"""
    fa, fb = a.astype(np.float32), b.astype(np.float32)
    lum = (fb[..., 0] * 0.30 + fb[..., 1] * 0.55 + fb[..., 2] * 0.15) / 255.0
    k = np.clip(w * 2.2 - 1.1 + lum * 1.1, 0.0, 1.0)
    k = (k * k * (3 - 2 * k))[..., None]
    return fa + (fb - fa) * k, lum


def frame_at(t, i, cur, prev, trails):
    """the finished frame: inside a cut the outgoing shot (still moving, zooming on) dissolves into the incoming one, with a soft neon
    purple glow on the bright parts only (dark stays black: no purple background); the last 0.9 s go to black"""
    name = SEGS[i][2]
    s = t - SEGS[i][0]
    d = TRANS.get(name, TRANS_DEFAULT)
    if prev is not None and s < d:
        w = smooth(s / d)
        dive = name == 'd_pulse'
        a = shot(prev, t, i - 1, trails, (1.6 if dive else 0.10) * w * w)
        b = shot(cur, t, i, trails)
        f, lum = dissolve(a, b, w)
        peak = 0.30 if dive else 0.26 if abs(SEGS[i][0] - DROP) < 1e-6 else 0.12
        g = peak * np.sin(np.pi * w) ** 2
        if g > 0.004:
            f += GLOW[None, None, :] * (g * lum)[..., None]
        out = np.clip(f, 0, 255).astype(np.uint8)
    else:
        out = shot(cur, t, i, trails)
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
    trails = {}
    seg_i, clip, out_clip = -1, None, None
    for n in range(n_total):
        t = n / FPS
        i = max(j for j, s in enumerate(SEGS) if s[0] <= t + 1e-9)
        if i != seg_i:
            if out_clip: out_clip.close()
            out_clip, seg_i = clip, i                   # the outgoing shot keeps playing through the cut
            st, en, name, frm, sp = SEGS[i]
            tail = TRANS.get(SEGS[i + 1][2], TRANS_DEFAULT) if i + 1 < len(SEGS) else 0.0
            clip = Clip(os.path.join(clips, name + '.mp4'), frm, sp, int(round((en - st + tail) * FPS)) + 2)
            trails.pop(i - 2, None)
        cur = clip.next()
        prev = None
        if out_clip is not None and t - SEGS[i][0] < TRANS.get(SEGS[i][2], TRANS_DEFAULT):
            prev = out_clip.next()
        elif out_clip is not None:
            out_clip.close(); out_clip = None; trails.pop(i - 1, None)
        enc.stdin.write(np.ascontiguousarray(frame_at(t, i, cur, prev, trails)).tobytes())
        if n % 300 == 0:
            print(f'frame {n}/{n_total}', flush=True)
    if out_clip: out_clip.close()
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
