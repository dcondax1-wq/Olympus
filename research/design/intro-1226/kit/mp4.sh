#!/bin/bash
# bash mp4.sh FRAMES_FOLDER FPS OUT.mp4   (plays on an iPhone; add the song's piece with SONG=song.m4a)
if [ -n "$SONG" ]; then ffmpeg -v error -y -framerate $2 -i $1/%04d.png -i "$SONG" -shortest -c:v libx264 -preset slow -crf ${CRF:-15} -pix_fmt yuv420p -tune grain -c:a aac -b:a 192k -movflags +faststart $3
else ffmpeg -v error -y -framerate $2 -i $1/%04d.png -c:v libx264 -preset slow -crf ${CRF:-15} -pix_fmt yuv420p -tune grain -movflags +faststart $3; fi; ls -la $3
