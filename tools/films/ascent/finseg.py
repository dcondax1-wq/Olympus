"""finseg.py name look first_piece last_piece out_prefix : grade a run of log pieces -> HEVC 10-bit HDR (_h.mp4) and H.264 (_s.mp4)"""
import subprocess, sys, os, numpy as np
import film as F, looks as L
N, look, a, b, out = sys.argv[1], sys.argv[2], int(sys.argv[3]), int(sys.argv[4]), sys.argv[5]; W, H, fps = 1206, 2622, 60
P = [l.split() for l in open(f'seg_{N}/list.txt') if l.strip()][a:b]
def enc(o, h):
    v = ['scale=out_color_matrix=bt2020:out_range=tv,format=yuv420p10le', '-c:v', 'libx265', '-preset', 'medium', '-crf', '23', '-tag:v', 'hvc1', '-x265-params', 'log-level=none:pools=1:frame-threads=1:open-gop=0:colorprim=bt2020:transfer=arib-std-b67:colormatrix=bt2020nc:aq-mode=3', '-color_primaries', 'bt2020', '-color_trc', 'arib-std-b67', '-colorspace', 'bt2020nc'] if h else ['scale=out_color_matrix=bt709:out_range=tv,format=yuv420p', '-c:v', 'libx264', '-preset', 'medium', '-crf', '26', '-aq-mode', '3', '-threads', '1', '-color_primaries', 'bt709', '-color_trc', 'bt709', '-colorspace', 'bt709']
    return subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb48le', '-s', f'{W}x{H}', '-r', str(fps), '-i', '-', '-vf', *v, '-video_track_timescale', '60000', o], stdin=subprocess.PIPE)
E = [enc(out + '_s.mp4', False), enc(out + '_h.mp4', True)]; size = W * H * 3 * 2
for f0, f1, path in P:
    d = subprocess.Popen(['ffmpeg', '-v', 'error', '-i', path, '-pix_fmt', 'yuv444p10le', '-f', 'rawvideo', '-'], stdout=subprocess.PIPE)
    for i in range(int(f0), int(f1)):
        r = L.grade(np.frombuffer(d.stdout.read(size), np.uint16).reshape(3, H, W), look, F.TAU(i / fps), hdr=True)
        for e, im in zip(E, r): e.stdin.write(im.tobytes())
    d.stdout.close(); d.wait()
for e in E: e.stdin.close()
sys.exit(max(e.wait() for e in E))
