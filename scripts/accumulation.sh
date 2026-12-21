#!/usr/bin/env bash
set -euo pipefail
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
run(){ bash "$O/probe-guard.sh" taskset -c 0 "$@"; }
run cc -O3 -ffp-contract=off -shared -fPIC scripts/accumulation.c -o local/accumulation.so
run local/py/bin/python scripts/accumulation.py >local/log/accumulation.csv
test "$(wc -l <local/log/accumulation.csv)" = 49
cp local/log/accumulation.csv results/accumulation.csv
