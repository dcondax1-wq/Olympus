"""python mount.py OUT.npy   the Olympus summit he knows from his Home page: 2048 x 2048 heights (float32), 44 x 44 units, summit in the middle (making it 20 to 28 wide makes it steeper and wilder),
7.6 high, worn by a few million raindrops (same shape as in tools/films/ascent). load(): (heights, extent)"""
import ctypes as C, os, subprocess, sys
import numpy as np
EXT, PEAK, SEED, DROPS = 44.0, 6.4, 23, 2600000
def load(path='mount.npy'):
    if not os.path.exists(path):
        here = os.path.dirname(os.path.abspath(__file__)); src = here
        while not os.path.exists(src + '/tools/films/ascent/erode.cpp'): src = os.path.dirname(src)
        so = os.path.abspath(path) + '.so'; subprocess.run(['g++', '-O3', '-march=native', '-ffast-math', '-shared', '-fPIC', '-o', so, src + '/tools/films/ascent/erode.cpp'], check=True)
        L = C.CDLL(so); h = np.zeros((2048, 2048), np.float32); L.mountain(h.ctypes.data_as(C.c_void_p), 2048, C.c_float(EXT), C.c_float(PEAK), C.c_uint32(SEED), DROPS); np.save(path, h)
    return np.load(path), EXT
if __name__ == '__main__': h, e = load(sys.argv[1]); print(h.shape, h.min(), h.max(), np.unravel_index(h.argmax(), h.shape))
