#!/bin/sh
# the tremolo's scratch (the user, 2026-12-08: "too much force or the bow is moving too slow"):
# the stroke's mean speed x TREMOLO_SPEED against the force
cd "D:/Claude Code Projects/Tutti-cello" || exit 1
export OPENBLAS_NUM_THREADS=1 PYTHONPATH=.
PY=.venv/Scripts/python.exe
S=scripts/strings/cello_articulations.py
for sf in "1.5 0.6" "2.0 0.6" "3.0 0.6" "2.0 0.4" "2.0 1.0" "3.0 1.0"; do
  set -- $sf
  $PY $S notes --kinds tremolo --set TREMOLO_SPEED=$1 TREMOLO_FORCE=$2 --workers 6 --tag trem_s$1_f$2
done
echo SWEEP5 DONE
