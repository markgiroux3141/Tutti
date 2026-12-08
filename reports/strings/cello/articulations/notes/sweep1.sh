#!/bin/sh
# step 2's first sweep (docs/strings/CELLO_PLAN.md "Articulations from notation"): the tremolo's force,
# the staccato's stop, the cellist's trill rate; one setting per run, run from the worktree's root
export OPENBLAS_NUM_THREADS=1 PYTHONPATH=.
PY=.venv/Scripts/python.exe
S=scripts/strings/cello_articulations.py
for f in 1.0 1.5 2.0; do
  $PY $S notes --kinds tremolo --set TREMOLO_FORCE=$f --workers 6 --tag trem_force_$f > /dev/null 2>&1
  echo "tremolo force $f done"
done
for sh in 0.25 0.3; do
  for st in 0.06 0.1; do
    $PY $S notes --kinds staccato --set STACCATO_SHARE=$sh STACCATO_STOP_S=$st --workers 6 \
      --tag stacc_${sh}_${st} > /dev/null 2>&1
    echo "staccato $sh $st done"
  done
done
$PY $S notes --kinds trill --set TRILL_RATE=14.0 --workers 6 --tag trill_14 > /dev/null 2>&1
echo "trill done"
