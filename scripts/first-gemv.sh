#!/usr/bin/env bash
# Host-only experiment. Requires validated windows.sh controls.
set -euo pipefail
ulimit -c 0
: "${RPC:?}" "${ADSP_LIBRARY_PATH:?}"
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
guard() { python3 scripts/guard.py --seconds 45 --growth-gib 1 -- "$@"; }
if [[ $1 == build ]]; then
    mkdir local/first
    cp -a local/dual/{host,include,dsp} local/first/
    patch -d local/first -p1 <patches/first-gemv.patch
    guard taskset -c 0 sh local/first/host/build.sh
    exit
fi
case "$1" in
    control) n=64 ;;
    prose|code) n=128; test -f local/first/data/q25/control/verified ;;
    *) exit 2 ;;
esac
base=local/windows/q25/$1
test -f "$base/verified"
out=local/first/data/q25/$1
mkdir -p local/first/data/q25
mkdir "$out"
ln -s "$(realpath "$base/cpu.bin")" "$out/cpu.bin"
cp "$base/input.ids" "$out/"
start=$(date +%s)
guard env LD_LIBRARY_PATH="$RPC" HEX2_LAB_FIRST_GEMV=1 HEX2_LM_MODE=int8 \
    HEX2_PROMPT_IDS="$out/input.ids" HEX2_PF_CHECK="$n" \
    HEX2_LAB_CAPTURE="$out/hmx.bin" HEX2_LAB_GEMV="$out/gemv.bin" \
    local/first/host/hex2_main local/q25/model.hex2 local/models/qwen2.5-1.5b-instruct-q4_k_m.gguf \
    1 --ctx 4096 >"$out/device.log" 2>&1
journalctl --user -t hex2_main --since "@$start" --no-pager >"$out/device.journal"
grep -q 'CDSP session rc=0x0' "$out/device.log"
grep -E 'argmax agree|Sampled peak' "$out/device.log"
if grep -Ei 'device lost|subsystem restart|fastrpc_munmap failed|fatal error' "$out/device.journal"; then exit 1; fi
guard taskset -c 0 cmp "$out/gemv.bin" "$base/gemv.bin"
cmp -n $((151936 * 4)) "$out/hmx.bin" "$out/gemv.bin"
guard taskset -c 0 local/py/bin/python scripts/windows.py "$out" >"$out/report.json"
touch "$out/verified"
