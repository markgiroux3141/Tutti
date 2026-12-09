#!/bin/sh
# the tremolo's scratch: each reversal as a bow change's force dip (TREMOLO_TURN_DIP)
cd "D:/Claude Code Projects/Tutti-cello" || exit 1
export OPENBLAS_NUM_THREADS=1 PYTHONPATH=.
PY=.venv/Scripts/python.exe
S=scripts/strings/cello_articulations.py
for sf in "1.0 0.6" "1.0 1.0" "2.0 1.0" "2.0 1.5"; do
  set -- $sf
  $PY $S notes --kinds tremolo --set TREMOLO_TURN_DIP=True TREMOLO_SPEED=$1 TREMOLO_FORCE=$2 --workers 6 --tag trem_dip_s$1_f$2
done
echo SWEEP6 DONE
