import io,json,sys
from fontTools.ttLib import TTFont
from fontTools.varLib import instancer
from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.pens.transformPen import TransformPen
from fontTools.pens.boundsPen import BoundsPen
from marks import MARKS,INSET; from brands import B
import uharfbuzz as hb
def load(b):
    f=TTFont(b['font'])
    if 'fvar' in f:
        ax={a.axisTag:(a.minValue,a.defaultValue,a.maxValue) for a in f['fvar'].axes}
        f=instancer.instantiateVariableFont(f,{t:(min(max(b['wg'],v[0]),v[2]) if t=='wght' and b['wg'] else v[1]) for t,v in ax.items()})
    f.flavor=None; s=io.BytesIO(); f.save(s); return f,s.getvalue()
OUT="/home/user/Olympus/research/design/agency-1226/brand/logos/"
def text(f,raw,s,size,track):
    face=hb.Face(raw);font=hb.Font(face);buf=hb.Buffer();buf.add_str(s);buf.guess_segment_properties();hb.shape(font,buf,{"kern":True,"liga":True})
    gs=f.getGlyphSet();o=f.getGlyphOrder();k=size/f['head'].unitsPerEm;x=0;out=[];x0=1e9;x1=-1e9;y0=1e9;y1=-1e9
    for i,p in zip(buf.glyph_infos,buf.glyph_positions):
        assert i.codepoint,(s,"missing glyph")
        g=o[i.codepoint];pen=SVGPathPen(gs,ntos=lambda v:('%.2f'%v).rstrip('0').rstrip('.'));t=(k,0,0,-k,(x+p.x_offset)*k,0);gs[g].draw(TransformPen(pen,t));out.append(pen.getCommands())
        bp=BoundsPen(gs);gs[g].draw(TransformPen(bp,t))
        if bp.bounds:a,b_,c,d=bp.bounds;x0=min(x0,a);x1=max(x1,c);y0=min(y0,b_);y1=max(y1,d)
        x+=p.x_advance+track*f['head'].unitsPerEm
    return ''.join(out),(x0,y0,x1,y1)
R={}
for b in B:
    f,raw=load(b);tr={"ladder":.012,"sign":.012,"ring":-.035,"main":-.015,"hammer":-.03,"mail":-.02}.get(b['id'],0)
    m=MARKS[b['id']]
    mark=f'<g class="f">{m["F"]}</g>'+(f'<g class="a">{m["A"]}</g>' if m["A"] else '')
    sq=mark;mark=f'<g transform="translate(-{INSET[b["id"]]} 0)">{mark}</g>'
    def comp(lines,gap,lead,size=64):
        y=0;parts=[];W=0;top=0
        for i,l in enumerate(lines):
            d,(x0,y0,x1,y1)=text(f,raw,l,size,tr)
            if i==0: base=-y0 if not lead else 0
            parts.append((d,x0,y0,x1,y1));W=max(W,x1-x0)
        return parts,W
    cap=text(f,raw,"H",64,0)[1];caph=-cap[1]
    # wide: mark 64 + one line, letters 40 high
    s1=64*38/caph;d,(x0,y0,x1,y1)=text(f,raw,b['name'],s1,tr);by=32+19
    ytop=min(0,by+y0);ybot=max(64,by+y1);wide=(f'0 {ytop:.1f} {64+20+(x1-x0):.1f} {ybot-ytop:.1f}',f'{mark}<path class="t" transform="translate({84-x0:.2f} {by})" d="{d}"/>')
    # stack: mark on top left, lines below set to the same left edge
    def stack(centre):
        lh={"truck":1.30,"shop":1.26,"ring":1.42,"hammer":1.42,"main":1.42,"mail":1.4}.get(b['id'],1.22)
        cs=30;s=64*cs/caph;L=[text(f,raw,l,s,tr) for l in b['lines']];W=max(q[1][2]-q[1][0] for q in L);mk=78;k=mk/64
        W=max(W,mk);y=mk+16+cs;body=f'<g transform="translate({(W-mk)/2 if centre else 0:.2f} 0) scale({k})">{mark}</g>';bot=0
        for d,(x0,y0,x1,y1) in L:
            ox=(W-(x1-x0))/2 if centre else 0
            body+=f'<path class="t" transform="translate({ox-x0:.2f} {y:.2f})" d="{d}"/>';bot=y+max(y1,0);y+=cs*lh
        return f'0 0 {W:.1f} {bot:.1f}',body
    # side: mark left, lines right
    def side():
        lh={"truck":1.30,"shop":1.22,"ring":1.42,"hammer":1.42,"main":1.42,"mail":1.4}.get(b['id'],1.22)
        n=len(b['lines']);cs=64/(1+(n-1)*lh);s=64*cs/caph;y=cs;body=mark;W=0;bot=64;top=0
        for l in b['lines']:
            d,(x0,y0,x1,y1)=text(f,raw,l,s,tr);W=max(W,x1-x0);body+=f'<path class="t" transform="translate({80-x0:.2f} {y:.2f})" d="{d}"/>';bot=max(bot,y+y1);top=min(top,y+y0);y+=cs*lh
        return f'0 {top:.1f} {80+W:.1f} {bot-top:.1f}',body
    aa,(ax,ay,az,aw)=text(f,raw,"Aa Bb 123",60,tr)
    R[b['id']]=dict(mark=('0 0 64 64',sq),wide=wide,stack=stack(False),side=side(),spec=(f'{ax:.1f} {ay:.1f} {az-ax:.1f} {aw-ay:.1f}',f'<path class="t" d="{aa}"/>'))
    st=lambda F,A:f'<style>.f,.t{{fill:{F};color:{F}}}.a{{fill:{A};color:{A}}}</style>'
    for kind in("mark","wide","stack","side"):
        vb,body=R[b['id']][kind]
        for suf,F,A in(("color",b['fg'],b['acc']),("black","#000","#000"),("white","#fff","#fff")):
            open(f"{OUT}{b['dom']}-{kind}-{suf}.svg","w").write(f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="{vb}" role="img"><title>{b["name"].replace("&","&amp;")}</title>{st(F,A)}{body}</svg>\n')
json.dump(R,open("logos.json","w"))
print({k:{a:len(c[1]) for a,c in v.items()} for k,v in R.items()})
