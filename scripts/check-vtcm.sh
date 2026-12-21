#!/usr/bin/env bash
set -euo pipefail
export LC_ALL=C
d=${1:?private build directory}
lib="$d/dsp/out/libhex2_skel.so"
readelf -h "$lib" | grep -Ei 'Hexagon|QUALCOMM DSP6'
readelf --dyn-syms -W "$lib" | awk '$7=="UND" && $8!="" {print $8}' | sort -u > "$d/imports"
sort -u local/libhex2_skel.so.imports | cmp "$d/imports" -
sha256sum "$lib" "$d/host/hex2_main"
