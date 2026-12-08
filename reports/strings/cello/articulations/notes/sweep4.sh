#!/bin/sh
# step 2: martelé's strokes restarting from rest (REST_TURN_ATTACK) at three bites
cd "D:/Claude Code Projects/Tutti-cello" || exit 1
export OPENBLAS_NUM_THREADS=1 PYTHONPATH=.
PY=.venv/Scripts/python.exe
S=scripts/strings/cello_articulations.py
for b in 1.0 1.6 2.5; do
  $PY $S notes --kinds martele --set REST_TURN_ATTACK=True MARTELE_BITE=$b --workers 6 --tag mart_rest_b${b}
done
echo SWEEP4 DONE
