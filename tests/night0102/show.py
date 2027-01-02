"""Reads what run.cjs wrote, one short line an answer, for a person to mark: python3 tests/night0102/show.py OUTDIR [M,T00]"""
import json,glob,sys
d=sys.argv[1]; want=sys.argv[2] if len(sys.argv)>2 else ''; n=0
for f in sorted(glob.glob(f'{d}/*.json')):
    if want and not f.split('/')[-1].startswith(tuple(want.split(','))): continue
    for r in json.load(open(f))['rows']:
        n+=1
        if 'failed' in r: print(r['id'],'FAILED',r['failed'][:150]); continue
        m=r.get('made'); c=[k for k in r.get('changed',{}) if not k.startswith(('jarvis.wit','jarvis.log','jarvis.turns','jarvis.draft','oly.journal','jarvis.meaning','jarvis.news','jarvis.engine','jarvis.told','jarvis.facts','jarvis.offered','jarvis.keyOffer','olympus.jobs.who'))]
        t=r.get('text',''); s=r.get('side','').replace(' || No voice here yet.',''); t=(s if s and len(s)>len(t) else t)
        print(f"{'  '*r['step']}{r['id']} [{r['say']}] <{r['gold'][:40]}> => {t.replace(' || '+r.get('text',''),'')[:330]}"+(f" MOVED {r['moved']}" if r['moved'] else '')+(f" DOOR {[x[:70] for x in r['doors'][:2]]}" if r['doors'] else '')+(f" B{r['buttons'][1:5]}" if len(r.get('buttons',[]))>1 else '')+(f" SAVED {c}" if c else '')+(f" CUR {r['cur']['title'] if 'title' in r['cur'] else r['cur']} v{r['cur'].get('v')} {r['cur'].get('kind')}" if r.get('cur') else '')+(' SILENT' if r.get('silent') else '')+(' NOBOX' if r.get('box') is False else '')+(' SAMEPAGE' if r.get('same') else '')+f" {r.get('first')}ms")
        if m and 'failed' not in m: print('      MADE',{k:m[k] for k in ('h1','sections','words','pictures','broken','deadN','sideways','inputs','buttons','leftovers','invented','dashes','small','targets')},'blanks',len(m['blanks']),'deadbtn',(m['press'] or {}).get('none'),'errs',m['errs'],'asked',m['asked'])
        elif m: print('      MADE',m)
print(n)
