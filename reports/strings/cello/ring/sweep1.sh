#!/bin/sh
# The stop's (k, r) for a flat absorption below ~1 kHz (docs/strings/CELLO_PLAN.md "The ring").
cd "$(dirname "$0")/../../../.."
for kr in "5e4 100" "3e4 60" "8e4 150" "1e5 100" "5e4 60"; do
  set -- $kr
  OPENBLAS_NUM_THREADS=1 PYTHONPATH=. .venv/Scripts/python.exe scripts/strings/cello_ring.py \
    --no-iowa --finger k_n_m=$1 r_n_s_m=$2 --tag k$1_r$2 > reports/strings/cello/ring/k$1_r$2.log 2>&1
done
