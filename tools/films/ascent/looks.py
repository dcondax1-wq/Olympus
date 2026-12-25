"""the colour schemes: what the violet light, the ice light and white become"""
import ctypes as C, numpy as np, film as F
W3 = np.array([1., 1, 1])
LOOKS = {                                  # name: (violet -> , ice -> , white -> )
 'neon':    (F.VIO, F.ICE, W3),
 'ice':     ([.03, .30, 1.0], [.10, .74, 1.0], [.97, 1.0, 1.03]),
 'emerald': ([.02, .66, .33], [.04, .80, .92], [.97, 1.02, 1.01]),
 'crimson': ([1.0, .03, .15], [.60, .67, .84], [1.02, .98, 1.0]),
 'synth':   ([1.0, .06, .52], [.10, .34, 1.0], [1.02, .98, 1.02]),
 'chrome':  ([.34, .40, .52], [.66, .76, .92], [1.0, 1.0, 1.0]),
}
def matrix(n): A, B, K = (np.array(v, float) for v in LOOKS[n]); return (np.stack([A, B, K], 1) @ np.linalg.inv(np.stack([F.VIO, F.ICE, W3], 1))).astype(np.float32)
def grade(lg, n, t, hdr=False):            # lg: planes G,B,R (3,H,W) u16; t = scene time
    H, W = lg.shape[1:]; out = np.zeros((H, W, 3), np.uint16); h = np.zeros((H, W, 3), np.uint16) if hdr else None; M = np.ascontiguousarray(matrix(n)); f = C.c_float; lg = np.ascontiguousarray(lg)
    F.LP.grade(F.ptr(lg), W, H, F.ptr(M), f(F.fade_(t)), f(F.hk_(t)), f(.010), C.c_uint32(int(round(t * 60))), F.ptr(out), F.ptr(h) if hdr else None); return (out, h) if hdr else out
