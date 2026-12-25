# sheet.sh W H spp out t...   (4 at a time, tiled)
cd "$(dirname "$0")"; W=$1;H=$2;P=$3;O=$4; shift 4; rm -rf sh_$O; mkdir sh_$O; printf '%s\n' "$@" | xargs -P 4 -I{} python3 film.py $W $H $P sh_$O/{}.png {} >/dev/null
python3 - sh_$O $O.png "$@" <<'P'
import sys; from PIL import Image
ims=[Image.open(f'{sys.argv[1]}/{t}.png') for t in sys.argv[3:]]; n=len(ims); c=min(n,8); r=(n+c-1)//c; w,h=ims[0].size; S=Image.new('RGB',(c*w,r*h))
for i,m in enumerate(ims): S.paste(m,(i%c*w,i//c*h))
S.save(sys.argv[2])
P
