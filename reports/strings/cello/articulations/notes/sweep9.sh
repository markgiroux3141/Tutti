#!/bin/sh
# Spiccato's place on the hair (SPICC_HAIR_M) on the provisional cello bow, against the
# Philharmonia cellist's spiccato (0.41 s apart, mf): the rule (bounce = rate + 2.5 Hz) clamps at
# the frog for his slow strokes, where the bounce's contact lasts ~120 ms.
cd "D:/Claude Code Projects/Tutti-cello" || exit 1
export OPENBLAS_NUM_THREADS=1 PYTHONPATH=.
BOW="BOW_MASS_KG=0.08 BOW_BALANCE_M=0.184 BOW_J_KG_M2=0.0066 HAIR_TENSION_N=71.0"
for r in 0.18 0.22 0.26 0.30 0.36; do
  .venv/Scripts/python.exe scripts/strings/cello_articulations.py notes --kinds spiccato \
    --workers 6 --tag "spicc_hair$r" --set $BOW "SPICC_HAIR_M=$r" \
    > "reports/strings/cello/articulations/notes/spicc_hair$r.log" 2>&1
done
echo done
