#!/bin/sh
# The pluck's colour against the Philharmonia cellist's pizzicato (5-8 kHz 9-17 dB dark): its place
# (PIZZ_X_M, 0.13 m) and the fingertip's slipping phase (PLUCK.slip_s, 1.6 ms), three at a time.
cd "D:/Claude Code Projects/Tutti-cello" || exit 1
export OPENBLAS_NUM_THREADS=1 PYTHONPATH=.
py=.venv/Scripts/python.exe
s=scripts/strings/cello_pizz_phil.py
L=reports/strings/cello/pizz/phil
$py $s --tag x0.09 --set PIZZ_X_M=0.09 > $L/x0.09.log 2>&1 &
$py $s --tag x0.11 --set PIZZ_X_M=0.11 > $L/x0.11.log 2>&1 &
$py $s --tag x0.16 --set PIZZ_X_M=0.16 > $L/x0.16.log 2>&1 &
wait
$py $s --tag slip0.8 --pluck slip_s=0.8e-3 > $L/slip0.8.log 2>&1 &
$py $s --tag slip1.2 --pluck slip_s=1.2e-3 > $L/slip1.2.log 2>&1 &
$py $s --tag x0.11_slip1.2 --set PIZZ_X_M=0.11 --pluck slip_s=1.2e-3 > $L/x0.11_slip1.2.log 2>&1 &
wait
echo done
