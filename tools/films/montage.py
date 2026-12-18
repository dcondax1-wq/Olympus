"""The dashboard reel: every dashboard's intro back to back with music, 30 s, played on Home right after the opening film.

  python tools/films/montage.py                      # music made here (royalty-free, synthesized below), builds the film
  python tools/films/montage.py --music song.mp3     # the owner's own clip instead (trimmed / faded to 30 s)
  python tools/films/montage.py --music song.mp3 --music-from 42   # start the song at 0:42

Clips come from rec.js in film mode with ?reel=1 (no baked dates, greetings or PC status; nothing with balances):
  jarvis 4 s | planner 4 s | agency 4 s | money 2 s | data room 8 s | trading 6 s (slow motion) | logo 2 s (end of the opening film)
1080x2340 = an iPhone's own shape (19.5:9), so it fills the screen with nothing cut. Cuts land on the beat (120 BPM, a bar = 2 s). Output: tools/web_public/renaissance/assets/olympus-reel.mp4 (+ a poster webp).

Record the clips (from tools/films, NODE_PATH=/opt/node22/lib/node_modules; tools/web_public/money/truth.json must exist: copy the
published one, it is git-ignored; R="--root ../web_public --size 540x1170 --scale 2 --fps 60"; ~2-3 min each, run them side by side):
  node rec.js 'renaissance/intros/jarvis-a.html?rec=1&on=more&reel=1&theme=dark' $C/jarvis.mp4 $R --from 0.2 --secs 4
  node rec.js 'renaissance/intros/planner-b.html?rec=1&reel=1&theme=dark&at=2026-12-21T09:30:00' $C/planner.mp4 $R --secs 4
  node rec.js 'renaissance/intros/agency-a.html?rec=1&reel=1&theme=dark' $C/agency.mp4 $R --secs 4 --speed 0.72
  node rec.js 'renaissance/intros/money-a.html?rec=1&reel=1&theme=dark' $C/money.mp4 $R --from 1.35 --secs 2 --speed 0.7
  node rec.js 'renaissance/dataroom.html?rec=1' $C/data.mp4 $R --from 4.3 --secs 8
  node rec.js 'renaissance/intros/trading-c.html?rec=1&reel=1&theme=dark' $C/trading.mp4 $R --from 0.45 --secs 6 --speed 0.5
then: python tools/films/montage.py --clips $C [--music song.mp3]; bump REEL's ?v= in renaissance/home.html.
"""
import argparse, os, subprocess, sys, wave
import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
ASSETS = os.path.join(ROOT, 'tools', 'web_public', 'renaissance', 'assets')
SR, DUR = 48000, 30.0
N = int(SR * DUR)
CUTS = [0, 4, 8, 12, 14, 22, 28]          # jarvis, planner, agency, money, data, trading, logo
CLIPS = [('jarvis', 4), ('planner', 4), ('agency', 4), ('money', 2), ('data', 8), ('trading', 6)]


# ---------------------------------------------------------------------------------------------------------------- music
def _rng(seed):
    return np.random.default_rng(seed)


def lp(x, fc, order=2):
    """low-pass by FFT (zero phase), order = steepness"""
    X = np.fft.rfft(x, axis=0)
    f = np.fft.rfftfreq(x.shape[0], 1 / SR)
    H = 1 / np.sqrt(1 + (f / fc) ** (2 * order))
    return np.fft.irfft(X * (H[:, None] if x.ndim == 2 else H), n=x.shape[0], axis=0)


def hp(x, fc, order=2):
    X = np.fft.rfft(x, axis=0)
    f = np.fft.rfftfreq(x.shape[0], 1 / SR) + 1e-9
    H = 1 / np.sqrt(1 + (fc / f) ** (2 * order))
    return np.fft.irfft(X * (H[:, None] if x.ndim == 2 else H), n=x.shape[0], axis=0)


def saw(freq, t, harm=10):
    """band-limited saw (additive), soft top end"""
    out = np.zeros_like(t)
    for k in range(1, harm + 1):
        if freq * k > SR / 2.2:
            break
        out += np.sin(2 * np.pi * freq * k * t) / k * (0.92 ** k)
    return out


