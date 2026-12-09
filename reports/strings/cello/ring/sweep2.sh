#!/bin/sh
# The ring's candidates on the pizz acceptance figures (Iowa's T20, the Philharmonia cellist's levels).
cd "$(dirname "$0")/../../../.."
PY=".venv/Scripts/python.exe"
for kr in "5e4 100" "4e4 80" "3e4 60"; do
  set -- $kr
  OPENBLAS_NUM_THREADS=1 PYTHONPATH=. $PY scripts/strings/cello_pizz.py --finger k_n_m=$1 r_n_s_m=$2 \
    --tag _k$1_r$2 > reports/strings/cello/ring/pizz_k$1_r$2.log 2>&1
  OPENBLAS_NUM_THREADS=1 PYTHONPATH=. $PY scripts/strings/cello_pizz_phil.py --finger k_n_m=$1 r_n_s_m=$2 \
    --tag k$1_r$2 > reports/strings/cello/ring/phil_k$1_r$2.log 2>&1
done
