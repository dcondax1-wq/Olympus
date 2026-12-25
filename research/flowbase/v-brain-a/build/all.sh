#!/bin/sh
# sh all.sh <anny/data/mpfb2 folder> <temp folder>   makes ../shape.js (about 20 s)
cd "$(dirname "$0")" && { python3 head.py "$1" "$2/head.npz" & python3 brain.py "$2/brain.npz" & wait; } && python3 pack.py "$2/head.npz" "$2/brain.npz" ../shape.js
