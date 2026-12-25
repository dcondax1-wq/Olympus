# look.sh W H spp cols name... : contact sheets of several films at once, into $OUT
cd "$(dirname "$0")"; : "${OUT:?set OUT to a folder}"; W=$1;H=$2;P=$3; shift 3; for n in "$@"; do timeout 280 python3 film.py $n sheet $W $H $P $OUT/$n.png ${T:-.3 .8 1.3 1.8 2.3 2.8 3.4 4.0} > $OUT/$n.log 2>&1 & done; wait; grep -h -A9 -i error $OUT/*.log || true
