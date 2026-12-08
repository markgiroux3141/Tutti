#!/bin/sh
# step 2's staccato over the cellist's whole spacing (ENV_SPAN_S 0.42 s): the reference re-measured,
# the default and longer decelerations; run from the worktree's root
export OPENBLAS_NUM_THREADS=1 PYTHONPATH=.
PY=.venv/Scripts/python.exe
S=scripts/strings/cello_articulations.py
$PY $S reference > /dev/null 2>&1
echo "reference done"
$PY $S notes --kinds staccato --workers 6 --tag stacc_0.4_0.1 > /dev/null 2>&1
echo "staccato default done"
for p in "0.35 0.2" "0.4 0.15" "0.4 0.2" "0.5 0.15" "0.5 0.2"; do
  set -- $p
  $PY $S notes --kinds staccato --set STACCATO_SHARE=$1 STACCATO_STOP_S=$2 --workers 6 \
    --tag stacc_$1_$2 > /dev/null 2>&1
  echo "staccato $1 $2 done"
done
echo "sweep2 done"
