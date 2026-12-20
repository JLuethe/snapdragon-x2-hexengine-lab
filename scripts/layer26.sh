#!/usr/bin/env bash
# Use only the isolated Qwen2.5 diagnostic shared object.
set -euo pipefail
ulimit -c 0
: "${RPC:?}" "${CDSP_DIR:?}"
export OPENBLAS_NUM_THREADS=1
dsp=local/q8test/dsp/out
root=local/layer26/q25
mkdir -p "$root"
guard() { python3 scripts/guard.py --seconds 30 --growth-gib 1 -- "$@"; }
if [[ $1 == verify ]]; then
    cmp local/q8test/host/hex2_main local/second/host/hex2_main
    cmp local/q8test/host/test_sampler local/second/host/test_sampler
    ! cmp -s "$dsp/libhex2_skel.so" local/second/dsp/out/libhex2_skel.so || exit 1
    sha256sum "$dsp/libhex2_skel.so"
    readelf -h "$dsp/libhex2_skel.so" |grep -Ei 'Hexagon|QUALCOMM DSP6'
    readelf --dyn-syms -W "$dsp/libhex2_skel.so" |awk '$7=="UND" && $8!="" {print $8}' |sort -u >"$root/imports"
    cmp "$root/imports" local/libhex2_skel.so.imports
    touch "$root/verified"
    exit
fi
test -e "$root/verified"
out=$root/$1
mkdir "$out"
case "$1" in
    smoke) n=2; cut -d" " -f1-2 local/windows/q25/prose/input.ids >"$out/input.ids" ;;
    control) n=64; test -e "$root/smoke/verified" ;;
    prose|code) n=128; test -e "$root/control/verified" ;;
    *) exit 2 ;;
esac
base=local/windows/q25/$1
if [[ $1 != smoke ]]; then
    test -f "$base/verified"
    cp "$base/input.ids" "$out/"
    ln -s "$(realpath "$base/cpu.bin")" "$out/cpu.bin"
fi
test "$(wc -w <"$out/input.ids")" -eq "$n"
start=$(date +%s)
guard env LD_LIBRARY_PATH="$RPC" ADSP_LIBRARY_PATH="$PWD/$dsp;$CDSP_DIR" \
    HEX2_LM_MODE=int8 HEX2_CPU_FRAC=0.2 HEX2_PROMPT_IDS="$out/input.ids" HEX2_PF_CHECK="$n" \
    HEX2_LAB_CAPTURE="$out/hmx.bin" HEX2_LAB_GEMV="$out/gemv.bin" \
    local/dual/host/hex2_main local/q25/model.hex2 local/models/qwen2.5-1.5b-instruct-q4_k_m.gguf \
    1 --ctx 4096 >"$out/device.log" 2>&1
journalctl --user -t hex2_main --since "@$start" --no-pager >"$out/device.journal"
grep -q 'CDSP session rc=0x0' "$out/device.log"
grep -Fq "$PWD/$dsp/./libhex2_skel.so" "$out/device.journal"
grep -E 'argmax agree|Sampled peak' "$out/device.log"
if grep -Ei 'device lost|subsystem restart|fastrpc_munmap failed|fatal error' "$out/device.journal"; then exit 1; fi
if [[ $1 == smoke ]]; then
    cmp -n $((151936 * 8)) "$out/gemv.bin" local/windows/q25/prose/gemv.bin
else
    guard taskset -c 0 cmp "$out/gemv.bin" "$base/gemv.bin"
    guard taskset -c 0 local/py/bin/python scripts/windows.py "$out" >"$out/report.json"
fi
touch "$out/verified"
