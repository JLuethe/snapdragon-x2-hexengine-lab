#!/usr/bin/env bash
# Separate diagnostic host. Only fixed Qwen2.5 PCs with validated widths.
set -euo pipefail
ulimit -c 0
: "${RPC:?}" "${ADSP_LIBRARY_PATH:?}"
if [[ $1 == build ]]; then
    mkdir local/trace
    cp -a local/dual/{host,include,dsp} local/trace/
    patch -d local/trace -p1 <patches/trace.patch
    python3 scripts/guard.py --seconds 30 --growth-gib 1 -- taskset -c 0 sh local/trace/host/build.sh
    exit
fi
case "$1" in control|prose|code) ;; *) exit 2 ;; esac
root=$PWD
out=local/trace/$1-$2
mkdir "$out"
tr " " "\n" <"local/windows/q25/$1/input.ids" | sed -n "1,64p" >"$out/input.ids"
test "$(wc -l <"$out/input.ids")" -eq 64
cd "$out"
start=$(date +%s)
python3 "$root/scripts/guard.py" --seconds 20 --growth-gib 1 -- env LD_LIBRARY_PATH="$RPC" \
    HEX2_CPU_FRAC=0 HEX2_LM_MODE=int8 HEX2_PROMPT_IDS=input.ids HEX2_DUMP_PC="$2" \
    "$root/local/trace/host/hex2_main" "$root/local/q25/model.hex2" \
    "$root/local/models/qwen2.5-1.5b-instruct-q4_k_m.gguf" 1 --ctx 4096 >device.log 2>&1
journalctl --user -t hex2_main --since "@$start" --no-pager >device.journal
grep -q 'CDSP session rc=0x0' device.log
grep -E 'trace pc=|Sampled peak' device.log
if grep -Ei 'device lost|subsystem restart|fastrpc_munmap failed|fatal error' device.journal; then exit 1; fi
