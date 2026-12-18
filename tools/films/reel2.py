"""THE APP-OPEN INTRO, one film (owner 12-18 14:12 ET): the opening film (intro 3) then the reel, cut and 'popped' on the beat of
his song, sized for his iPhone, data + design only (no accounts, no balances, no names of his accounts).

  "I'm gonna give you the song to have with it slowly fading in ... don't have any of my accounts through it, it just be data or
   design ... faded in and out sounding cool with the intro when I first click the app all the way through the end of the
   animations. Add more effects / animation, pops to it." + "the sizing is wrong".

Output (all in tools/web_public/renaissance/assets):
  olympus-intro.mp4        36.5 s of picture, 1080 x 2348 (= iPhone 16 Pro 402 x 874 x 2.687: fills his screen with nothing cut), 60 fps,
                           WITH HIS SONG AS ITS OWN SOUND TRACK (owner 12-18 ~16:00 ET "I don't hear the sound": a video's own sound
                           plays on an iPhone even on silent, is in step with the picture by itself, and one touch turns it on):
                           AAC 192k, 40 s (the last picture holds while the song's own fade-out ends), a 3 s soft fade-in added.
                           add_song() makes it from the silent picture; --song-only <silent.mp4> redoes only that step.
  olympus-cascade.mp4      the opening film alone (7 s, same size; the classic Home's film)
  olympus-cascade-anim.webp the same film as an animated image (when the phone refuses video, e.g. Low Power Mode)

The song (his TikTok pick, from his screen recording; tools/films/song_cut.sh) runs 92.3 BPM: a beat = 0.6499 s, the first beat at
0.025 s, the bar's kick on beat 3 of the grid (bars at 1.325 + 2.5996 k s). The intro's clock IS the song's clock (0 s = the film's
first frame), so every cut lands on a bar line and every pop on a beat.

Clips (record with tools/films/rec.js, see make_clips() below; ~4 min each at this size, run three at a time):
  i3.mp4 i1.mp4 i2.mp4   the NQ films (real NQ1! bars) at ?h=2352
  jarvis.mp4             the JARVIS reactor (design)
  data.mp4               the data room: Signals towers + Order flow (market data; it stops before 'The ring', which lists bot lines)
  trading.mp4            NQ yesterday, every minute, as one line of light (slow motion)

  python tools/films/reel2.py --clips <dir>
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
# (start, end, clip, clip_from, speed): the clip plays from clip_from at `speed`
SEGS = [
    (0.0,     FILM_END, 'i3',      0.0, 1.0),     # the opening film (his pick, untouched)
    (bar(2),  bar(3),   'jarvis',  0.0, 1.0),     # the reactor boots
    (bar(3),  bar(4),   'i1',      0.8, 1.0),     # the signal ring (the last 600 NQ closes)
    (bar(4),  bar(5),   'data',    0.0, 1.0),     # price levels as towers of light
    (bar(5),  bar(6),   'data',    2.6, 1.0),     # order flow: the vortex
    (bar(6),  bar(7),   'i2',      0.8, 1.0),     # price terrain: 48 sessions
    (bar(7),  bar(8),   'i1',      3.4, 1.0),     # the ring folds into one line
    (bar(8),  bar(10),  'trading', 0.0, 1.0),     # THE LIFT (the song gets louder here): NQ yesterday, every minute
    (bar(10), bar(11),  'i2',      3.4, 1.0),     # the gold ridge (the latest session)
    (bar(11), bar(12),  'i3',      0.8, 1.0),     # the network lights up again
    (bar(12), END,      'i3',      4.4, 0.62),    # the gold core and OLYMPUS, slowed down to the last note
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


def fx(img, t, cut, rnd):
    """the pops: everything is a function of the song clock t (s); cut = this segment's start (a bar line) or None"""
    if t < FILM_END:
        return img                                      # the opening film stays as he picked it
    beats_in = (t - B0) / BEAT
    since_beat = (beats_in - np.floor(beats_in)) * BEAT
    since_cut = t - cut if cut is not None else 9
    drop = abs(cut - DROP) < 1e-6 if cut is not None else False
    # zoom: a punch on the cut (1.14 -> 1, 0.42 s), a small pulse on every beat; the last segment pushes in slowly
    z = 1.0
    if since_cut < 0.42:
        z += (0.20 if drop else 0.12) * (1 - ease_out(since_cut / 0.42))
    elif since_beat < 0.22:
        z += 0.03 * (1 - ease_out(since_beat / 0.22))
    if cut is not None and abs(cut - bar(12)) < 1e-6:
        z *= 1 + 0.05 * min(1, since_cut / (END - bar(12)))
    # shake on the drop (decays in 0.5 s)
    sx = sy = 0.0
    if drop and since_cut < 0.5:
        k = (1 - since_cut / 0.5) ** 2
        sx, sy = rnd.uniform(-14, 14) * k, rnd.uniform(-14, 14) * k
    out = img
    if sx or sy:
        z = max(z, 1.03)                                # room for the shake inside the frame
    if z > 1.0005 or sx or sy:
        cw, ch = W / z, H / z
        x0 = min(max((W - cw) / 2 + sx, 0.0), W - cw)
        y0 = min(max((H - ch) / 2 + sy, 0.0), H - ch)
        out = np.asarray(Image.fromarray(img).resize((W, H), Image.BILINEAR, box=(x0, y0, x0 + cw, y0 + ch)))
    # chromatic split on the cut (16 px -> 0 in 0.16 s; 26 px on the drop)
    if since_cut < 0.16:
        s = int(round((26 if drop else 16) * (1 - since_cut / 0.16)))
        if s:
            out = out.copy()
            out[:, s:, 0] = out[:, :-s, 0].copy(); out[:, :-s, 2] = out[:, s:, 2].copy()
    # glitch bands: 3 frames at the cut
    if since_cut < 3 / FPS:
        out = out.copy() if out is img else out
        for _ in range(7):
            y = rnd.integers(0, H - 90); h = rnd.integers(12, 90); dx = int(rnd.integers(-70, 70))
            out[y:y + h] = np.roll(out[y:y + h], dx, axis=1)
    # flash: violet-white on the cut (0.7 -> 0 in 0.22 s; 0.95 on the drop), a soft lift on every beat
    a = 0.0
    if since_cut < 0.22:
        a = (0.95 if drop else 0.7) * (1 - since_cut / 0.22) ** 1.6
    elif since_beat < 0.12:
        a = 0.07 * (1 - since_beat / 0.12)
    if a > 0.004:
        f = out.astype(np.float32)
        f += (VIOLET - f) * a
        out = f.astype(np.uint8)
    # a light sweep across the frame on some cuts (a bright diagonal band, 0.5 s)
    if cut is not None and since_cut < 0.5 and any(abs(cut - bar(k)) < 1e-6 for k in (4, 7, 10, 12)):
        p = since_cut / 0.5
        yy, xx = np.ogrid[0:H:4, 0:W:4]
        d = (xx * 0.9 + yy * 0.45) / (W * 0.9 + H * 0.45) - (p * 1.4 - 0.2)
        band = np.exp(-(d / 0.035) ** 2) * 0.55 * (1 - p)
        band = np.repeat(np.repeat(band, 4, 0), 4, 1)[:H, :W, None]
        f = out.astype(np.float32)
        f += (255 - f) * band
        out = f.astype(np.uint8)
    return out


