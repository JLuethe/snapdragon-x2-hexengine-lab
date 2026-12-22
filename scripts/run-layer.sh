#!/bin/bash
# One supervised session. Require the prior block's verified checkpoint.
set -euo pipefail
root=$(realpath "${1:?private root}")
block=${2:?block}
[[ $block =~ ^([0-9]|1[0-9]|2[0-7])$ ]]
: "${CDSP_DIR:?}" "${RPC_DIR:?}" "${LAUNCH:?}" "${RPC_HASH:?}"
src="$root/layers-src"
dest="$root/layer-$block"
test ! -e "$dest"
if (( block )); then test "$(cat "$root/layer-$((block-1))/check/exit")" = 0; fi
test "$(cat "$root/build-layers/exit")" = 0
tail -2 "$root/build-layers/out" | sha256sum -c -
sha256sum -c "$RPC_HASH"
test -r /dev/fastrpc-cdsp && test -w /dev/fastrpc-cdsp
host="$src/host/hex2_main"
LD_LIBRARY_PATH="$RPC_DIR" ldd "$host" | grep -F "libcdsprpc.so.1 => $RPC_DIR/libcdsprpc.so.1"
pc=$((block*11))
pair="$pc,$((pc+1))"
start=$(date +%s)
rc=0
bash scripts/isolated-run.sh "$dest" 5 1 35 taskset -c 0-3 uclampset -m 0 -M 340 env \
    LD_LIBRARY_PATH="$RPC_DIR" ADSP_LIBRARY_PATH="$src/dsp/out;$CDSP_DIR" HEX2_CPU_FRAC=0 HEX2_LM_MODE=int8 \
    HEX2_PROMPT_IDS="$PWD/local/trace/control-0/input.ids" HEX2_DUMP_PC="$pair,$pair,$pair" X2_PREFIX_BLOCKS=6 \
    bash "$LAUNCH" "$dest" "$CDSP_DIR" "$host" "$PWD/local/q25/model.hex2" \
    "$PWD/local/models/qwen2.5-1.5b-instruct-q4_k_m.gguf" 1 --ctx 4096 || rc=$?
tail -3 "$dest/log"
test -s "$dest/pid"
sleep 1
journalctl --user --since "@$start" _PID="$(cat "$dest/pid")" --no-pager -o short-precise > "$dest/journal"
test "$rc" = 0
bash scripts/isolated-run.sh "$dest/check" 2 1 35 taskset -c 0 uclampset -m 0 -M 340 env OPENBLAS_CORETYPE=ARMV8 \
    local/py/bin/python scripts/layer_check.py "$dest" "$block"
cat "$dest/check/out"
