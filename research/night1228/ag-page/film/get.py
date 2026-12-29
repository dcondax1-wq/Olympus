"""The free (CC0, Poly Haven) skies, materials and trees the scene needs, into tex/ and models/ next to this file."""
import json,os,sys,urllib.request
UA={'User-Agent':'asset-fetch/1.0'}
def j(u): return json.load(urllib.request.urlopen(urllib.request.Request(u,headers=UA),timeout=40))
def dl(u,p):
    os.makedirs(os.path.dirname(p),exist_ok=True)
    if not os.path.exists(p): open(p,'wb').write(urllib.request.urlopen(urllib.request.Request(u,headers=UA),timeout=120).read())
for a in ('shrub_02','island_tree_02'):
    g=j('https://api.polyhaven.com/files/'+a)['gltf']['1k']['gltf']; dl(g['url'],f'models/{a}/{a}.gltf')
    for k,v in g['include'].items():
        assert '..' not in k and not k.startswith('/'); dl(v['url'],f'models/{a}/{k}')
    print(a,'ok')
for a in ('fine_grained_wood',):
    try: d=j('https://api.polyhaven.com/files/'+a); print(a,[k for k in d if '2k' in d[k]], {k:list(d[k]['2k']) for k in d if '2k' in d[k]}.get('Diffuse'))
    except Exception as e: print(a,e)
d=j('https://api.polyhaven.com/files/fine_grained_wood')
for k,n in (('Diffuse','diff'),('nor_gl','nor_gl'),('Rough','rough')):
    if k in d: dl(d[k]['2k']['jpg']['url'],f'tex/fgw_{n}.jpg')
for t, ms in (('wood_planks_grey', ('Diffuse',)), ('brick_wall_006', ('Diffuse',)), ('leafy_grass', ('Diffuse',))):
    d = j('https://api.polyhaven.com/files/' + t)
    for k in ms: dl(d[k]['2k']['jpg']['url'], f'tex/{t}_diff.jpg')
for h in ('belfast_sunset_puresky', 'kloofendal_48d_partly_cloudy_puresky'): dl(j('https://api.polyhaven.com/files/' + h)['hdri']['4k']['hdr']['url'], f'tex/{h}.hdr')
