"""One parameter list per world -> params.isph (#defines into one float block) and the Python side: they can never disagree."""
import ctypes as C, os
HERE = os.path.dirname(os.path.abspath(__file__)); NK = 160
W = {
 'street': [('ice', 3), ('warm', 3), ('haze', 3), ('dens', 1), ('amb', 1), ('moon', 1), ('hill', 1), ('bend', 1), ('bend2', 1), ('half', 1), ('nl', 1), ('glass', 1), ('lamp', 1), ('mist', 1), ('up', 1), ('phase', 1), ('cone', 1), ('streak', 1), ('wet', 1), ('cap', 1)],
 'pins': [('cell', 1), ('haze', 3), ('dens', 1), ('ice', 3), ('vio', 3), ('head', 3), ('headp', 1), ('env', 1), ('floorl', 1), ('swp', 1)],
 'gyro': [('ma', 54), ('mb', 54), ('rr', 6), ('lit', 6), ('ice', 3), ('vio', 3), ('corep', 1), ('env', 1), ('sweep', 1), ('orad', 1), ('envr', 1), ('loop', 1)],
 'dawn': [('sun', 3), ('sunp', 1), ('rot', 1), ('city', 1), ('scat', 3), ('ext', 3), ('hh', 1), ('stars', 1)],
 'week': [('px', 7), ('pz', 7), ('lev', 7), ('amp', 7), ('rad', 1), ('hc', 1), ('env', 1), ('swp', 1), ('gls', 1), ('ph', 2), ('phk', 1), ('rip', 1), ('haze', 1), ('only', 1)],
 'coin': [('a0', 1), ('a1', 1), ('tilt', 1), ('cy', 1), ('ice', 3), ('vio', 3), ('key', 1), ('strip', 1), ('rough', 1), ('relief', 1), ('neon', 1), ('sx', 1)],
}
def layout(n):
    o, d = 0, {}
    for k, c in W[n]: d[k] = (o, c); o += c
    assert o <= NK; return d
class Par(C.Structure):
    _fields_ = [(n, C.c_float * 3) for n in ('p0', 'r0', 'u0', 'f0', 'p1', 'r1', 'u1', 'f1')] + [(n, C.c_float) for n in ('tanx', 'tany', 'apert', 'focus', 'time')] + [('nx', C.c_int32), ('nz', C.c_int32), ('A', C.c_void_p), ('B', C.c_void_p), ('D', C.c_void_p), ('k', C.c_float * NK)]
if __name__ == '__main__':
    s = '#pragma once\nstruct Par {\n' + ''.join(f'  float {n}[3];\n' for n in ('p0', 'r0', 'u0', 'f0', 'p1', 'r1', 'u1', 'f1')) + ''.join(f'  float {n};\n' for n in ('tanx', 'tany', 'apert', 'focus', 'time'))
    s += f'  int nx;\n  int nz;\n  uniform float * uniform A;\n  uniform float * uniform B;\n  uniform float * uniform D;\n  float k[{NK}];\n}};\n'
    for n in W:
        s += f'#ifdef W_{n}\n' + ''.join((f'#define K_{k} (w.k[{o}])\n' if c == 1 else f'#define K_{k} (w.k+{o})\n' if c != 3 else f'#define K_{k} mk(w.k[{o}],w.k[{o+1}],w.k[{o+2}])\n') for k, (o, c) in layout(n).items()) + '#endif\n'
    open(os.path.join(HERE, 'params.isph'), 'w').write(s)
