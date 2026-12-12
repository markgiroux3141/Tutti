#!/bin/sh
# The bisection on the other cases, one after another (the user's order: the easiest tube, the
# other tubes, then the bassoon). Brackets from the 0.2 kPa sweeps (B-175, B-177's bare control),
# widened below: the gentle start sounds lower than the tongued one.
#
# Pass 1 (run 2026-12-10): t25:C3 soft; t50:E2 and main:C3 silent under the gentle start where
# the tongued sweeps sounded (bistable), so pass 2 maps those from both sides: gentle steps up to
# 3 kPa (where silence gives way, and to what), and a tongued ramp down (where the loud branch
# folds).
set -u
cd "$(dirname "$0")/../.."
L=reports/woodwind/bassoon/onset_bisect/logs
mkdir -p "$L"
export OPENBLAS_NUM_THREADS=1
run() {
    uv run python scripts/woodwind/bassoon_onset_bisect.py --case "$1" --lo "$2" --hi "$3" \
        --ramp "$4" --n 13 --rounds 2 --dur 4.0 --jobs 14 $6 > "$L/$5.log" 2>&1
}
if [ "${1:-2}" = 1 ]; then
    run t25:C3 0.9 1.3 1.4,0.9,6 t25_C3 ""
    run t50:E2 0.85 1.25 1.4,0.85,6 t50_E2 ""
    run main:C3 0.5 0.9 1.0,0.5,6 main_C3 ""
    run main:E2 0.7 1.1 1.2,0.7,6 main_E2 ""
elif [ "${1:-2}" = 3 ]; then
    # the bore designed for C3 (bassoon_bore_design.py: the bocal wider at its tip, the octave's
    # peak -3 dB re the note's), then the flip point's tubes
    run design-C3:C3 0.6 2.4 2.0,0.5,6 design_C3 "--tongue ramp"
    # where between the octave's peak -7 dB (soft) and +0.5 dB (a jump) re the note's the onset
    # flips (B-175's peak ratios: t50 C3 -4.0, t75 C3 -1.0, t25 E2 -3.6 dB)
    run t50:C3 0.8 2.0 2.0,0.6,6 t50_C3 "--tongue ramp"
    run t75:C3 0.6 2.0 2.0,0.5,6 t75_C3 "--tongue ramp"
    run t25:E2 1.2 3.0 2.4,0.8,6 t25_E2 "--tongue ramp"
else
    run t50:E2 1.25 3.0 2.0,0.85,6 t50_E2_up "--tongue ramp --key t50:E2_up"
    run main:C3 1.0 3.0 2.0,0.5,6 main_C3_up "--tongue ramp --key main:C3_up"
    run main:E2 0.8 3.0 2.0,0.6,6 main_E2_up "--tongue ramp --key main:E2_up"
fi