def place(buf, sig, at, gain=1.0, pan=0.0):
    """mix a mono or stereo signal into the stereo bus at `at` seconds; pan -1..1"""
    i = int(round(at * SR))
    if i >= N:
        return
    if sig.ndim == 1:
        l, r = np.cos((pan + 1) * np.pi / 4), np.sin((pan + 1) * np.pi / 4)
        sig = np.stack([sig * l * 1.414, sig * r * 1.414], axis=1)
    j = min(N, i + sig.shape[0])
    if i < 0:
        sig, i = sig[-i:], 0
    buf[i:j] += sig[: j - i] * gain


def env(n, a, d, sus=None):
    """attack a s, exp decay d s (or hold `sus` s then release d)"""
    t = np.arange(n) / SR
    e = np.minimum(1, t / max(a, 1e-4))
    if sus is None:
        return e * np.exp(-np.maximum(0, t - a) / d)
    rel = np.clip((t - a - sus) / d, 0, 1)
    return e * (1 - rel) ** 2


def kick(g=1.0):
    n = int(0.6 * SR); t = np.arange(n) / SR
    f = 44 + 120 * np.exp(-t / 0.028)
    ph = 2 * np.pi * np.cumsum(f) / SR
    body = np.sin(ph) * np.exp(-t / 0.30)
    click = hp(_rng(1).standard_normal(n), 3000) * np.exp(-t / 0.004) * 0.25
    return np.tanh(1.6 * (body + click)) * g


def snare(seed=2, g=1.0, dec=0.16):
    n = int(0.5 * SR); t = np.arange(n) / SR
    nz = hp(lp(_rng(seed).standard_normal(n), 7000), 900) * np.exp(-t / dec)
    tone = np.sin(2 * np.pi * 185 * t) * np.exp(-t / 0.07) * 0.6
    return (nz * 0.8 + tone) * g


def hat(seed=3, dec=0.03, g=1.0):
    n = int(max(0.25, dec * 6) * SR); t = np.arange(n) / SR
    return hp(_rng(seed).standard_normal(n), 7500, 3) * np.exp(-t / dec) * g


def tick(g=1.0):
    """the planner's clock tick"""
    n = int(0.05 * SR); t = np.arange(n) / SR
    return (np.sin(2 * np.pi * 3200 * t) * 0.6 + np.sin(2 * np.pi * 5100 * t) * 0.3) * np.exp(-t / 0.006) * g


def impact(size=1.0, seed=5):
    n = int(2.6 * SR); t = np.arange(n) / SR
    f = 32 + 60 * np.exp(-t / 0.12)
    sub = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t / (0.9 * size))
    crash = lp(hp(_rng(seed).standard_normal(n), 1500), 9000) * np.exp(-t / (0.55 * size)) * 0.35
    return np.tanh(1.3 * (sub + crash)) * size


def swell(length=0.7, seed=6):
    """reversed cymbal into a hit"""
    n = int(length * SR); t = np.arange(n) / SR
    nz = lp(hp(_rng(seed).standard_normal(n), 2000), 10000)
    return nz * (t / length) ** 3 * 0.5


CHORDS = {  # A minor: Am, F, C, G
    'Am': [110.0, 164.81, 220.0, 261.63, 329.63], 'F': [87.31, 130.81, 174.61, 220.0, 261.63],
    'C': [130.81, 196.0, 261.63, 329.63, 392.0], 'G': [98.0, 146.83, 196.0, 246.94, 293.66]}
ROOTS = {'Am': 55.0, 'F': 43.65, 'C': 65.41, 'G': 49.0}
PROG = ['Am', 'F', 'C', 'G'] * 4


def pad_chord(name, length, bright=1.0):
    n = int((length + 0.9) * SR); t = np.arange(n) / SR
    out = np.zeros((n, 2))
    for k, f in enumerate(CHORDS[name]):
        for ch, det in ((0, -1), (1, 1)):
            for cents in (0, 7 * det, -5 * det):
                out[:, ch] += saw(f * 2 ** (cents / 1200), t + 0.013 * k, 7)
    out *= env(n, 0.35, 0.8, sus=length - 0.35)[:, None]
    return lp(out, 1400 * bright, 2) * 0.05


def pluck(f, g=1.0):
    n = int(0.45 * SR); t = np.arange(n) / SR
    s = saw(f, t, 9) * np.exp(-t / 0.13)
    return lp(s, 3500) * g


