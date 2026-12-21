#!/usr/bin/env bash
# Run within guard.py from the lab root. No model or DSP execution.
set -euo pipefail
base=9ce915e13ab374f32b5641eaa917db656f88ef1c
dir=$(mktemp -d local/submission-XXXXXX)
git -C local/upstream archive "$base" host include | tar -x -C "$dir"
mkdir -p "$dir/dsp"
cp -r local/upstream/dsp/out "$dir/dsp/"
cp "$dir/host/hex2_main.c" "$dir/original.c"
patchfile=$PWD/patches/prefill-detail.patch
git -C local/upstream apply --check --whitespace=error "$patchfile"
patch --fuzz=0 -d "$dir" -p1 <"$patchfile"
grep -q HEX2_PF_DETAIL "$dir/host/hex2_main.c"
python3 scripts/test-detail.py "$dir/original.c" "$dir/host/hex2_main.c"
sh "$dir/host/build.sh"
