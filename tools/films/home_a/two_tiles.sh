# two_tiles.sh chart|obsidian [spp] : the loop (6 s, there and back, no seam) and its still for one of the two new Home tiles. About 5 to 10 minutes on 4 CPUs.
set -e; A=$(cd "$(dirname "$0")/../../web_public/renaissance/assets" && pwd); H=$(cd "$(dirname "$0")" && pwd); S=${TMPDIR:-/tmp}/two_tiles; a=$1; rm -rf "$S/$a"; mkdir -p "$S/$a"
g++ -O3 -march=native -ffast-math -fno-finite-math-only -fopenmp "$H/two_tiles.cpp" -o "$S/tt_$a"; "$S/tt_$a" "$a" "$S/$a" 180 "${2:-48}" 2>/dev/null
for i in $(seq 1 89); do ln "$S/$a/$(printf %04d $i).ppm" "$S/$a/$(printf %04d $((180 - i))).ppm"; done
ffmpeg -v error -y -framerate 30 -i "$S/$a/%04d.ppm" -vf "scale=out_color_matrix=bt709:out_range=tv,format=yuv420p" -c:v libx264 -preset slow -crf 23 -aq-mode 3 -an -color_primaries bt709 -color_trc bt709 -colorspace bt709 -movflags +faststart "$A/hs-home-a-$a.mp4"
ffmpeg -v error -y -i "$S/$a/0000.ppm" -c:v libwebp -quality 86 "$A/hs-home-a-$a.webp"; ls -la "$A/hs-home-a-$a".*
