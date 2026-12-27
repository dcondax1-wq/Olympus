import ctypes as C,subprocess,numpy as np,sys
subprocess.run('g++ -O3 -march=native -ffast-math -shared -fPIC -o /tmp/erode.so tools/films/ascent/erode.cpp',shell=True,check=True)
L=C.CDLL('/tmp/erode.so');n=4096
h=np.zeros((n,n),np.float32);L.mountain(h.ctypes.data_as(C.c_void_p),n,C.c_float(44.),C.c_float(6.4),C.c_uint32(23),9000000);np.save(sys.argv[1],h);print(h.min(),h.max(),np.unravel_index(h.argmax(),h.shape))
