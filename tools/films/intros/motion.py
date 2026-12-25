"""motion.py clip.mkv: brightness and change frame by frame; prints the frames that jump against their neighbours"""
import subprocess, sys, numpy as np
for p in sys.argv[1:]:
    r = subprocess.run(['ffmpeg', '-v', 'error', '-i', p, '-vf', 'scale=108:234,format=gray', '-f', 'rawvideo', '-'], capture_output=True).stdout; a = np.frombuffer(r, np.uint8).reshape(-1, 234, 108).astype(float); d = np.abs(np.diff(a, axis=0)).mean((1, 2)); m = np.array([np.median(np.r_[d[max(0, i - 3):i], d[i + 1:i + 4]]) for i in range(len(d))]); j = [(i + 1, round(d[i], 1), round(m[i], 1)) for i in range(len(d)) if d[i] > 1.5 * m[i] + .5]
    print(p.split('/')[-1], len(a), 'frames; mean', a.mean((1, 2))[::max(1, len(a) // 12)].round(0).astype(int).tolist(), 'peak change', d.max().round(1), 'at', int(d.argmax()) + 1, 'jumps', j, 'edge max last', a[-1].max())
