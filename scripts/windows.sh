#!/usr/bin/env bash
# Validate known HMX outputs before scoring separate prose and code windows.
set -euo pipefail
ulimit -c 0
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 RAYON_NUM_THREADS=1
: "${RPC:?}" "${ADSP_LIBRARY_PATH:?}"
guard() { python3 scripts/guard.py --stop-c 75 --seconds 60 --growth-gib 1 -- "$@"; }
if [[ $1 == build ]]; then
    mkdir local/dual
    cp -a local/fixed/{host,include,dsp} local/dual/
    patch -d local/dual -p1 <patches/gemv.patch
    guard taskset -c 0 sh local/dual/host/build.sh
    exit
fi
case "$1" in
    q25) image=local/q25/model.hex2; base=local/q25; model=local/models/qwen2.5-1.5b-instruct-q4_k_m.gguf ;;
    llama) image=local/one.hex2; base=local; model=local/models/Llama-3.2-1B-Instruct-Q4_0.gguf ;;
    *) exit 2 ;;
esac
out=local/windows/$1/$2
mkdir -p "local/windows/$1"
mkdir "$out"
if [[ $2 == control ]]; then
    n=64
    cp "$base/64.ids" "$out/input.ids"
    ln -s "$(realpath "$base/cpu.bin")" "$out/cpu.bin"
else
    test -e "local/windows/$1/control/verified"
    n=128
    guard taskset -c 0 local/py/bin/python scripts/windows.py "$out" "$model"
    guard uclampset -m 0 -M 480 taskset -c 0-5 local/ref "$model" "$out/input.ids" "$out/cpu.bin" >"$out/cpu.log" 2>&1
    tail -1 "$out/cpu.log"
    sleep 4
fi
start=$(date +%s)
guard env LD_LIBRARY_PATH="$RPC" HEX2_LM_MODE=int8 HEX2_PROMPT_IDS="$out/input.ids" HEX2_PF_CHECK="$n" \
    HEX2_LAB_CAPTURE="$out/hmx.bin" HEX2_LAB_GEMV="$out/gemv.bin" \
    local/dual/host/hex2_main "$image" "$model" 1 --ctx 4096 >"$out/device.log" 2>&1
journalctl --user -t hex2_main --since "@$start" --no-pager >"$out/device.journal"
grep -q 'CDSP session rc=0x0' "$out/device.log"
grep -E 'argmax agree|Sampled peak' "$out/device.log"
if grep -Ei 'device lost|subsystem restart|fastrpc_munmap failed|fatal error' "$out/device.journal"; then exit 1; fi
if [[ $2 == control ]]; then cmp "$out/hmx.bin" "$base/hex.bin"; fi
guard taskset -c 0 local/py/bin/python scripts/windows.py "$out" >"$out/report.json"
touch "$out/verified"
