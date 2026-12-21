#!/usr/bin/env bash
set -euo pipefail
case "$1" in
build)
    python3 scripts/persistent-host.py "$N/persistent"
    sh "$N/persistent/host/build.sh";;
probe)
    cd "$N/persistent-dsp"
    exec env LD_LIBRARY_PATH="$RPC" HEX2_CPU_FRAC=0 HEX2_LM_MODE=int8 \
      HEX2_PROMPT_IDS="$H/local/trace/control-0/input.ids" HEX2_DUMP_PC=0,1,0,1,0,1 \
      "$N/persistent/host/hex2_main" "$H/local/q25/model.hex2" \
      "$H/local/models/qwen2.5-1.5b-instruct-q4_k_m.gguf" 1 --ctx 4096;;
*) exit 2;;
esac
