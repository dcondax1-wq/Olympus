# loop.sh name.mkv out.mp4 [megabytes]: a seamless home-screen loop (H.264 High, no sound) at a fixed size; the source must be 60 fps
S=$(ffprobe -v error -show_entries format=duration -of csv=p=0 "$1"); R=$(python3 -c "print(int(${3:-3.3}*8e3/$S))"); L=$(mktemp -u)
X="-c:v libx264 -preset slow -profile:v high -level 5.1 -pix_fmt yuv420p -b:v ${R}k -maxrate 9M -bufsize 9M -g 120 -bf 2 -x264-params aq-mode=3:aq-strength=1.1:deblock=-1,-1 -color_primaries bt709 -color_trc bt709 -colorspace bt709 -an"
ffmpeg -v error -y -r 60 -i "$1" -fps_mode passthrough $X -pass 1 -passlogfile $L -f null /dev/null && ffmpeg -v error -y -r 60 -i "$1" -fps_mode passthrough $X -pass 2 -passlogfile $L -movflags +faststart "$2"; rm -f $L*
