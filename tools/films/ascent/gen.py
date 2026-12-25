"""One field list -> params.isph (the ISPC struct) and the ctypes class: they can never disagree."""
import ctypes as C, os
F='f';I='i';P='p';PI_='q'
WORLD=[('p0',F,3),('r0',F,3),('u0',F,3),('f0',F,3),('p1',F,3),('r1',F,3),('u1',F,3),('f1',F,3),('tanx',F,1),('tany',F,1),('apert',F,1),('focus',F,1),
 ('nx',I,1),('nz',I,1),('cx',F,1),('cz',F,1),('x0',F,1),('z0',F,1),('ymax',F,1),
 ('ylo',P,1),('yhi',P,1),('wlo',P,1),('whi',P,1),('lum',P,1),('hue',P,1),('hw',P,1),('ripa',P,1),('ript',P,1),
 ('time',F,1),('rt',F,1),('ramp',F,1),('ramp2',F,1),('rt2',F,1),('rx2',F,1),('rz2',F,1),('micro',F,1),('rough',F,1),
 ('s0',F,3),('s1',F,3),('scol',F,3),('spow',F,1),('sair',F,1),
 ('oon',I,1),('oc',F,3),('orad',F,1),('odisp',F,1),('ospike',F,1),('sp',P,1),('seam',P,1),('spn',I,1),('corona',F,1),('fbox',F,1),('ofreq',F,1),('ovein',F,1),('ocol',F,3),('opow',F,1),('oair',F,1),
 ('nring',I,1),('ring',P,1),('nsh',I,1),('sh',P,1),('shR',F,1),
 ('haze',F,3),('dens',F,1),('hglow',F,1),('hedge',F,1),('vio',F,3),('ice',F,3),('studio',F,1)]
TUN=[('p0',F,3),('r0',F,3),('u0',F,3),('f0',F,3),('tanx',F,1),('tany',F,1),('z',F,1),('dz',F,1),('bright',F,1),('bend',F,3),('core',F,1),('vio',F,3),('ice',F,3),('twist',F,1),('time',F,1)]
MT=[('p0',F,3),('r0',F,3),('u0',F,3),('f0',F,3),('p1',F,3),('r1',F,3),('u1',F,3),('f1',F,3),('tanx',F,1),('tany',F,1),
 ('hm',P,1),('hn',I,1),('hext',F,1),('hmax',F,1),('nt',P,1),('ntn',I,1),('time',F,1),('core',F,3),('ccol',F,3),('cpow',F,1),('scan',F,1),('scanw',F,1),('scanb',F,1),
 ('aur',F,1),('fogy',F,1),('fogd',F,1),('fogc',F,3),('vio',F,3),('ice',F,3),('teal',F,3),('star',F,1),('nring',I,1),('ring',P,1),('air',F,1),('moon',F,3),('moonp',F,1)]
def isph(name,L):
    s='struct %s {\n'%name
    for n,t,k in L:
        if t in 'pq': s+='  uniform %s * uniform %s;\n'%('float' if t=='p' else 'int',n)
        else: s+='  %s %s%s;\n'%({'f':'float','i':'int'}[t],n,'[%d]'%k if k>1 else '')
    return s+'};\n'
def ct(name,L):
    f=[]
    for n,t,k in L:
        b={'f':C.c_float,'i':C.c_int32,'p':C.c_void_p,'q':C.c_void_p}[t]
        f.append((n,b*k if k>1 else b))
    return type(name,(C.Structure,),{'_fields_':f})
if __name__=='__main__':
    open(os.path.join(os.path.dirname(os.path.abspath(__file__)),'params.isph'),'w').write('#pragma once\n'+isph('World',WORLD)+isph('Tun',TUN)+isph('Mt',MT))
