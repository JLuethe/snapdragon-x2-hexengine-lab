#!/usr/bin/env bash
set -euo pipefail
run(){ bash "$O/probe-guard.sh" taskset -c 0-3 uclampset -m 0 -M 340 "$@"; }
run cc -O2 -Wall -Werror scripts/pmu.c -o local/pmu
run local/pmu "local/log/$1.csv" "$V1/build/bin/llama-bench" -m "$2" -ngl 0 -p 64 -n 0 -t 4 -r 3 -o json >"local/log/$1.json"
cat "local/log/$1.csv"
