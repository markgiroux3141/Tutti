#!/bin/sh
# step 4: sul tasto's distance (the violin's 62 mm is nearer than the cello's ordinary 72 mm) and
# sul ponticello's distance / force, against the cellist's (colour.json)
cd "D:/Claude Code Projects/Tutti-cello" || exit 1
export OPENBLAS_NUM_THREADS=1 PYTHONPATH=.
PY=.venv/Scripts/python.exe
S=scripts/strings/cello_articulations.py
$PY $S notes --kinds tasto ponticello --workers 6 --tag colour_defaults
for x in 0.09 0.11 0.13 0.15; do
  $PY $S notes --kinds tasto --set TASTO_X_M=$x --workers 6 --tag tasto_$x
done
for xf in "0.012 2.0" "0.016 2.0" "0.012 1.5" "0.008 1.5"; do
  set -- $xf
  $PY $S notes --kinds ponticello --set PONT_X_M=$1 PONT_FORCE=$2 --workers 6 --tag pont_$1_$2
done
echo SWEEP7 DONE
