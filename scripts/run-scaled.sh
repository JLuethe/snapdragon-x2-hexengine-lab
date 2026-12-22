#!/bin/bash
set -euo pipefail
d=${1:?directory from build-scaled.sh}
src=${2:?anon, file, mapped, disk or clean}
mode=${3:?release or retain}
test "$(cat "$d/build/exit")" = 0
flags=()
case "$mode" in retain) flags+=(--retain);; release) ;; *) exit 2;; esac
growth=1
ram=2
dest="$d/$src-$mode"
case ${4:-} in
    "") ;;
    --supervised-quarter)
        [[ "$src-$mode" == clean-release ]] || exit 2
        flags+=(--quarter); ram=3; growth=2; dest="$dest-quarter";;
    --supervised-eighth) flags+=(--eighth); ram=3; dest="$dest-eighth";;
    *) exit 2;;
esac
bash scripts/isolated-run.sh "$dest" "$ram" "$growth" 25 taskset -c 0 uclampset -m 0 -M 340 \
    python3 scripts/scaled_replay.py "$d/probe.so" "$src" "${flags[@]}"
test "$(grep -c 'repack tensor' "$dest/log")" = 253
test "$(wc -l < "$dest/out")" = 39
