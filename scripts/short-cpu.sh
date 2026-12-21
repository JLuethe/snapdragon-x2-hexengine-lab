#!/usr/bin/env bash
set -euo pipefail
for case in a2-340 a4-420 a4-340 a2-420 b2-420 b4-340 b4-420 b2-340;do
    t=${case:1:1}
    cap=${case#*-}
    bash scripts/isolated-run.sh "$N/short-$case" 5 1 55 taskset -c "6-$((5+t))" uclampset -m 0 -M "$cap" \
        "$V1/build/bin/llama-bench" -m "$M" -ngl 0 -p 128 -n 32 -t "$t" -r 8 -o json
done
