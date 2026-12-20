#!/usr/bin/env bash
set -euo pipefail
ulimit -c 0
: "${RPC:?}" "${ADSP_LIBRARY_PATH:?}"
variant=${1:-first}
case "$variant" in
    first) base=local/first/data ;;
    layer26) base=local/layer26; : "${CDSP_DIR:?}" ;;
    *) exit 2 ;;
esac
for fixture in control prose code; do test -f "$base/q25/$fixture/verified"; done
mkdir "local/$variant/timing"
for pair in a0 a1 b1 b0 c0 c1; do
    name="local/$variant/timing/$pair"
    split=${pair:1}
    dsp=local/upstream/dsp/out
    if [[ $variant == layer26 ]]; then
        if [[ $split == 1 ]]; then dsp=local/q8test/dsp/out; fi
        split=0
        export ADSP_LIBRARY_PATH="$PWD/$dsp;$CDSP_DIR"
    fi
    start=$(date +%s)
    python3 scripts/guard.py --seconds 30 --growth-gib 1 -- env LD_LIBRARY_PATH="$RPC" \
        HEX2_LAB_FIRST_GEMV="$split" HEX2_CPU_FRAC=0.2 HEX2_LM_MODE=sketch \
        HEX2_PROMPT_IDS=local/q25/512.ids HEX2_BENCH_PP=512 HEX2_BENCH_REPS=3 \
        local/first/host/hex2_main local/q25/model.hex2 local/models/qwen2.5-1.5b-instruct-q4_k_m.gguf \
        1 --ctx 4096 >"$name.log" 2>&1
    journalctl --user -t hex2_main --since "@$start" --no-pager >"$name.journal"
    grep -Fq "$PWD/$dsp/./libhex2_skel.so" "$name.journal"
    grep -q 'CDSP session rc=0x0' "$name.log"
    grep -E 'rep [123]:|Sampled peak' "$name.log"
    if grep -Ei 'device lost|subsystem restart|fastrpc_munmap failed|fatal error' "$name.journal"; then exit 1; fi
    test "$(grep -c "($((8+split)) steps, next token" "$name.log")" = 3
    sleep 5
done
