#!/bin/bash
# the Mac film again, in two passes, sized for the 32 MB limit
cd /tmp/claude-0/s/145010101760/scratchpad/name; X="aq-mode=3:aq-strength=0.9:no-sao=1:deblock=-2,-2:psy-rd=2.6:psy-rdoq=2.0:rd=4:vbv-maxrate=60000:vbv-bufsize=60000:keyint=60:level-idc=5.1:high-tier=1:log-level=error:stats=w265n.log"
F="[0:v]fps=60,setpts=N/60/TB,format=yuv444p10le[a];[1:v]setpts=N/60/TB,format=yuv444p10le[b];[a][b]concat=n=2:v=1,scale=3456:2160:flags=lanczos[v]"; I="-f concat -safe 0 -i wide-a.txt -f concat -safe 0 -i wide-b.txt"
V="-c:v libx265 -b:v 24200k -pix_fmt yuv420p10le -profile:v main10 -tag:v hvc1 -preset medium"
ffmpeg -y -v error $I -filter_complex "$F" -map '[v]' -r 60 -t 10.2 $V -x265-params "$X:pass=1" -an -f null /dev/null && ffmpeg -y -v error $I -i ../film1/master/song10.m4a -filter_complex "$F" -map '[v]' -map 2:a -r 60 -t 10.2 $V -x265-params "$X:pass=2" -color_primaries bt709 -color_trc bt709 -colorspace bt709 -color_range tv -c:a copy -movflags +faststart o-wide-hevc2.mp4 && ls -la o-wide-hevc2.mp4
