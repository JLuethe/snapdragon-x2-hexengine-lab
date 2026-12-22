#!/bin/bash
# Run one supervised private replay, with source initialization timed separately.
set -euo pipefail
root=$(realpath "${1:?probe root}")
case ${2:?page mode} in
    default) flags=();;
    base) flags=(--base-pages);;
    *) exit 2;;
esac
test "$(cat "$root/build/exit")" = 0
dest=$root/phase-$2
bash scripts/isolated-run.sh "$dest" 3 2 25 taskset -c 0 uclampset -m 0 -M 340 \
    python3 scripts/scaled_replay.py "$root/probe.so" clean --quarter --split-setup "${flags[@]}"
bash scripts/isolated-run.sh "$dest/check" 2 1 15 taskset -c 0 python3 scripts/phase_pressure.py "$dest"
cat "$dest/check/out"
