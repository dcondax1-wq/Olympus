"""Build assets.npz (body, brain, nerve threads) from the CC0 MakeHuman base mesh and the fsaverage5 brain.
usage: python prep_assets.py <makehuman/data dir> <fsaverage5 dir>"""
import sys, os, numpy as np, nibabel as nib
from scipy.spatial import cKDTree
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import dijkstra
D, B = sys.argv[1:3]
here = os.path.dirname(os.path.abspath(__file__))
V=[]; F=[]; g=''
for l in open(D+'/3dobjs/base.obj'):
    if l.startswith('v '): V.append([float(a) for a in l.split()[1:4]])
    elif l.startswith('g '): g=l.split()[1]
    elif l.startswith('f ') and g=='body': F.append([int(a.split('/')[0])-1 for a in l.split()[1:]])
V=np.array(V)
def tgt(p,w):
    p=D+'/targets/'+p
    if not os.path.exists(p): print('missing',p); return
    for l in open(p):
        a=l.split()
        if len(a)==4 and a[0]!='#': V[int(a[0])]+=w*np.array([float(x) for x in a[1:]])
for s,w in (('male',.55),('female',.45)):
    for r in ('african','asian','caucasian'): tgt(f'macrodetails/{r}-{s}-young.target',w/3)
    tgt(f'macrodetails/universal-{s}-young-averagemuscle-averageweight.target',w)
for r in ('african','asian','caucasian'):
    for s in ('left','right'): tgt(f'expression/units/{r}/eye-{s}-closure.target',1/3)
V=np.stack([V[:,0],-V[:,2],V[:,1]],1)      # z up, face looks to -y
F=[f for f in F if V[f][:,2].min()>3.2 and abs(V[f][:,0]).max()<4.2]
u=np.unique(np.concatenate(F)); m=-np.ones(len(V),int); m[u]=np.arange(len(u))
V=V[u]; F=np.array([[*m[f],*( [m[f[-1]]] if len(f)==3 else [])] for f in F])
print('body',V.shape,F.shape,V.min(0),V.max(0))
hd=V[V[:,2]>V[:,2].max()-1.3]; print('cranium',hd.min(0),hd.max(0))
bv=[];bf=[];n=0
for s in ('left','right'):
    im=nib.load(f'{B}/pial_{s}.gii.gz'); v,f=[a.data for a in im.darrays[:2]]
    bv.append(v);bf.append(f+n);n+=len(v)
bv=np.concatenate(bv).astype(float);bf=np.concatenate(bf)
bv-= (bv.max(0)+bv.min(0))/2
bv=np.stack([-bv[:,0],-bv[:,1],bv[:,2]],1)/100   # mm -> dm, front to -y
print('brain',bv.min(0),bv.max(0))
np.savez_compressed(here+'/assets.npz',V=V.astype('f4'),F=F.astype('i4'),bv=bv.astype('f4'),bf=bf.astype('i4'))
