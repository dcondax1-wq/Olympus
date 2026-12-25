"""render_slice.py k n [spp] [--push branch] : machine k of n renders its share of the 90 loop frames (coarse to fine, resumable)."""
import subprocess, sys, os, time
H=os.path.dirname(os.path.abspath(__file__)); os.chdir(H); N=90
pos=[a for a in sys.argv[1:] if a.isdigit()]; k,n=int(pos[0]),int(pos[1]); spp=pos[2] if len(pos)>2 else '16'
br=sys.argv[sys.argv.index('--push')+1] if '--push' in sys.argv else None
order=[]
for st in (45,15,5,1): order+=[i for i in range(0,N,st) if i not in order]
os.makedirs('frames_v2',exist_ok=True); done=0; mine=order[k::n]
def sh(*a): return subprocess.run(a,capture_output=True,text=True)
def push():
    sh('git','add','-f','frames_v2'); sh('git','commit','-qm',f'film loop frames, machine {k}')
    for w in (0,5,15,40):
        time.sleep(w); r=sh('git','push','-q','origin',f'HEAD:{br}')
        if r.returncode==0: return
    print('push failed',r.stderr[-300:],flush=True)
for i in mine:
    o=f'frames_v2/f{i:03d}.jpg'
    if os.path.exists(o): continue
    t=time.time(); x=f'/tmp/slice_{k}_{i}.exr'
    r=sh(sys.executable,'scene.py','--',x,'--w','804','--h','1748','--pct','100','--spp',spp,'--t',str(i/N))
    if not os.path.exists(x): print('FAILED',i,r.stderr[-800:],flush=True); continue
    sh(sys.executable,'-c',f"import sys;sys.path.insert(0,'.');import grade;from PIL import Image;Image.fromarray(grade.grade(grade.load('{x}')[0],grain=0)).save('{o}',quality=97,subsampling=0)")
    os.remove(x); done+=1; print(f'frame {i} {time.time()-t:.0f}s, {done} done of {len(mine)}',flush=True)
    if br and (done<=2 or done%4==0): push()
if br: push()
print('SLICE COMPLETE',flush=True)
