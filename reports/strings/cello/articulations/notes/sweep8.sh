#!/bin/sh
# step 4: sul ponticello nearer the bridge and lighter (the cellist's centroid x 1.79; 8-16 mm
# reached x 1.17-1.31); the ribbon's 10 mm keeps the contact at 6 mm or more
cd "D:/Claude Code Projects/Tutti-cello" || exit 1
export OPENBLAS_NUM_THREADS=1 PYTHONPATH=.
PY=.venv/Scripts/python.exe
S=scripts/strings/cello_articulations.py
for xf in "0.006 1.5" "0.006 1.0" "0.008 1.0" "0.006 2.0"; do
  set -- $xf
  $PY $S notes --kinds ponticello --set PONT_X_M=$1 PONT_FORCE=$2 --workers 6 --tag pont_$1_$2
done
echo SWEEP8 DONE
