#!/bin/bash
set -euo pipefail
root=$(realpath "${1:?private root}")
case ${2:?session} in
    a0|a1|a2|a3) slots=2; src=${BASE_SRC:?};;
    b0|b1|b2|b3) slots=3; src=${TRIPLE_SRC:?};;
    *) exit 2;;
esac
dest=$root/$2
test ! -e "$dest"
test "$(cat "$root/timer-build/exit")" = 0
tail -1 "$root/timer-build/out" | sha256sum -c -
sha256sum -c "${RING_HASH:?}"
host="$root/timed/host/hex2_main"
LD_LIBRARY_PATH="$RPC_DIR" ldd "$host" | grep -F "libcdsprpc.so.1 => $RPC_DIR/libcdsprpc.so.1"
start=$(date +%s)
rc=0
bash scripts/isolated-run.sh "$dest" 5 1 35 taskset -c 0-3 uclampset -m 0 -M 340 env \
    LD_LIBRARY_PATH="$RPC_DIR" ADSP_LIBRARY_PATH="$src/dsp/out;$CDSP_DIR" HEX2_CPU_FRAC=0 HEX2_LM_MODE=int8 \
    HEX2_PROMPT_IDS="$PWD/local/trace/control-0/input.ids" HEX2_DUMP_PC=44,45,44,45,44,45 \
    bash "$LAUNCH" "$dest" "$CDSP_DIR" "$host" "$PWD/local/q25/model.hex2" \
    "$PWD/local/models/qwen2.5-1.5b-instruct-q4_k_m.gguf" 1 --ctx 4096 || rc=$?
tail -3 "$dest/log"
test -s "$dest/pid"
sleep 1
journalctl --user --since "@$start" _PID="$(cat "$dest/pid")" --no-pager -o short-precise > "$dest/journal"
test "$rc" = 0
bash scripts/isolated-run.sh "$dest/check" 2 1 15 taskset -c 0 uclampset -m 0 -M 340 \
    python3 scripts/ring_timing.py "$dest" "$slots" "$root/a0"
tail -1 "$dest/check/out"
