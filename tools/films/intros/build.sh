#!/usr/bin/env bash
# build.sh [world ...] : needs ../ascent/setup.sh once (it brings the ISPC compiler and libpost.so)
set -e; cd "$(dirname "$0")"; [ -e ../ascent/libpost.so ] || bash ../ascent/setup.sh; python3 gen.py; mkdir -p o; grep -q avx512f /proc/cpuinfo && T=avx512icl-x16 || T=avx2-i32x8
for f in ${@:-pins gyro dawn coin week}; do python3 split.py $f.ispc o/$f.gen.ispc; ../ascent/ispc o/$f.gen.ispc -I. -O3 --opt=fast-math --target=$T --pic --woff -o o/$f.o; gcc -shared -o lib$f.so o/$f.o; done
