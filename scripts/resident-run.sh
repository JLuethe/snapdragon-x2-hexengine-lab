#!/bin/bash
set -euo pipefail
root=$(realpath "${1:?existing scaled build}")
[[ $2 =~ ^(4|8|3of8)$ && $3 =~ ^(default|base|arena)$ ]]
test "$(cat "$root/build/exit")" = 0
d="$root/resident-$2-$3"
bash scripts/isolated-run.sh "$d" 3 1 30 taskset -c 6 uclampset -m 0 -M 340 env OPENBLAS_CORETYPE=ARMV8 \
    local/py/bin/python scripts/resident_repack.py "$root/probe.so" "$2" "$3"
test "$(grep -c 'repack tensor' "$d/log")" = 253
test "$(wc -l < "$d/out")" = 78
tail -1 "$d/log"
cat "$d/memory-events" "$d/memory-peak"