def reverb(x, secs=2.2, seed=9):
    n = int(secs * SR); t = np.arange(n) / SR
    ir = _rng(seed).standard_normal((n, 2)) * np.exp(-t / (secs / 5.5))[:, None]
    ir = lp(ir, 6000)
    ir[: int(0.02 * SR)] = 0      # pre-delay
    ir /= np.sqrt((ir ** 2).sum(axis=0))
    m = x.shape[0] + n
    size = 1 << (m - 1).bit_length()
    y = np.fft.irfft(np.fft.rfft(x, size, axis=0) * np.fft.rfft(ir, size, axis=0), size, axis=0)[: x.shape[0]]
    return y


def make_music(path):
    bus = np.zeros((N, 2)); verb = np.zeros((N, 2))
    duck = np.ones(N)
    rng = _rng(42)

    # pad: one chord per bar, brighter as it builds; the trading finale holds bigger chords
    for b in range(15):
        at = b * 2.0
        name = PROG[b]
        bright = 0.7 if at < 8 else 1.0 if at < 14 else 1.3 if at < 22 else 1.6
        gain = 0.55 if at < 4 else 0.8 if at < 14 else 1.0
        sig = pad_chord(name, 2.0 if at < 28 else 1.8, bright)
        if at == 0:
            sig *= np.minimum(1, np.arange(sig.shape[0]) / (0.6 * SR))[:, None]
        place(bus, sig, at, gain); place(verb, sig, at, gain * 0.35)

    def k(at, g=1.0):
        place(bus, kick(g), at, 0.9)
        i = int(at * SR); n = min(N - i, int(0.3 * SR))
        if n > 0:
            duck[i:i + n] = np.minimum(duck[i:i + n], 1 - 0.55 * g * np.exp(-np.arange(n) / (0.09 * SR)))

    # drums
    for i in range(8):                           # planner: kicks on 1 and 3, the clock ticks on 8ths
        at = 4 + i * 0.5
        if i % 2 == 0:
            k(at, 0.6)
    for i in range(32):
        place(bus, tick(0.9 if i % 2 == 0 else 0.5), 4 + i * 0.125, 0.22 if i % 4 == 0 else 0.12, pan=0.3 if i % 2 else -0.3)
    for i in range(12):                          # agency + money: four on the floor
        k(8 + i * 0.5, 0.85)
    for i in range(24):
        place(bus, hat(10 + i, 0.025), 8 + i * 0.25, 0.10 if i % 2 else 0.16, pan=0.25)
    for at in (12.5, 13.5):
        s = snare(20, 1.0); place(bus, s, at, 0.55); place(verb, s, at, 0.4)
    for i in range(12):                          # the data drop: full beat
        k(14 + i * 0.5, 1.0)
    for i in range(48):
        place(bus, hat(40 + i, 0.022 if i % 2 else 0.04), 14 + i * 0.125, 0.09 if i % 2 else 0.14, pan=0.3 if i % 4 < 2 else -0.3)
    for b in range(3):
        for at in (14.5 + b * 2, 15.5 + b * 2):
            s = snare(60 + b, 1.0); place(bus, s, at, 0.6); place(verb, s, at, 0.45)
    for i in range(4):                           # bar 21-22: kicks then a snare roll into the finale
        k(20 + i * 0.5, 0.9)
    for i in range(16):
        at = 21 + i * 0.0625
        s = snare(80 + i, 0.25 + 0.75 * (i / 15) ** 1.5, 0.08); place(bus, s, at, 0.5); place(verb, s, at, 0.3)
    for b in range(3):                           # trading finale: half-time, huge space
        for at, g in ((22 + b * 2, 1.0), (22.75 + b * 2, 0.75)):
            k(at, g)
        s = snare(90 + b, 1.0, 0.25); place(bus, s, 23 + b * 2, 0.7); place(verb, s, 23 + b * 2, 0.8)
        for i in range(4):
            place(bus, hat(100 + b * 4 + i, 0.11), 22 + b * 2 + i * 0.5 + 0.25, 0.08, pan=-0.2)

    # bass: offbeat pumps from 8 s, 16ths in the drop, long subs in the finale
    bassbus = np.zeros((N, 2))
    for b in range(4, 11):
        root = ROOTS[PROG[b]]
        step = 0.5 if b < 7 else 0.125
        n = int(round(2.0 / step))
        for i in range(n):
            at = b * 2 + i * step + (0.25 if step == 0.5 else 0)
            if b >= 7 and i % 4 == 0:
                continue                         # leave room for the kick
            L = int(0.22 * SR); t = np.arange(L) / SR
            s = (np.sin(2 * np.pi * root * t) + 0.35 * np.sin(2 * np.pi * root * 2 * t) + 0.12 * saw(root * 2, t, 6))
            s *= np.exp(-t / (0.16 if step == 0.5 else 0.07))
            place(bassbus, np.tanh(1.5 * s), at, 0.42)
    for b in range(11, 14):
        root = ROOTS[PROG[b]]
        L = int(2.2 * SR); t = np.arange(L) / SR
        s = np.sin(2 * np.pi * root * t) + 0.3 * np.sin(2 * np.pi * root * 2 * t)
        s *= env(L, 0.02, 0.4, sus=1.7)
        place(bassbus, np.tanh(1.4 * s), b * 2, 0.5)
    bus += bassbus

    # arp in the data section (16ths, ping-pong echo)
    arpbus = np.zeros((N, 2))
    for b in range(7, 11):
        notes = [f * 2 for f in CHORDS[PROG[b]][1:]] + [CHORDS[PROG[b]][2] * 4]
        for i in range(16):
            at = b * 2 + i * 0.125
            f = notes[(i * 3) % len(notes)]
            p = pluck(f, 1.0)
            place(arpbus, p, at, 0.10, pan=-0.35)
            place(arpbus, p, at + 0.375, 0.05, pan=0.45)
            place(arpbus, p, at + 0.75, 0.025, pan=-0.45)
    bus += arpbus; verb += arpbus * 0.5

    # riser into the finale (18-22): noise band climbing + a rising tone, cut dead at 22
    L = int(4.0 * SR); t = np.arange(L) / SR
    nz = rng.standard_normal(L); out = np.zeros(L); blk = int(0.05 * SR); win = np.hanning(2 * blk)
    for s0 in range(0, L - 2 * blk, blk):
        c = 300 * (8000 / 300) ** (s0 / L)
        seg = hp(lp(nz[s0:s0 + 2 * blk], c * 1.6), c * 0.6) * win
        out[s0:s0 + 2 * blk] += seg
    tone = np.sin(2 * np.pi * np.cumsum(180 * (4.5 ** (t / 4.0))) / SR) * 0.25
    riser = (out * 0.6 + tone) * (t / 4.0) ** 2.2
    place(bus, riser, 18.0, 0.55); place(verb, riser, 18.0, 0.3)

    # hits on every cut; the drop (14) and the finale (22) get a reversed swell before them
    for at, size in ((0, 0.55), (4, 0.6), (8, 0.7), (12, 0.75), (14, 1.0), (22, 1.25), (28, 1.0)):
        h = impact(size, int(at) + 7)
        place(bus, h, at, 0.75); place(verb, h, at, 0.55)
        if at in (14, 28):
            sw = swell(0.8, int(at)); place(bus, sw, at - 0.8, 0.5); place(verb, sw, at - 0.8, 0.3)
    # lightning crackle over the trading ring
    for i in range(14):
        at = 22.2 + rng.uniform(0, 5.4)
        L = int(rng.uniform(0.02, 0.08) * SR); t = np.arange(L) / SR
        c = hp(rng.standard_normal(L), 2500) * np.exp(-t / 0.015)
        place(bus, c, at, 0.10, pan=rng.uniform(-0.7, 0.7)); place(verb, c, at, 0.12)

    # the last chord rings out under the logo (28-30)
    lastc = pad_chord('Am', 1.8, 1.2)
    place(bus, lastc, 28.0, 0.9); place(verb, lastc, 28.0, 0.6)

    bus[:, 0] *= duck; bus[:, 1] *= duck
    mix = bus + reverb(verb) * 0.9
    mix = hp(mix, 28)                               # no rumble below hearing
    mix = np.tanh(1.15 * mix / (np.abs(mix).max() + 1e-9)) / np.tanh(1.15)
    t = np.arange(N) / SR
    fade = np.clip((DUR - t) / 1.4, 0, 1) ** 1.5        # ring out over the last 1.4 s
    mix *= fade[:, None]
    mix *= np.minimum(1, t / 0.02)[:, None]
    mix = mix / (np.abs(mix).max() + 1e-9) * 0.89
    pcm = (mix * 32767).astype('<i2')
    with wave.open(path, 'wb') as w:
        w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes(pcm.tobytes())