SONG = os.path.join(ASSETS, 'olympus-song.m4a')   # his song (40 s, tools/films/song_cut.sh): the source of the film's sound track


def add_song(silent, out):
    """the film + his song as ONE file: the picture copied as it is, the song from 0 s (the film's clock is the song's clock), a 3 s
    soft fade-in on top of its own start, its own fade-out at 37-40 s kept (the last picture holds), AAC 192k, moov first"""
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', silent, '-i', SONG, '-map', '0:v:0', '-map', '1:a:0', '-c:v', 'copy',
                    '-af', 'afade=t=in:st=0:d=3:curve=hsin', '-c:a', 'aac', '-b:a', '192k', '-ar', '44100', '-ac', '2',
                    '-movflags', '+faststart', out], check=True)


def build(clips, out_dir, keep_master):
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
    # the phone copy: light denoise, crf 27, faststart (plays while it downloads), then his song as its sound track
    out = os.path.join(out_dir, 'olympus-intro.mp4')
    silent = os.path.join(clips, 'intro_silent.mp4')
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', master, '-vf', 'hqdn3d=1.2:1.2:4:4', '-c:v', 'libx264', '-preset', 'slow',
                    '-crf', '27', '-profile:v', 'high', '-level', '5.1', '-pix_fmt', 'yuv420p', '-g', '120', '-an', '-movflags', '+faststart', silent],
                   check=True)
    add_song(silent, out)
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
    ap.add_argument('--song-only', metavar='SILENT_MP4', help='only put his song on an already built silent film')
    a = ap.parse_args()
    if a.song_only:
        add_song(a.song_only, os.path.join(a.out, 'olympus-intro.mp4'))
    elif a.clips:
        build(a.clips, a.out, a.keep_master)
    else:
        ap.error('--clips or --song-only')
