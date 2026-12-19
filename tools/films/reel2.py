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
  jarvis.mp4             the JARVIS reactor (design): renaissance/intros/jarvis-a.html?rec=1&on=more&reel=1&theme=dark
  trading.mp4            NQ yesterday, every minute, as one line of light: renaissance/intros/trading-c.html?rec=1&reel=1&theme=dark
  d_<scene>.mp4          THE DATA INTRO's scenes as the Data tab's reel shows them (no words, the picture filling the phone), at the
                         phone's own size: node rec.js 'renaissance/dataroom.html?rec=1&look=reel&flash=0&seg=99&order=<scene>&lead=1.2'
                         d_<scene>.mp4 --secs <s> --root ../web_public --size 402x874 --scale 2.68657
                         pulse 4.5 s, signals 6, vortex 4.5, city 6; d_signals2 = signals lead 7.5 --secs 2.8;
                         d_vslow = vortex lead 4.5 --speed 0.6 --secs 4.2.
                         MARKET SCENES ONLY: the ring, the confidence field, the feed, the trade tree, the tunnel and the brain show
                         account or bot names (or a bot's trades and P&L) in their panels, so they are not in this film.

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
# (start, end, clip, clip_from, speed): the clip plays from clip_from at `speed`
SEGS = [
    (0.0,      FILM_END, 'i3',        0.0, 1.0),   # the opening film (his pick, untouched): the ONLY Olympus part
    (bar(2),   bar(3),   'jarvis',    0.0, 1.0),   # the reactor boots
    # THE DATA INTRO (the Data tab's reel, cut on the beat)
    (bar(3),   bt(3, 2), 'd_pulse',   0.0, 1.0),   # the NQ starburst: the newest 24 h of 1-minute bars
    (bt(3, 2), bt(3, 4), 'd_signals', 0.0, 1.0),   # price levels as towers of light
    (bt(3, 4), bt(3, 6), 'd_vortex',  0.0, 1.0),   # order flow: the vortex
    (bt(3, 6), bar(5),   'd_city',    0.0, 1.0),   # the last 20 sessions as a city
    # up close, a bar each
    (bar(5),   bar(6),   'd_signals', 3.2, 1.0),
    (bar(6),   bar(7),   'd_vortex',  1.4, 1.0),
    (bar(7),   bar(8),   'd_pulse',   1.6, 1.0),   # the starburst, full
    (bar(8),   bar(10),  'trading',   0.0, 1.0),   # THE LIFT (the song gets louder here): NQ yesterday, every minute
    (bar(10),  bar(11),  'd_city',    3.0, 1.0),   # the city, flying in
    (bar(11),  bar(12),  'd_signals2', 0.0, 1.0),  # the towers again, later in their light
    (bar(12),  END,      'd_vslow',   0.0, 1.0),   # the vortex in slow motion, pushing in, to black on the last note
]
DROP = bar(8)
VIOLET = np.array([233, 221, 255], np.float32)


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


def fx(img, t, cut, rnd):
    """the pops: everything is a function of the song clock t (s); cut = this segment's start (a bar line or a beat) or None.
    12-18 PM: no glitch strips and no light sweep (they read as glitchy white bars); a cut on a beat inside the data reel pops lighter
    than a cut on a bar line; the last 0.9 s fades to black (Home then fades in under a black cover)"""
    if t < FILM_END:
        return img                                      # the opening film stays as he picked it
    beats_in = (t - B0) / BEAT
    since_beat = (beats_in - np.floor(beats_in)) * BEAT
    since_cut = t - cut if cut is not None else 9
    drop = abs(cut - DROP) < 1e-6 if cut is not None else False
    big = cut is not None and on_bar(cut)
    # zoom: a punch on the cut (bar 1.10 -> 1 in 0.42 s, the lift 1.16, a beat cut 1.06 in 0.3 s), a small pulse on every beat;
    # the last segment pushes in slowly
    z = 1.0
    pd = 0.42 if big else 0.30
    if since_cut < pd:
        z += (0.16 if drop else 0.10 if big else 0.06) * (1 - ease_out(since_cut / pd))
    elif since_beat < 0.22:
        z += 0.025 * (1 - ease_out(since_beat / 0.22))
    if cut is not None and abs(cut - bar(12)) < 1e-6:
        z *= 1 + 0.06 * min(1, since_cut / (END - bar(12)))
    # shake on the lift (decays in 0.45 s)
    sx = sy = 0.0
    if drop and since_cut < 0.45:
        k = (1 - since_cut / 0.45) ** 2
        sx, sy = rnd.uniform(-10, 10) * k, rnd.uniform(-10, 10) * k
    out = img
    if sx or sy:
        z = max(z, 1.02)                                # room for the shake inside the frame
    if z > 1.0005 or sx or sy:
        cw, ch = W / z, H / z
        x0 = min(max((W - cw) / 2 + sx, 0.0), W - cw)
        y0 = min(max((H - ch) / 2 + sy, 0.0), H - ch)
        out = np.asarray(Image.fromarray(img).resize((W, H), Image.BILINEAR, box=(x0, y0, x0 + cw, y0 + ch)))
    # chromatic split on the cut (bar 10 px -> 0 in 0.14 s, the lift 16, a beat cut 6 px in 0.1 s)
    cd = 0.14 if big else 0.10
    if since_cut < cd:
        s = int(round((16 if drop else 10 if big else 6) * (1 - since_cut / cd)))
        if s:
            out = out.copy()
            out[:, s:, 0] = out[:, :-s, 0].copy(); out[:, :-s, 2] = out[:, s:, 2].copy()
    # flash: violet-white on the cut (bar 0.6 -> 0 in 0.22 s, the lift 0.85, a beat cut 0.35 in 0.16 s), a soft lift on every beat
    a = 0.0
    fd = 0.22 if big else 0.16
    if since_cut < fd:
        a = (0.85 if drop else 0.6 if big else 0.35) * (1 - since_cut / fd) ** 1.6
    elif since_beat < 0.12:
        a = 0.05 * (1 - since_beat / 0.12)
    if a > 0.004:
        f = out.astype(np.float32)
        f += (VIOLET - f) * a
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
        cut = SEGS[i][0] if i > 0 else None
        enc.stdin.write(np.ascontiguousarray(fx(frame, t, cut, rnd)).tobytes())
        if n % 300 == 0:
            print(f'frame {n}/{n_total}', flush=True)
    clip.close(); enc.stdin.close(); enc.wait()
    # the phone copy: light denoise, crf 29, faststart (plays while it downloads), then his song as its sound track. 12-18 PM: crf 29, not 27:
    # the Data room scenes are dense (the city's points, the vortex lines); at 1:1 crops crf 29 looks the same as 27 on a phone and the
    # file is 25% lighter (about 15 MB with the song, not 20), so the first open after an update streams without a stall
    out = os.path.join(out_dir, 'olympus-intro.mp4')
    silent = os.path.join(clips, 'intro_silent.mp4')
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', master, '-vf', 'hqdn3d=1.2:1.2:4:4', '-c:v', 'libx264', '-preset', 'slow',
                    '-crf', '29', '-profile:v', 'high', '-level', '5.1', '-pix_fmt', 'yuv420p', '-g', '120', '-an', '-movflags', '+faststart', silent],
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
