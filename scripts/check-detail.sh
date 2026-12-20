#!/usr/bin/env bash
# Invoke at the lab root with validated local model fixtures and a new log directory.
set -euo pipefail
ulimit -c 0
: "${RPC:?}" "${ADSP_LIBRARY_PATH:?}"
out=local/pf-detail/logs
mkdir -p "$out"
for case in "$@"; do
    case "$case" in
        smoke|llama) model=local/models/Llama-3.2-1B-Instruct-Q4_0.gguf; image=local/one.hex2; ids=local/64.ids ;;
        q25|off) model=local/models/qwen2.5-1.5b-instruct-q4_k_m.gguf; image=local/q25/model.hex2; ids=local/q25/64.ids ;;
        later) model=local/models/Llama-3.2-1B-Instruct-Q4_0.gguf; image=local/one.hex2; ids=local/windows/llama/prose/input.ids ;;
        *) exit 2 ;;
    esac
    n=64
    if [[ $case == smoke ]]; then n=2; fi
    if [[ $case == later ]]; then n=128; fi
    unset HEX2_PF_DETAIL
    if [[ $case != off ]]; then export HEX2_PF_DETAIL=1; fi
    log="$out/$case.log"
    test ! -e "$log"
    start=$(date +%s)
    python3 scripts/guard.py --seconds 20 --stop-c 75 --growth-gib 1 -- env LD_LIBRARY_PATH="$RPC" \
        HEX2_CPU_FRAC=0.20 HEX2_LM_MODE=int8 HEX2_PROMPT_IDS="$ids" HEX2_PF_CHECK="$n" \
        local/pf-detail/host/hex2_main "$image" "$model" 1 --ctx 4096 >"$log" 2>&1
    journalctl --user -t hex2_main --since "@$start" --no-pager >"$log.journal"
    grep -q 'CDSP session rc=0x0' "$log"
    if grep -Ei 'device lost|subsystem restart|fastrpc_munmap failed|fatal error' "$log.journal"; then exit 1; fi
    grep -E 'argmax agree|row 0 cosine|Sampled peak' "$log"
    sleep 3
done
