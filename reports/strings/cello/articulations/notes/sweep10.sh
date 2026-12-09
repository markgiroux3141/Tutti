#!/bin/sh
# Spiccato's roughness: the floor between harmonics 14 dB over the Philharmonia cellist's (-25.7 dB
# re the harmonics, his -39.6). The violin's stroke on the cello: SPICC_PEAK (2 x the map's force,
# Demoucron's violin sautille) and SPICC_SPEED (his peak speeds), at the adopted hair floor 0.26 m.
cd "D:/Claude Code Projects/Tutti-cello" || exit 1
export OPENBLAS_NUM_THREADS=1 PYTHONPATH=.
run() {
  tag=$1; shift
  .venv/Scripts/python.exe scripts/strings/cello_articulations.py notes --kinds spiccato \
    --workers 8 --tag "$tag" --set "$@" \
    > "reports/strings/cello/articulations/notes/$tag.log" 2>&1
}
run spicc_peak1.0 "SPICC_PEAK=1.0"
run spicc_peak1.5 "SPICC_PEAK=1.5"
run spicc_speed1.5 "SPICC_SPEED=((0.3, 0.12), (0.5, 0.5), (0.7, 1.14))"
run spicc_peak1.5_speed1.5 "SPICC_PEAK=1.5" "SPICC_SPEED=((0.3, 0.12), (0.5, 0.5), (0.7, 1.14))"
echo done
