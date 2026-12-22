#!/usr/bin/env bash
# Build only, no FastRPC connection.
set -euo pipefail
d=$(realpath -m "${1:?new directory}")
test ! -e "$d"
git clone --quiet --no-hardlinks local/second "$d"
test "$(git -C "$d" rev-parse HEAD)" = 9ce915e13ab374f32b5641eaa917db656f88ef1c
patch --fuzz=0 -p1 -d "$d" < patches/unmap-before-close.patch
patch --fuzz=0 -p1 -d "$d" < patches/capture.patch
patch --fuzz=0 -p1 -d "$d" < patches/gemv.patch
patch --fuzz=0 -p1 -d "$d" < patches/trace.patch
cmp local/trace/host/hex2_main.c "$d/host/hex2_main.c"
python3 scripts/persistent-host.py "$d/aba"
cp "$d/aba/host/hex2_main.c" "$d/host/"
case ${2:-ring} in
    ring) ;;
    bias) python3 scripts/vtcm-bias.py "$d";;
    triple)
        sed -i "s|^#define HEX2_PF_RING_SLOTS 2U$|#define HEX2_PF_RING_SLOTS 3U|" "$d/dsp/hex2_vm.c"
        grep -qx "#define HEX2_PF_RING_SLOTS 3U" "$d/dsp/hex2_vm.c";;
    layers) python3 scripts/matched-input.py "$d"; python3 scripts/natural-input.py "$d"; python3 scripts/layer-input.py "$d";;
    natural) python3 scripts/matched-input.py "$d"; python3 scripts/natural-input.py "$d";;
    matched) python3 scripts/matched-input.py "$d";;
    selective|residual)
        patch --fuzz=0 -p1 -d "$d" < patches/layer26.patch
        sed -i "s/0,1,0,1,0,1/291,292,291,292,291,292/" "$d/host/hex2_main.c"
        grep -q "291,292,291,292,291,292" "$d/host/hex2_main.c";;
    *) exit 2;;
esac
python3 scripts/vtcm-trace.py "$d"
if [[ ${2:-ring} == residual ]]; then
    python3 scripts/residual-host.py "$d/host/hex2_main.c"
fi
bash scripts/build.sh "$d"
bash scripts/check-vtcm.sh "$d"
