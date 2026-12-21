#!/usr/bin/env bash
# Host-only experiment. Requires validated windows.sh controls.
set -euo pipefail
ulimit -c 0
: "${RPC:?}" "${ADSP_LIBRARY_PATH:?}"
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
root=local/first
prefix=1
flag=HEX2_LAB_FIRST_GEMV
patchfile=patches/first-gemv.patch
if [[ ${TWO_GEMV:-0} == 1 ]]; then
    root=local/two
    prefix=2
    flag=HEX2_LAB_TWO_GEMV
    patchfile=patches/two-gemv.patch
fi
guard() { python3 scripts/guard.py --stop-c 75 --seconds 45 --growth-gib 1 -- "$@"; }
if [[ $1 == build ]]; then
    mkdir $root
    cp -a local/dual/{host,include,dsp} $root/
    patch -d $root -p1 <"$patchfile"
    guard taskset -c 0 sh $root/host/build.sh
    exit
fi
case "$1" in
    control) n=64 ;;
    prose|code|math|json|arabic|chinese|sql|dialogue|markdown|poem) n=128; test -f $root/data/q25/control/verified ;;
    *) exit 2 ;;
esac
base=local/windows/q25/$1
test -f "$base/verified"
out=$root/data/q25/$1
mkdir -p $root/data/q25
mkdir "$out"
ln -s "$(realpath "$base/cpu.bin")" "$out/cpu.bin"
cp "$base/input.ids" "$out/"
start=$(date +%s)
guard env LD_LIBRARY_PATH="$RPC" "$flag=1" HEX2_LM_MODE=int8 \
    HEX2_PROMPT_IDS="$out/input.ids" HEX2_PF_CHECK="$n" \
    HEX2_LAB_CAPTURE="$out/hmx.bin" HEX2_LAB_GEMV="$out/gemv.bin" \
    $root/host/hex2_main local/q25/model.hex2 local/models/qwen2.5-1.5b-instruct-q4_k_m.gguf \
    1 --ctx 4096 >"$out/device.log" 2>&1
journalctl --user -t hex2_main --since "@$start" --no-pager >"$out/device.journal"
grep -q 'CDSP session rc=0x0' "$out/device.log"
grep -E 'argmax agree|Sampled peak' "$out/device.log"
if grep -Ei 'device lost|subsystem restart|fastrpc_munmap failed|fatal error' "$out/device.journal"; then exit 1; fi
sleep 5
guard taskset -c 0 cmp "$out/gemv.bin" "$base/gemv.bin"
cmp -n $((151936 * 4 * prefix)) "$out/hmx.bin" "$out/gemv.bin"
guard taskset -c 0 local/py/bin/python scripts/windows.py "$out" >"$out/report.json"
touch "$out/verified"
