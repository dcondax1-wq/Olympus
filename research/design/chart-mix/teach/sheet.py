import sys
from PIL import Image
d='/tmp/claude-0/s/145010101760/scratchpad/mix/teach/shots/'; out=sys.argv[1]; h=int(sys.argv[2]); ims=[Image.open(d+n+'.jpg') for n in sys.argv[3:]]; ims=[i.resize((round(i.width*h/i.height),h), Image.LANCZOS) for i in ims]
W=sum(i.width for i in ims)+12*(len(ims)-1); s=Image.new('RGB',(W,h),(60,60,60)); x=0
for i in ims: s.paste(i,(x,0)); x+=i.width+12
s.save(d+out+'.jpg',quality=88)
