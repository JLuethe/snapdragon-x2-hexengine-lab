#!/usr/bin/env bash
# Build in a separate checkout. Never install to the system.
set -euo pipefail
case ${1:-3} in
    3) d=local/three-slot; slots=3 ;;
    5) d=local/five-slot; slots=5 ;;
    *) exit 2 ;;
esac
git clone --quiet --no-hardlinks local/second "$d"
test "$(git -C "$d" rev-parse HEAD)" = 9ce915e13ab374f32b5641eaa917db656f88ef1c
sed -i "s/^#define HEX2_RING_SLOTS    4U$/#define HEX2_RING_SLOTS    ${slots}U/" "$d/dsp/hex2_vm.c"
test "$(git -C "$d" diff --numstat | cut -f1-2)" = $'1\t1'
bash scripts/build.sh "$d"
cmp "$d/host/hex2_main" local/second/host/hex2_main
cmp "$d/host/test_sampler" local/second/host/test_sampler
lib="$d/dsp/out/libhex2_skel.so"
if cmp -s "$lib" local/second/dsp/out/libhex2_skel.so; then exit 1; fi
readelf -h "$lib" | grep -Ei 'Hexagon|QUALCOMM DSP6'
readelf --dyn-syms -W "$lib" |awk '$7=="UND" && $8!="" {print $8}' |sort -u >"$d/imports"
cmp "$d/imports" local/libhex2_skel.so.imports
sha256sum "$lib"
touch "$d/verified"
