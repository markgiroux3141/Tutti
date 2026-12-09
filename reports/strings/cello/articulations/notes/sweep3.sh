#!/bin/sh
# step 2: the staccato's restart from rest (REST_TURN_ATTACK) and martelé's bite / acceleration
cd "D:/Claude Code Projects/Tutti-cello" || exit 1
export OPENBLAS_NUM_THREADS=1 PYTHONPATH=.
PY=.venv/Scripts/python.exe
S=scripts/strings/cello_articulations.py
$PY $S notes --kinds staccato --set REST_TURN_ATTACK=True --workers 6 --tag stacc_restturn
for b in 1.0 1.5 2.5; do
  for a in 3.0 10.0; do
    $PY $S notes --kinds martele --set MARTELE_BITE=$b MARTELE_ACCEL=$a --workers 6 --tag mart_b${b}_a${a}
  done
done
echo SWEEP3 DONE
