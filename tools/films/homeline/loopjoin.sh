# loopjoin.sh list.txt out.mp4 crf : 8 s seamless loop (the 1.5 s of overlap fades into the start), cropped to Home's hero; + its first frame
cd "$(dirname "$0")"
ffmpeg -v error -y -f concat -safe 0 -i $1 -filter_complex "[0:v]crop=1080:1860:0:443,split[a][b];[a]trim=start_frame=0:end_frame=240,setpts=PTS-STARTPTS[m];[b]trim=start_frame=240:end_frame=285,setpts=PTS-STARTPTS[o];[m]split[m1][m2];[m1]trim=end_frame=45,setpts=PTS-STARTPTS[h];[m2]trim=start_frame=45,setpts=PTS-STARTPTS[r];[o][h]blend=all_expr='A*(1-(N+.5)/45)+B*(N+.5)/45'[x];[x][r]concat=n=2:v=1,format=yuv420p10le[v]" -map "[v]" -c:v libx264 -preset veryfast -crf 6 /tmp/loop_mid.mkv
ffmpeg -v error -y -i /tmp/loop_mid.mkv -pix_fmt yuv420p -c:v libx264 -profile:v high -preset slow -crf $3 -aq-mode 3 -color_primaries bt709 -color_trc bt709 -colorspace bt709 -movflags +faststart -an $2
ffmpeg -v error -y -i /tmp/loop_mid.mkv -frames:v 1 first.png
