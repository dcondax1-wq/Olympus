import json,sys,os,subprocess
from concurrent.futures import ThreadPoolExecutor
R='/tmp/claude-0/s/010631048909/scratchpad/ph'
def get(u):
    return subprocess.run(['curl','-sf','--retry','3','-A','asset-fetch/1.0',u],capture_output=True).stdout
def dl(u,p):
    if os.path.exists(p) and os.path.getsize(p): return
    os.makedirs(os.path.dirname(p),exist_ok=True)
    open(p,'wb').write(get(u))
def job(a):
    kind,n=a
    try:
        f=json.loads(get('https://api.polyhaven.com/files/'+n))
        L=[]
        if kind=='m':
            g=f['gltf']['1k']['gltf'];s=g['size']+sum(i['size'] for i in g['include'].values())
            if s>130e6: return n,'TOO BIG',s
            L.append((g['url'],f'{R}/m/{n}/{n}.gltf'))
            L+=[(i['url'],f'{R}/m/{n}/{k}') for k,i in g['include'].items()]
        elif kind=='t':
            s=0
            for k,o in (('Diffuse','diff'),('nor_gl','nor'),('Rough','rough')):
                if k in f:
                    x=f[k]['2k' if k=='Diffuse' else '1k']['jpg'];s+=x['size'];L.append((x['url'],f'{R}/t/{n}/{o}.jpg'))
        else:
            x=f['hdri']['2k']['hdr'];s=x['size'];L.append((x['url'],f'{R}/h/{n}.hdr'))
        for u,p in L: dl(u,p)
        return n,'ok',s
    except Exception as e: return n,'ERR',repr(e)
jobs=[(a.split(':')[0],x) for a in sys.argv[1:] for x in a.split(':')[1].split(',')]
with ThreadPoolExecutor(12) as ex:
    for r in ex.map(job,jobs):
        print(r[0],r[1],round(r[2]/1e6,1) if isinstance(r[2],(int,float)) else r[2],end=' | ')
