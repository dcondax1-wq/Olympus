#!/bin/bash
# bash run.sh FOLDER W H SPP FPS   the film: every second picture first, then the ones between; start it again and it goes on where it stopped
cd "$(dirname "$0")"; for p in 0 1; do ~/bl/bin/python movement.py film $1 $2 $3 $4 $5 $p 2; done
