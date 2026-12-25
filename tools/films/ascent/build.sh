set -e; cd "$(dirname "$0")"; python3 gen.py; mkdir -p o
for f in "$@"; do python3 split.py $f.ispc o/$f.gen.ispc; ./ispc o/$f.gen.ispc -I. -O3 --opt=fast-math --target=${ISPC_T:-avx512icl-x16} --pic --woff -o o/$f.o; gcc -shared -o lib$f.so o/$f.o; done