# ---------------------------------------------------------------------------------------------------------------- film
def run(cmd):
    print('$', ' '.join(cmd[:6]), '...' if len(cmd) > 6 else '')
    subprocess.run(cmd, check=True)


def build(clips_dir, music, music_from, out):
    for name, secs in CLIPS:
        p = os.path.join(clips_dir, name + '.mp4')
        if not os.path.exists(p):
            sys.exit(f'missing clip {p} (record it with rec.js, see the header)')
    cascade = os.path.join(ASSETS, 'olympus-cascade.mp4')
    wav = os.path.join(clips_dir, 'music.wav')
    if music:
        run(['ffmpeg', '-v', 'error', '-y', '-ss', str(music_from), '-i', music, '-t', str(DUR), '-ac', '2', '-ar', str(SR),
             '-af', f'afade=t=in:d=0.05,afade=t=out:st={DUR - 1.6}:d=1.6,loudnorm=I=-14:TP=-1.2:LRA=11', wav])
    else:
        make_music(wav)
        tmp = wav + '.norm.wav'
        run(['ffmpeg', '-v', 'error', '-y', '-i', wav, '-af', 'loudnorm=I=-14:TP=-1.2:LRA=11', '-ar', str(SR), tmp])
        os.replace(tmp, wav)
    ins, parts = [], []
    for i, (name, secs) in enumerate(CLIPS):
        ins += ['-i', os.path.join(clips_dir, name + '.mp4')]
        parts.append(f'[{i}:v]trim=0:{secs},setpts=PTS-STARTPTS,fps=60,scale=1080:2340:flags=lanczos,setsar=1,format=yuv420p[v{i}]')
    k = len(CLIPS)
    ins += ['-ss', '5.0', '-t', '2.0', '-i', cascade]           # the logo: the opening film's last 2 s, faded up from black
    parts.append(f'[{k}:v]setpts=PTS-STARTPTS,fps=60,scale=1080:1920,pad=1080:2340:0:210:black,setsar=1,format=yuv420p,fade=t=in:st=0:d=0.45[v{k}]')
    ins += ['-i', wav]
    cat = ''.join(f'[v{i}]' for i in range(k + 1)) + f'concat=n={k + 1}:v=1:a=0[cat]'
    # a soft flash on the two drops (14 s, 22 s)
    flash = ('[cat]split[base][fl];[fl]geq=lum=255:cb=128:cr=140,format=yuv420p[white];'
             "[base][white]blend=all_expr='A*(1-F)+B*F':shortest=1[vid]").replace(
        'F', "(if(between(T,14,14.22),0.32*(1-(T-14)/0.22),0)+if(between(T,22,22.28),0.42*(1-(T-22)/0.28),0))")
    graph = ';'.join(parts + [cat, flash])
    master = os.path.join(clips_dir, 'reel_master.mp4')
    run(['ffmpeg', '-v', 'error', '-y', *ins, '-filter_complex', graph, '-map', '[vid]', '-map', f'{k + 1}:a',
         '-c:v', 'libx264', '-preset', 'medium', '-crf', '15', '-pix_fmt', 'yuv420p', '-c:a', 'pcm_s16le', '-t', str(DUR), master])
    # phone copy: light denoise, crf 27, AAC; faststart so it plays while it downloads
    run(['ffmpeg', '-v', 'error', '-y', '-i', master, '-vf', 'hqdn3d=1.2:1.2:4:4', '-c:v', 'libx264', '-preset', 'slow', '-crf', '28',
         '-profile:v', 'high', '-level', '4.2', '-pix_fmt', 'yuv420p', '-g', '120', '-c:a', 'aac', '-b:a', '160k', '-ar', str(SR),
         '-movflags', '+faststart', out])
    poster = os.path.splitext(out)[0] + '-poster.webp'
    run(['ffmpeg', '-v', 'error', '-y', '-ss', '1.6', '-i', master, '-frames:v', '1', '-vf', 'scale=540:1170', '-q:v', '72', poster])
    print(out, os.path.getsize(out) // 1024, 'KB;', poster, os.path.getsize(poster) // 1024, 'KB')


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('--clips', default=os.environ.get('REEL_CLIPS', 'reel_clips'))
    ap.add_argument('--music', default=None, help="the owner's song (mp3/m4a/wav); default: the synthesized track")
    ap.add_argument('--music-from', type=float, default=0.0)
    ap.add_argument('--music-only', default=None, help='just write the synthesized track to this wav')
    ap.add_argument('--out', default=os.path.join(ASSETS, 'olympus-reel.mp4'))
    a = ap.parse_args()
    if a.music_only:
        make_music(a.music_only); print(a.music_only)
    else:
        build(a.clips, a.music, a.music_from, a.out)
