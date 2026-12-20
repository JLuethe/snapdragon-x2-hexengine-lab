#!/usr/bin/env bash
# Each stage uses the foreground guard. Start this from the lab root.
set -euo pipefail
ulimit -c 0
: "${RPC:?path to tested FastRPC runtime directory}" "${ADSP_LIBRARY_PATH:?DSP search path}"
model=$(realpath "${1:?model.gguf}")
out=${2:?new result directory under local}
cpu=${3:?path to CPU reference binary}
base=local/upstream
host=local/fixed/host/hex2_main
mkdir "$out"
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 RAYON_NUM_THREADS=1
stage() {
    local name=$1 budget=$2 disk=$3
    shift 3
    sleep 3
    echo "$name" >&2
    local stamp
    stamp=$(date +%s)
    python3 scripts/guard.py --seconds "$budget" --growth-gib "$disk" -- "$@" >"$out/$name.log" 2>&1 || {
        tail -10 "$out/$name.log" >&2
        return 1
    }
    tail -1 "$out/$name.log"
    if [[ $1 == env ]]; then
        journalctl --user -t hex2_main --since "@$stamp" --no-pager >"$out/$name.journal"
        grep -q 'CDSP session rc=0x0' "$out/$name.log"
        if grep -Ei 'device lost|subsystem restart|fastrpc_munmap failed|fatal error' "$out/$name.journal"; then
            return 1
        fi
    fi
}
engine() {
    local label=$1 n=$2 steps=$3 ctx=$4
    shift 4
    stage "$label" 60 1 env LD_LIBRARY_PATH="$RPC" HEX2_PROMPT_IDS="$out/$n.ids" "$@" \
        stdbuf -oL "$host" "$out/model.hex2" "$model" "$steps" --ctx "$ctx"
}
stage fixtures 120 1 local/py/bin/python scripts/fixtures.py "$base" "$model" "$out"
stage compile 300 13 taskset -c 6,7 local/py/bin/python "$base/tools/hex2_compile.py" --in "$model" --out "$out/model.hex2"
stage reference 90 1 taskset -c 6-11 "$cpu" "$model" "$out/64.ids" "$out/cpu.bin"
engine smoke 2 1 128
engine parity 64 1 4096 HEX2_PF_CHECK=64 HEX2_LAB_CAPTURE="$out/hex.bin"
stage compare 30 1 local/py/bin/python scripts/compare.py "$out/cpu.bin" "$out/hex.bin" --vocab "$(sed -nE 's/.* V=([0-9]+).*/\1/p' "$out/compile.log"|head -1)"
grep 'agree' "$out/parity.log"
grep -E 'minimum_cosine|mean_kl' "$out/compare.log"
