"""seg.py W H fps spp f0 f1 out.mkv [crf] [hdr.mkv] : frames f0..f1-1 (at fps) into near-lossless 10-bit clips (normal, and HLG for HDR screens)"""
import subprocess, sys
import film as F
W, H, fps, spp, a, b = map(int, sys.argv[1:7]); out = sys.argv[7]; q = sys.argv[8] if len(sys.argv) > 8 else '10'; hdr = sys.argv[9] if len(sys.argv) > 9 else None
def pipe(o, h):
    m, t, p = ('bt2020', 'arib-std-b67', 'bt2020') if h else ('bt709', 'bt709', 'bt709')
    return subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb48le', '-s', f'{W}x{H}', '-r', str(fps), '-i', '-', '-vf', f'scale=out_color_matrix={m}:out_range=tv,format=yuv420p10le', '-c:v', 'libx264', '-profile:v', 'high10', '-preset', 'veryfast', '-crf', q, '-threads', '1', '-color_primaries', p, '-color_trc', t, '-colorspace', 'bt2020nc' if h else 'bt709', o], stdin=subprocess.PIPE)
import os
if hdr: hdr_tmp = hdr + '.mkv'
P = [pipe(out, False)] + ([pipe(hdr_tmp, True)] if hdr else [])
for i in range(a, b):
    s = i / fps; r = F.shot(s, W, H, spp if F.TAU(s) < F.T_IN else max(4, spp * 3 // 4), sh=.55 / fps, hdr=bool(hdr))
    for p, im in zip(P, r if hdr else (r,)): p.stdin.write(im.tobytes())
for p in P: p.stdin.close()
rc = max(p.wait() for p in P)
if hdr and rc == 0: os.replace(hdr_tmp, hdr)
sys.exit(rc)
