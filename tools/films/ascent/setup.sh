#!/usr/bin/env bash
# one time: the ISPC compiler (free, BSD), the font, then build everything (about 2 minutes)
set -e; cd "$(dirname "$0")"
V=1.28.2; mkdir -p dl; [ -x dl/ispc-v$V-linux/bin/ispc ] || { curl -sSL -o dl/ispc.tgz https://github.com/ispc/ispc/releases/download/v$V/ispc-v$V-linux.tar.gz; tar -C dl -xzf dl/ispc.tgz; }
ln -sf dl/ispc-v$V-linux/bin/ispc ispc
[ -f /usr/share/fonts/opentype/inter/InterDisplay-Light.otf ] || (apt-get update -qq; apt-get install -y -qq fonts-inter) || true
grep -q avx512f /proc/cpuinfo || export ISPC_T=avx2-i32x8
F="-O3 -march=native -ffast-math -shared -fPIC"; g++ $F -o liberode.so erode.cpp; g++ $F -o libpost.so post.cpp
bash build.sh world tunnel mount && python3 -c "import film; print('ready')"
