#!/bin/bash
set -euo pipefail
root=$(realpath "${1:?existing scaled build}")
[[ $2 =~ ^(4|8|3of8)$ && $3 =~ ^(default|base|arena|hybrid|glibc0)$ ]]
test "$(cat "$root/build/exit")" = 0
d="$root/resident-$2-$3"
mode=$3
extra=()
if [[ $mode == glibc0 ]]; then
    # Apply to the replay process alone. Keep the kernel and arena at defaults.
    mode=default
    extra=(GLIBC_TUNABLES=glibc.malloc.hugetlb=0)
fi
bash scripts/isolated-run.sh "$d" 3 1 30 taskset -c 6 uclampset -m 0 -M 340 env "${extra[@]}" OPENBLAS_CORETYPE=ARMV8 \
    local/py/bin/python scripts/resident_repack.py "$root/probe.so" "$2" "$mode"
test "$(grep -c 'repack tensor' "$d/log")" = 253
test "$(wc -l < "$d/out")" = 78
tail -1 "$d/log"
cat "$d/memory-events" "$d/memory-peak"
