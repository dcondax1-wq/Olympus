# HOMELINE: Home's hero loop (home-c, "Day line")

The opening film's last picture kept alive: same mountain, camera and pink + blue scheme, no title, 8 s, no visible seam.
Needs the film sources of branch `night-1225-film` (`tools/films/ascent`; the copy on this branch is older and has no `looks.py`):
copy these three files into that folder, run `bash setup.sh`, then:

1. `bash homeline.sh 1080 2348 30 8 loop` (about 5 minutes on 4 CPUs; 9.5 s of frames, 1.5 s of them overlap)
2. `ls seg_loop/*.mkv | sort | sed "s/^/file '/;s/$/'/" > loop.txt && bash loopjoin.sh loop.txt hs-home-c-summit.mp4 24`
3. the still = the loop's own first frame at 1206 px, so nothing steps when the video starts.
4. `hs-home-c-sky.webp` = the 443 lines above the crop, from raw frame 240 (= the loop's first frame); only the film-to-page glide shows them
