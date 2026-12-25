# tiles.sh area t0 dur loopsec crop(1080x2348 space w:h:x:y) outw : a calm slice of the area's own film, there and back on a cosine (no seam), + its still
S=${TMPDIR:-/tmp}/home_a; A=$(cd "$(dirname "$0")/../../web_public/renaissance/assets" && pwd); a=$1; rm -rf $S/t/$a; mkdir -p $S/t/$a
ffmpeg -v error -y -ss $2 -t $3 -i $A/${7:-olympus-intro-tab-$a}.mp4 -vf "crop=$5,scale=$6:-2:flags=lanczos" $S/t/$a/%04d.png
python3 - $S/t/$a $4 <<'P'
import glob,math,sys
f=sorted(glob.glob(sys.argv[1]+'/*.png')); n=len(f); N=int(float(sys.argv[2])*30)
open(sys.argv[1]+'/l.txt','w').write('\n'.join(f"file '{f[round((n-1)*(.5-.5*math.cos(2*math.pi*i/N)))]}'\nduration {1/30:.6f}" for i in range(N)))
P
ffmpeg -v error -y -f concat -safe 0 -r 30 -i $S/t/$a/l.txt -vf "scale=out_color_matrix=bt709:out_range=tv,format=yuv420p" -c:v libx264 -preset slow -crf 24 -aq-mode 3 -r 30 -an -color_primaries bt709 -color_trc bt709 -colorspace bt709 -movflags +faststart $A/hs-home-a-$a.mp4
ffmpeg -v error -y -i $S/t/$a/0001.png -c:v libwebp -quality 84 $A/hs-home-a-$a.webp; ls -la $A/hs-home-a-$a.*
